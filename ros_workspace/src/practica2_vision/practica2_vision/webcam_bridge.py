#!/usr/bin/python3
"""
Publica en ROS 2 el vídeo de una cámara accesible por la red local.

Alternativa a usb_cam para equipos que no pueden dar al contenedor acceso a
una cámara USB. Publica sensor_msgs/Image en /usb_cam/image_raw.
"""

from typing import List, Optional

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import Image

# Dirección del vídeo de la cámara; hay que ajustarla a cada red
URL_CAMARA: str = "https://10.191.152.70:8080/video"
NOMBRE_NODO: str = "usb_cam"
TOPIC_IMAGEN: str = "/usb_cam/image_raw"
ID_SISTEMA_CAMARA: str = "usb_cam"
CODIFICACION_OPENCV: str = "bgr8"
FRECUENCIA_HZ: float = 30.0
TAMANO_COLA: int = 10
PERIODO_AVISO_S: float = 3.0


class WebcamBridge(Node):
    """Lee fotogramas de una cámara de red y los publica como mensajes."""

    def __init__(self) -> None:
        """Abre el vídeo y programa la publicación periódica."""
        super().__init__(NOMBRE_NODO)
        self._puente_cv: CvBridge = CvBridge()
        self._captura: cv2.VideoCapture = cv2.VideoCapture(URL_CAMARA)
        self._publicador = self.create_publisher(
            Image, TOPIC_IMAGEN, TAMANO_COLA)
        self.create_timer(1.0 / FRECUENCIA_HZ, self._publicar_imagen)
        self.get_logger().info(f"Leyendo la cámara en {URL_CAMARA}")

    def _publicar_imagen(self) -> None:
        """Publica el siguiente fotograma, o avisa si no llega ninguno."""
        correcto, imagen = self._captura.read()
        if not correcto:
            self.get_logger().warn(
                f"No llegan imágenes de {URL_CAMARA}",
                throttle_duration_sec=PERIODO_AVISO_S)
            return

        mensaje = self._puente_cv.cv2_to_imgmsg(
            imagen, encoding=CODIFICACION_OPENCV)
        mensaje.header.stamp = self.get_clock().now().to_msg()
        mensaje.header.frame_id = ID_SISTEMA_CAMARA
        self._publicador.publish(mensaje)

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
