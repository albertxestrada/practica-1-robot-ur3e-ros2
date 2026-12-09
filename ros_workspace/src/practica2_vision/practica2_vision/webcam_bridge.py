#!/usr/bin/python3
"""
Publica en ROS 2 el vídeo de una cámara accesible por la red local.

Alternativa a usb_cam para equipos que no pueden dar al contenedor acceso a
una cámara USB. Lee el vídeo con OpenCV, lo convierte con cv_bridge y lo
publica como sensor_msgs/Image en /usb_cam/image_raw.

La dirección se elige con el parámetro url. Para una cámara USB conectada a
Windows y transmitida con camara_windows_mjpeg.py:
    ros2 run practica2_vision webcam_bridge --ros-args \
        -p url:=http://host.docker.internal:8090/video
"""

from typing import List, Optional

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import Image

NOMBRE_NODO: str = "usb_cam"
# Dirección del vídeo de la cámara; hay que ajustarla a cada red
URL_CAMARA_POR_DEFECTO: str = "https://192.168.1.132:8080/video"
TOPIC_IMAGEN: str = "/usb_cam/image_raw"
ID_SISTEMA_CAMARA: str = "usb_cam"
CODIFICACION_OPENCV: str = "bgr8"
FRECUENCIA_HZ: float = 30.0
TAMANO_COLA: int = 10
PERIODO_AVISO_S: float = 3.0


class WebcamBridge(Node):
    """Lee fotogramas de una cámara de red y los publica como mensajes."""

    def __init__(self) -> None:
        """Lee el parámetro, abre el vídeo y programa la publicación."""
        super().__init__(NOMBRE_NODO)
        self._url: str = self.declare_parameter(
            "url", URL_CAMARA_POR_DEFECTO).value
        self._puente_cv: CvBridge = CvBridge()
        self._captura: cv2.VideoCapture = cv2.VideoCapture(self._url)
        if not self._captura.isOpened():
            # No se aborta: el timer seguirá avisando mientras no haya vídeo
            self.get_logger().error(f"No se pudo abrir {self._url}")

        self._publicador = self.create_publisher(
            Image, TOPIC_IMAGEN, TAMANO_COLA)
        self.create_timer(1.0 / FRECUENCIA_HZ, self._publicar_imagen)
        self.get_logger().info(f"Leyendo la cámara en {self._url}")

    def _publicar_imagen(self) -> None:
        """Publica el siguiente fotograma, o avisa si no llega ninguno."""
        correcto, imagen = self._captura.read()
        if not correcto:
            self.get_logger().warn(
                f"No llegan imágenes de {self._url}",
                throttle_duration_sec=PERIODO_AVISO_S)
            return
        self._publicador.publish(self._a_mensaje(imagen))

    def _a_mensaje(self, imagen: np.ndarray) -> Image:
        """Convierte un fotograma de OpenCV en un mensaje con cabecera."""
        mensaje = self._puente_cv.cv2_to_imgmsg(
            imagen, encoding=CODIFICACION_OPENCV)
        mensaje.header.stamp = self.get_clock().now().to_msg()
        mensaje.header.frame_id = ID_SISTEMA_CAMARA
        return mensaje

    def cerrar(self) -> None:
        """Libera la conexión con la cámara."""
        self._captura.release()


def main(args: Optional[List[str]] = None) -> None:
    """Ejecuta el puente hasta que se interrumpa."""
    rclpy.init(args=args)
    nodo = WebcamBridge()
    try:
        rclpy.spin(nodo)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        nodo.cerrar()
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
