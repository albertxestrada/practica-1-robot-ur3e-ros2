# webcam_bridge.py  -> ejecutar en el contenedor: python3 webcam_bridge.py
import cv2, rclpy
from rclpy.node import Node
from cv_bridge import CvBridge
from sensor_msgs.msg import Image

class WebcamBridge(Node):
    def __init__(self):
        super().__init__("usb_cam")
        self.pub = self.create_publisher(Image, "/usb_cam/image_raw", 10)
        self.bridge = CvBridge()
        # Cámara USB vía Windows: --ros-args -p url:=http://host.docker.internal:8090/video
        self.declare_parameter("url", "https://192.168.1.132:8080/video")
        url = self.get_parameter("url").value
        self.get_logger().info(f"Leyendo cámara de {url}")
        self.cap = cv2.VideoCapture(url)
        self.create_timer(1 / 30, self.tick)

    def tick(self):
        ok, frame = self.cap.read()
        if ok:
            msg = self.bridge.cv2_to_imgmsg(frame, encoding="bgr8")
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = "usb_cam"
            self.pub.publish(msg)

rclpy.init()
rclpy.spin(WebcamBridge())