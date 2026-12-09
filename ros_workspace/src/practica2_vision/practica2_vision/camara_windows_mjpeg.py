#!/usr/bin/python3
"""
Transmite una cámara USB conectada a Windows como vídeo MJPEG por HTTP.

Docker Desktop no da al contenedor acceso a las cámaras USB, así que este
script se ejecuta EN WINDOWS (no en el contenedor) y webcam_bridge.py lee el
vídeo desde dentro:
    pip install opencv-python
    python camara_windows_mjpeg.py              # cámara 0, puerto 8090
    python camara_windows_mjpeg.py --camara 1   # si hay webcam integrada + USB

Desde el contenedor el vídeo queda en:
    http://host.docker.internal:8090/video
"""

import argparse
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import List, Optional, Tuple

import cv2
import numpy as np

CAMARA_POR_DEFECTO: int = 0
PUERTO_POR_DEFECTO: int = 8090
ANCHO_POR_DEFECTO: int = 640
ALTO_POR_DEFECTO: int = 480
DIRECCION_ESCUCHA: str = "0.0.0.0"
RUTA_VIDEO: str = "/video"
SEPARADOR: str = "frame"
CALIDAD_JPEG: int = 80
FRECUENCIA_ENVIO_HZ: float = 30.0
PERIODO_REINTENTO_S: float = 0.05
# Errores que aparecen cuando el cliente cierra la conexión
ERRORES_DESCONEXION: Tuple[type, ...] = (
    BrokenPipeError, ConnectionResetError, ConnectionAbortedError)


class FuenteCamara:
    """Captura la cámara en un hilo propio y guarda el último JPEG.

    Varios clientes HTTP leen el mismo fotograma desde hilos distintos, por
    lo que el acceso al último JPEG se protege con un lock.
    """

    def __init__(self, indice: int, ancho: int, alto: int) -> None:
        """Abre la cámara con DirectShow y fija la resolución pedida.

        Raises:
            RuntimeError: Si no existe una cámara con ese índice.
        """
        self._indice: int = indice
        self._captura: cv2.VideoCapture = cv2.VideoCapture(
            indice, cv2.CAP_DSHOW)
        if not self._captura.isOpened():
            raise RuntimeError(
                f"No se pudo abrir la cámara {indice}. Prueba con otro --camara")
        self._captura.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
        self._captura.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)

        self._ultimo_jpeg: Optional[bytes] = None
        self._lock_jpeg: threading.Lock = threading.Lock()
        self._detener: threading.Event = threading.Event()
        self._hilo: threading.Thread = threading.Thread(
            target=self._capturar, daemon=True)

    def iniciar(self) -> None:
        """Arranca el hilo de captura."""
        self._hilo.start()
        print(f"Cámara {self._indice} abierta")

    def obtener_ultimo_jpeg(self) -> Optional[bytes]:
        """Devuelve el último fotograma codificado, o None si aún no hay."""
        with self._lock_jpeg:
            return self._ultimo_jpeg

    def detener(self) -> None:
        """Termina el hilo de captura y libera la cámara."""
        self._detener.set()
        self._hilo.join()
        self._captura.release()

    def _capturar(self) -> None:
        """Lee fotogramas sin parar y guarda cada uno como JPEG."""
        while not self._detener.is_set():
            correcto, imagen = self._captura.read()
            if not correcto:
                self._detener.wait(PERIODO_REINTENTO_S)
                continue
            jpeg = self._codificar(imagen)
            if jpeg is not None:
                with self._lock_jpeg:
                    self._ultimo_jpeg = jpeg

    @staticmethod
    def _codificar(imagen: np.ndarray) -> Optional[bytes]:
        """Comprime la imagen a JPEG, o devuelve None si falla."""
        correcto, jpeg = cv2.imencode(
            ".jpg", imagen, [cv2.IMWRITE_JPEG_QUALITY, CALIDAD_JPEG])
        return jpeg.tobytes() if correcto else None


class ServidorMjpeg(ThreadingHTTPServer):
    """Servidor HTTP que atiende cada cliente en su propio hilo."""

    def __init__(self, puerto: int, fuente: FuenteCamara) -> None:
        """Escucha en todas las interfaces para que llegue el contenedor."""
        super().__init__((DIRECCION_ESCUCHA, puerto), ManejadorMjpeg)
        self.fuente: FuenteCamara = fuente


class ManejadorMjpeg(BaseHTTPRequestHandler):
    """Envía el vídeo como multipart/x-mixed-replace, un JPEG por parte."""

    server: ServidorMjpeg

    def do_GET(self) -> None:
        """Atiende la ruta del vídeo y responde 404 a cualquier otra."""
        if self.path != RUTA_VIDEO:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header(
            "Content-Type",
            f"multipart/x-mixed-replace; boundary={SEPARADOR}")
        self.end_headers()
        try:
            self._enviar_video()
        except ERRORES_DESCONEXION:
            # El cliente se ha desconectado; no es un error del servidor
            pass

    def _enviar_video(self) -> None:
        """Envía el último fotograma periódicamente hasta que el cliente cierre."""
        espera = threading.Event()
        while True:
            jpeg = self.server.fuente.obtener_ultimo_jpeg()
            if jpeg is not None:
                self._enviar_parte(jpeg)
            espera.wait(1.0 / FRECUENCIA_ENVIO_HZ)

    def _enviar_parte(self, jpeg: bytes) -> None:
        """Escribe un JPEG como una parte del multipart."""
        self.wfile.write(
            f"--{SEPARADOR}\r\n"
            f"Content-Type: image/jpeg\r\n"
            f"Content-Length: {len(jpeg)}\r\n\r\n".encode())
        self.wfile.write(jpeg + b"\r\n")

    def log_message(self, *args: object) -> None:
        """Silencia el registro de cada petición en la consola."""


def _leer_argumentos(args: Optional[List[str]]) -> argparse.Namespace:
    """Interpreta las opciones de la línea de comandos."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--camara", type=int, default=CAMARA_POR_DEFECTO,
                        help="índice de la cámara en Windows")
    parser.add_argument("--puerto", type=int, default=PUERTO_POR_DEFECTO,
                        help="puerto HTTP del vídeo")
    parser.add_argument("--ancho", type=int, default=ANCHO_POR_DEFECTO,
                        help="ancho pedido a la cámara en píxeles")
    parser.add_argument("--alto", type=int, default=ALTO_POR_DEFECTO,
                        help="alto pedido a la cámara en píxeles")
    return parser.parse_args(args)


def main(args: Optional[List[str]] = None) -> None:
    """Abre la cámara y sirve el vídeo hasta Ctrl+C."""
    opciones = _leer_argumentos(args)
    try:
        fuente = FuenteCamara(opciones.camara, opciones.ancho, opciones.alto)
    except RuntimeError as error:
        raise SystemExit(str(error)) from error

    fuente.iniciar()
    servidor = ServidorMjpeg(opciones.puerto, fuente)
    print(f"Vídeo en http://localhost:{opciones.puerto}{RUTA_VIDEO} "
          "(Ctrl+C para salir)")
    print("Desde el contenedor: "
          f"http://host.docker.internal:{opciones.puerto}{RUTA_VIDEO}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
        fuente.detener()


if __name__ == "__main__":
    main()
