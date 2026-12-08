#!/usr/bin/python3
"""
Captura 10 imágenes distintas del topic de la cámara y las guarda en disco.

Se suscribe a /usb_cam/image_raw, convierte cada mensaje con cv_bridge y solo
guarda las imágenes que difieren lo suficiente de todas las ya guardadas.
"""

import os
from typing import List, Optional

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge, CvBridgeError
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

TOPIC_IMAGEN_POR_DEFECTO: str = "/usb_cam/image_raw"
DIRECTORIO_POR_DEFECTO: str = "~/ros_workspace/capturas_practica2"
UMBRAL_DIFERENCIA_POR_DEFECTO: float = 5.0  # niveles de gris (0-255)
NUMERO_IMAGENES: int = 10
CODIFICACION_OPENCV: str = "bgr8"
PERIODO_ESPERA_S: float = 0.1
PERIODO_AVISO_S: float = 3.0


class CapturaImagenes(Node):
    """Guarda un número fijo de imágenes distintas entre sí."""

    def __init__(self) -> None:
        """Lee los parámetros, prepara la carpeta y crea la suscripción."""
        super().__init__("captura_imagenes")
        topic: str = self.declare_parameter(
            "topic_imagen", TOPIC_IMAGEN_POR_DEFECTO).value
        directorio: str = self.declare_parameter(
            "directorio_salida", DIRECTORIO_POR_DEFECTO).value
        self._umbral: float = self.declare_parameter(
            "umbral_diferencia", UMBRAL_DIFERENCIA_POR_DEFECTO).value

        self._directorio: str = os.path.expanduser(directorio)
        os.makedirs(self._directorio, exist_ok=True)
        self._puente_cv: CvBridge = CvBridge()
        # Versiones en gris de lo ya guardado, para comparar sin releer disco
        self._guardadas: List[np.ndarray] = []

        self.create_subscription(
            Image, topic, self._al_recibir_imagen, qos_profile_sensor_data)
        self.get_logger().info(f"Esperando imágenes en {topic}")

    @property
    def completada(self) -> bool:
        """Indica si ya se han guardado todas las imágenes."""
        return len(self._guardadas) >= NUMERO_IMAGENES

    def _al_recibir_imagen(self, mensaje: Image) -> None:
        """Guarda la imagen recibida si es distinta de las anteriores."""
        if self.completada:
            return
        try:
            imagen = self._puente_cv.imgmsg_to_cv2(
                mensaje, desired_encoding=CODIFICACION_OPENCV)
        except CvBridgeError as error:
            self.get_logger().error(f"No se pudo convertir: {error}")
            return

        gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
        if not self._es_distinta(gris):
            self.get_logger().info(
                "Imagen parecida a una guardada, mueve la escena",
                throttle_duration_sec=PERIODO_AVISO_S)
            return
        self._guardar(imagen, gris)

    def _es_distinta(self, gris: np.ndarray) -> bool:
        """Comprueba la imagen contra todas las guardadas, no solo la última."""
        return all(
            self._diferencia(gris, previa) > self._umbral
            for previa in self._guardadas)

    @staticmethod
    def _diferencia(primera: np.ndarray, segunda: np.ndarray) -> float:
        """Devuelve la diferencia absoluta media entre dos imágenes grises."""
        return float(cv2.absdiff(primera, segunda).mean())

    def _guardar(self, imagen: np.ndarray, gris: np.ndarray) -> None:
        """Escribe la imagen como PNG y la recuerda para compararla."""
        numero = len(self._guardadas) + 1
        ruta = os.path.join(self._directorio, f"captura_{numero:02d}.png")
        if not cv2.imwrite(ruta, imagen):
            self.get_logger().error(f"No se pudo escribir {ruta}")
            return
        self._guardadas.append(gris)
        self.get_logger().info(f"[{numero}/{NUMERO_IMAGENES}] {ruta}")


def main(args: Optional[List[str]] = None) -> None:
    """Ejecuta el nodo hasta completar las capturas."""
    rclpy.init(args=args)
    nodo = CapturaImagenes()
    try:
        while rclpy.ok() and not nodo.completada:
            rclpy.spin_once(nodo, timeout_sec=PERIODO_ESPERA_S)
        if nodo.completada:
            nodo.get_logger().info("Captura completa")
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
