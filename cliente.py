import socket
import threading
import queue
import sys

PROMPT = "Cliente: "

def imprimir_seguro(texto, print_lock):
    # Salida sincronizada que respeta el prompt
    with print_lock:
        sys.stdout.write("\r")        # Inicio de línea (borra el prompt parcial)
        sys.stdout.flush()
        print(texto)
        sys.stdout.write(PROMPT)      # Reimprime el prompt
        sys.stdout.flush()

def hilo_receptor(sock, activo_event, print_lock):
    try:
        while activo_event.is_set():
            datos = sock.recv(1024)
            if not datos:
                imprimir_seguro("=== El servidor cerró la conexión ===", print_lock)
                activo_event.clear()
                break
            mensaje = datos.decode('utf-8', errors='replace')
            imprimir_seguro(f"Servidor: {mensaje}", print_lock)
    except Exception as e:
        if activo_event.is_set():
            imprimir_seguro(f"Error en recepción: {e}", print_lock)
    finally:
        activo_event.clear()

def hilo_emisor(sock, activo_event, salida_queue, print_lock):
    try:
        while activo_event.is_set():
            try:
                mensaje = salida_queue.get(timeout=0.1)
            except queue.Empty:
                continue
            if mensaje is None:  # Señal de cierre
                break
            sock.sendall(mensaje.encode('utf-8'))
    except Exception as e:
        if activo_event.is_set():
            imprimir_seguro(f"Error en envío: {e}", print_lock)
    finally:
        activo_event.clear()

def iniciar_cliente():
    direccion = 'localhost'
    puerto = 12345

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    activo_event = threading.Event()
    activo_event.set()
    print_lock = threading.Lock()
    salida_queue = queue.Queue()

    try:
        sock.connect((direccion, puerto))
        print(f"Conectado con el servidor en {direccion}:{puerto}")
        print("=== CHAT INICIADO ===")
        print("Escribe tus mensajes. Escribe 'salir' para terminar\n")

        t_rx = threading.Thread(target=hilo_receptor, args=(sock, activo_event, print_lock), daemon=True)
        t_tx = threading.Thread(target=hilo_emisor, args=(sock, activo_event, salida_queue, print_lock), daemon=True)
        t_rx.start()
        t_tx.start()

        while activo_event.is_set():
            # Mostrar prompt
            with print_lock:
                sys.stdout.write(PROMPT)
                sys.stdout.flush()

            try:
                linea = sys.stdin.readline()
            except KeyboardInterrupt:
                linea = "salir\n"

            if not linea:
                # EOF
                break

            mensaje_usuario = linea.rstrip("\n\r")
            if mensaje_usuario.lower() == 'salir':
                activo_event.clear()
                # Notifica al servidor y cierra
                salida_queue.put("El cliente ha cerrado la conexión.")
                break

            # Confirmar entrada del cliente sin romper prompt
            with print_lock:
                sys.stdout.write("\r")
                sys.stdout.flush()
                print(f"Cliente: {mensaje_usuario}")

            salida_queue.put(mensaje_usuario)

        # Señal de cierre al hilo emisor
        salida_queue.put(None)

    except ConnectionRefusedError:
        print("Error: No se pudo conectar al servidor. Verifique que esté ejecutándose.")
    except Exception as e:
        print(f"Error en la comunicación: {e}")
    finally:
        activo_event.clear()
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        sock.close()
        print("Conexión finalizada.")

if __name__ == "__main__":
    iniciar_cliente()