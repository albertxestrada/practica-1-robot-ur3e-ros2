#!/usr/bin/python3

import threading
from copy import deepcopy

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image


class NodoCamara(Node):
    def __init__(self):
        super().__init__("nodo_camara")
        self.bridge = CvBridge()
        self.ultima_imagen = None
        self.create_subscription(Image, "/usb_cam/image_raw", self.callback_imagen, 10)

    def callback_imagen(self, msg: Image):
        self.ultima_imagen = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")


if __name__ == '__main__':
    rclpy.init()
    nodo = NodoCamara()
    # Los callbacks se atienden en un hilo aparte
    threading.Thread(target=rclpy.spin, args=(nodo,), daemon=True).start()

    # Ventana redimensionable, de tamaño fijo y visible dentro de la pantalla
    cv2.namedWindow("Camara", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Camara", 960, 540)
    cv2.moveWindow("Camara", 50, 50)

    try:
        while rclpy.ok():
            if nodo.ultima_imagen is not None:
                imagen = deepcopy(nodo.ultima_imagen)
                # Procesar la imagen aquí
                cv2.imshow("Camara", imagen)
            else:
                nodo.get_logger().warn(
                    "Esperando imágenes en /usb_cam/image_raw... ¿está corriendo la cámara?",
                    throttle_duration_sec=3.0,
                )
            # waitKey refresca la ventana; 'q' para salir
            if cv2.waitKey(30) & 0xFF == ord('q'):
                break
    except KeyboardInterrupt:
        pass

    cv2.destroyAllWindows()
    nodo.destroy_node()
    rclpy.try_shutdown()
