#!/usr/bin/python3
"""Visor de las imágenes publicadas por el nodo ``usb_cam``.

Se suscribe al topic de imagen de la cámara, convierte cada mensaje
``sensor_msgs/Image`` a una matriz de OpenCV mediante ``cv_bridge`` y la
muestra en una ventana. Pulsar ``q`` cierra el visor.
"""

import threading
from typing import Optional

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge, CvBridgeError
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

NOMBRE_NODO: str = "visor_imagenes"
TOPIC_IMAGEN_POR_DEFECTO: str = "/usb_cam/image_raw"
CODIFICACION_OPENCV: str = "bgr8"

NOMBRE_VENTANA: str = "Camara usb_cam"
ANCHO_VENTANA_PX: int = 960
ALTO_VENTANA_PX: int = 540
PERIODO_REFRESCO_MS: int = 30
TECLA_SALIR: str = "q"
MASCARA_TECLA: int = 0xFF
PERIODO_AVISO_SIN_IMAGEN_S: float = 3.0


class VisorImagenes(Node):
    """Nodo que recibe imágenes de la cámara y guarda la última disponible.

    El callback de ROS 2 se ejecuta en un hilo distinto al de la interfaz
    gráfica, por lo que el acceso a la última imagen se protege con un lock.
    """

    def __init__(self) -> None:
        """Declara el parámetro del topic y crea la suscripción."""
        super().__init__(NOMBRE_NODO)
        self._puente_cv: CvBridge = CvBridge()
        self._ultima_imagen: Optional[np.ndarray] = None
        self._lock_imagen: threading.Lock = threading.Lock()

        topic_imagen: str = self.declare_parameter(
            "topic_imagen", TOPIC_IMAGEN_POR_DEFECTO
        ).get_parameter_value().string_value

        # QoS "sensor data" (best effort) es compatible tanto con publicadores
        # reliable como best effort, y evita acumular frames antiguos.
        self.create_subscription(
            Image, topic_imagen, self._al_recibir_imagen, qos_profile_sensor_data
        )
        self.get_logger().info(f"Escuchando imágenes en '{topic_imagen}'")

    def _al_recibir_imagen(self, mensaje: Image) -> None:
        """Convierte el mensaje ROS a OpenCV y lo guarda como última imagen.

        Args:
            mensaje: Imagen recibida del topic de la cámara.
        """
        try:
            # usb_cam publica en rgb8; se pide bgr8 porque es el orden de
            # canales que espera OpenCV para mostrar los colores correctos.
            imagen = self._puente_cv.imgmsg_to_cv2(
                mensaje, desired_encoding=CODIFICACION_OPENCV
            )
        except CvBridgeError as error:
            self.get_logger().error(f"No se pudo convertir la imagen: {error}")
            return

        with self._lock_imagen:
            self._ultima_imagen = imagen

    def obtener_ultima_imagen(self) -> Optional[np.ndarray]:
        """Devuelve una copia de la última imagen recibida, o None si no hay.

        Se devuelve una copia para que el hilo de visualización no lea una
        matriz que el callback esté sustituyendo en ese momento.
        """
        with self._lock_imagen:
            if self._ultima_imagen is None:
                return None
            return self._ultima_imagen.copy()


class VentanaCamara:
    """Gestiona la ventana de OpenCV donde se muestran las imágenes."""

    def __init__(self, visor: VisorImagenes) -> None:
        """Crea la ventana redimensionable.

        Args:
            visor: Nodo del que se obtienen las imágenes a mostrar.
        """
        self._visor: VisorImagenes = visor
        cv2.namedWindow(NOMBRE_VENTANA, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(NOMBRE_VENTANA, ANCHO_VENTANA_PX, ALTO_VENTANA_PX)

    def ejecutar(self) -> None:
        """Bucle de refresco: muestra la última imagen hasta pulsar la tecla de salida."""
        while rclpy.ok():
            imagen = self._visor.obtener_ultima_imagen()
            if imagen is not None:
                cv2.imshow(NOMBRE_VENTANA, imagen)
            else:
                self._visor.get_logger().warn(
                    "Esperando imágenes... ¿está corriendo usb_cam?",
                    throttle_duration_sec=PERIODO_AVISO_SIN_IMAGEN_S,
                )

            # waitKey es lo que realmente repinta la ventana de OpenCV.
            tecla = cv2.waitKey(PERIODO_REFRESCO_MS) & MASCARA_TECLA
            if tecla == ord(TECLA_SALIR):
                break

    def cerrar(self) -> None:
        """Destruye la ventana de OpenCV."""
        cv2.destroyWindow(NOMBRE_VENTANA)


def _atender_callbacks(nodo: Node) -> None:
    """Procesa los mensajes del nodo hasta que se cierre ROS 2."""
    try:
        rclpy.spin(nodo)
    except ExternalShutdownException:
        # Es la forma normal en que spin termina al cerrar el programa
        pass


def main() -> None:
    """Arranca el nodo en un hilo de fondo y la ventana en el hilo principal."""
    rclpy.init()
    visor = VisorImagenes()
    # La GUI de OpenCV debe ir en el hilo principal; el spin de ROS en otro.
    hilo_ros = threading.Thread(
        target=_atender_callbacks, args=(visor,), daemon=True)
    hilo_ros.start()

    ventana = VentanaCamara(visor)
    try:
        ventana.ejecutar()
    except KeyboardInterrupt:
        pass
    finally:
        ventana.cerrar()
        # Primero se detiene ROS para que el hilo termine antes de destruir
        rclpy.try_shutdown()
        hilo_ros.join()
        visor.destroy_node()


if __name__ == "__main__":
    main()
