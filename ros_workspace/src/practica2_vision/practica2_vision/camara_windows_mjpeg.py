"""
Transmite una cámara USB conectada a Windows como un stream MJPEG por HTTP,
para leerla desde el contenedor Docker (que no tiene acceso a las cámaras USB).

Se ejecuta EN WINDOWS (no en el contenedor):
    pip install opencv-python
    python camara_windows_mjpeg.py              # cámara 0, puerto 8090
    python camara_windows_mjpeg.py --camara 1   # si tienes webcam integrada + USB

Desde el contenedor el stream queda en:
    http://host.docker.internal:8090/video
"""

import argparse
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

ultimo_jpeg = None
candado = threading.Lock()


def capturar(indice, ancho, alto):
    global ultimo_jpeg
    cap = cv2.VideoCapture(indice, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)
    if not cap.isOpened():
        raise SystemExit(f"No se pudo abrir la cámara {indice}. Prueba con otro --camara")
    print(f"Cámara {indice} abierta")
    while True:
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.05)
            continue
        ok, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if ok:
            with candado:
                ultimo_jpeg = jpeg.tobytes()


class Manejador(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/video":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.end_headers()
        try:
            while True:
                with candado:
                    jpeg = ultimo_jpeg
                if jpeg is not None:
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n")
                    self.wfile.write(f"Content-Length: {len(jpeg)}\r\n\r\n".encode())
                    self.wfile.write(jpeg + b"\r\n")
                time.sleep(1 / 30)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--camara", type=int, default=0)
    parser.add_argument("--puerto", type=int, default=8090)
    parser.add_argument("--ancho", type=int, default=640)
    parser.add_argument("--alto", type=int, default=480)
    args = parser.parse_args()

    threading.Thread(
        target=capturar, args=(args.camara, args.ancho, args.alto), daemon=True
    ).start()
    servidor = ThreadingHTTPServer(("0.0.0.0", args.puerto), Manejador)
    print(f"Stream en http://localhost:{args.puerto}/video (Ctrl+C para salir)")
    print(f"Desde el contenedor: http://host.docker.internal:{args.puerto}/video")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
