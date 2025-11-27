import socket
import threading
import sys

PROMPT = "Servidor: "

def imprimir_seguro(texto, print_lock):
    with print_lock:
        sys.stdout.write("\r")
        sys.stdout.flush()
        print(texto)
        sys.stdout.write(PROMPT)
        sys.stdout.flush()

def hilo_receptor(sock, activo_event, print_lock, addr):
    try:
        while activo_event.is_set():
            datos = sock.recv(1024)
            if not datos:
                imprimir_seguro(f"=== Cliente {addr} cerró la conexión ===", print_lock)
                activo_event.clear()
                break
            mensaje = datos.decode('utf-8', errors='replace')
            imprimir_seguro(f"Cliente: {mensaje}", print_lock)
    except Exception as e:
        if activo_event.is_set():
            imprimir_seguro(f"Error en recepción: {e}", print_lock)
    finally:
        activo_event.clear()

def hilo_input_envio(sock, activo_event, print_lock):
    try:
        while activo_event.is_set():
            # Mostrar prompt del servidor
            with print_lock:
                sys.stdout.write(PROMPT)
                sys.stdout.flush()

            try:
                linea = sys.stdin.readline()
            except KeyboardInterrupt:
                linea = "salir\n"

            if not linea:
                # EOF
                activo_event.clear()
                break

            mensaje = linea.rstrip("\n\r")
            if mensaje.lower() == 'salir':
                activo_event.clear()
                try:
                    sock.sendall("El servidor ha cerrado la conexión.".encode('utf-8'))
                except Exception:
                    pass
                break

            # Confirmar entrada del servidor
            with print_lock:
                sys.stdout.write("\r")
                sys.stdout.flush()
                print(f"Servidor: {mensaje}")

            try:
                sock.sendall(mensaje.encode('utf-8'))
            except Exception as e:
                imprimir_seguro(f"Error en envío: {e}", print_lock)
                activo_event.clear()
                break
    finally:
        activo_event.clear()

def manejar_sesion(sock, addr):
    print_lock = threading.Lock()
    activo_event = threading.Event()
    activo_event.set()

    print(f"Cliente conectado desde {addr}")
    print("=== CHAT SERVIDOR INICIADO ===")
    print("Escribe tus mensajes. Escribe 'salir' para terminar\n")

    t_rx = threading.Thread(target=hilo_receptor, args=(sock, activo_event, print_lock, addr), daemon=True)
    t_tx = threading.Thread(target=hilo_input_envio, args=(sock, activo_event, print_lock), daemon=True)
    t_rx.start()
    t_tx.start()

    # Espera a que la sesión termine
    while activo_event.is_set():
        t_rx.join(timeout=0.1)
        t_tx.join(timeout=0.1)

    # Cierre del socket
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except Exception:
        pass
    sock.close()
    print("Sesión con el cliente finalizada.")

def iniciar_servidor():
    direccion = 'localhost'
    puerto = 12345

    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    servidor.bind((direccion, puerto))
    servidor.listen(1)  # Una sesión a la vez para mantener stdin del servidor claro

    print(f"Servidor iniciado en {direccion}:{puerto}")
    print("Esperando conexiones...\n")

    try:
        while True:
            cliente_sock, cliente_addr = servidor.accept()
            manejar_sesion(cliente_sock, cliente_addr)
            print("Esperando nuevo cliente...\n")
    except KeyboardInterrupt:
        print("\nServidor detenido por el usuario.")
    finally:
        servidor.close()
        print("Servidor cerrado.")

if __name__ == "__main__":
    iniciar_servidor()