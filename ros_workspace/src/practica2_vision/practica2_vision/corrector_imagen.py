#!/usr/bin/python3
"""
Corrige la distorsión de la cámara aplicando los parámetros de calibración.

Lee el YAML generado por camera_calibration, convierte cada imagen con
cv_bridge, la corrige con OpenCV, la publica y la muestra junto a la original.
"""

import os
from dataclasses import dataclass
from typing import List, Optional

import cv2
import numpy as np
import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from cv_bridge import CvBridge, CvBridgeError
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

NOMBRE_PAQUETE: str = "practica2_vision"
ARCHIVO_CALIBRACION: str = "calibracion.yaml"
TOPIC_IMAGEN_POR_DEFECTO: str = "/usb_cam/image_raw"
TOPIC_CORREGIDA: str = "/practica2/imagen_corregida"
CODIFICACION_OPENCV: str = "bgr8"
NOMBRE_VENTANA: str = "Original (izquierda) y corregida (derecha)"
TECLA_SALIR: str = "q"
TAMANO_COLA: int = 10
PERIODO_ESPERA_S: float = 0.1
PERIODO_AVISO_S: float = 3.0


@dataclass
class Calibracion:
    """Parámetros intrínsecos de una cámara a una resolución concreta."""

    ancho: int
    alto: int
    matriz_camara: np.ndarray
    distorsion: np.ndarray

    @classmethod
    def desde_yaml(cls, ruta: str) -> "Calibracion":
        """Carga un archivo con el formato de camera_calibration."""
        with open(ruta, encoding="utf-8") as archivo:
            datos = yaml.safe_load(archivo)
        matriz = np.array(datos["camera_matrix"]["data"], dtype=np.float64)
        distorsion = np.array(
            datos["distortion_coefficients"]["data"], dtype=np.float64)
        return cls(
            ancho=int(datos["image_width"]),
            alto=int(datos["image_height"]),
            matriz_camara=matriz.reshape(3, 3),
            distorsion=distorsion,
        )

    def corregir(self, imagen: np.ndarray) -> np.ndarray:
        """Devuelve la imagen sin la distorsión de la lente."""
        return cv2.undistort(imagen, self.matriz_camara, self.distorsion)


class CorrectorImagen(Node):
    """Aplica la calibración a las imágenes que llegan de la cámara."""

    def __init__(self) -> None:
        """Carga la calibración y crea la suscripción y el publicador."""
        super().__init__("corrector_imagen")
        topic: str = self.declare_parameter(
            "topic_imagen", TOPIC_IMAGEN_POR_DEFECTO).value
        ruta: str = self.declare_parameter("archivo_calibracion", "").value
        self._mostrar: bool = self.declare_parameter(
            "mostrar_ventana", True).value

        if not ruta:
            ruta = os.path.join(
                get_package_share_directory(NOMBRE_PAQUETE),
                "config", ARCHIVO_CALIBRACION)
        self._calibracion: Calibracion = Calibracion.desde_yaml(ruta)
        self._puente_cv: CvBridge = CvBridge()
        self._salir: bool = False

        self._publicador = self.create_publisher(
            Image, TOPIC_CORREGIDA, TAMANO_COLA)
        self.create_subscription(
            Image, topic, self._al_recibir_imagen, qos_profile_sensor_data)
        self.get_logger().info(f"Calibración cargada de {ruta}")

    @property
    def salir(self) -> bool:
        """Indica si se ha pedido cerrar desde la ventana."""
        return self._salir

    def _al_recibir_imagen(self, mensaje: Image) -> None:
        """Convierte, corrige y publica una imagen."""
        try:
            original = self._puente_cv.imgmsg_to_cv2(
                mensaje, desired_encoding=CODIFICACION_OPENCV)
        except CvBridgeError as error:
            self.get_logger().error(f"No se pudo convertir: {error}")
            return

        if not self._resolucion_valida(original):
            return

        corregida = self._calibracion.corregir(original)
        salida = self._puente_cv.cv2_to_imgmsg(
            corregida, encoding=CODIFICACION_OPENCV)
        # Se conserva la marca de tiempo de la imagen de origen
        salida.header = mensaje.header
        self._publicador.publish(salida)

        if self._mostrar:
            self._mostrar_comparacion(original, corregida)

    def _resolucion_valida(self, imagen: np.ndarray) -> bool:
        """La calibración solo sirve para la resolución con la que se hizo."""
        alto, ancho = imagen.shape[:2]
        if (ancho, alto) == (self._calibracion.ancho, self._calibracion.alto):
            return True
        self.get_logger().error(
            f"Imagen de {ancho}x{alto}, calibración de "
            f"{self._calibracion.ancho}x{self._calibracion.alto}",
            throttle_duration_sec=PERIODO_AVISO_S)
        return False

    def _mostrar_comparacion(
        self, original: np.ndarray, corregida: np.ndarray
    ) -> None:
        """Muestra ambas imágenes en una sola ventana."""
        cv2.imshow(NOMBRE_VENTANA, np.hstack((original, corregida)))
        if cv2.waitKey(1) & 0xFF == ord(TECLA_SALIR):
            self._salir = True


def main(args: Optional[List[str]] = None) -> None:
    """Ejecuta el nodo hasta Ctrl+C o hasta pulsar la tecla de salida."""
    rclpy.init(args=args)
    nodo = None
    try:
        nodo = CorrectorImagen()
        while rclpy.ok() and not nodo.salir:
            rclpy.spin_once(nodo, timeout_sec=PERIODO_ESPERA_S)
    except FileNotFoundError as error:
        rclpy.logging.get_logger("corrector_imagen").error(
            f"No existe el archivo de calibración: {error.filename}")
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        cv2.destroyAllWindows()
        if nodo is not None:
            nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
