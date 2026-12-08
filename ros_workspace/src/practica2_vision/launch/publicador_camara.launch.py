"""Launch del publicador de imágenes (punto 1 de la Práctica 2).

Arranca el nodo ``usb_cam`` (publica ``/usb_cam/image_raw`` y
``/usb_cam/camera_info``) y, opcionalmente, el visor que muestra las imágenes.

Uso:
    ros2 launch practica2_vision publicador_camara.launch.py
    ros2 launch practica2_vision publicador_camara.launch.py video_device:=/dev/video2
    ros2 launch practica2_vision publicador_camara.launch.py mostrar_visor:=false
"""

from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

NOMBRE_PAQUETE: str = "practica2_vision"
# setup.py copia config/*.yaml a share/<paquete>/config al hacer colcon build.
RUTA_PARAMETROS_CAMARA: Path = (
    Path(get_package_share_directory(NOMBRE_PAQUETE)) / "config" / "usb_cam_params.yaml"
)

# Mismo nombre que la clave raíz del YAML, para que se apliquen los parámetros.
NOMBRE_NODO_CAMARA: str = "usb_cam"
TOPIC_IMAGEN: str = "/usb_cam/image_raw"
TOPIC_INFO_CAMARA: str = "/usb_cam/camera_info"


def generate_launch_description() -> LaunchDescription:
    """Construye la descripción de lanzamiento de la cámara y el visor."""
    argumento_dispositivo = DeclareLaunchArgument(
        "video_device",
        default_value="/dev/video0",
        description="Dispositivo V4L2 de la cámara",
    )
    argumento_visor = DeclareLaunchArgument(
        "mostrar_visor",
        default_value="true",
        description="Abrir la ventana de OpenCV con las imágenes",
    )

    nodo_camara = Node(
        package="usb_cam",
        executable="usb_cam_node_exe",
        name=NOMBRE_NODO_CAMARA,
        output="screen",
        parameters=[
            str(RUTA_PARAMETROS_CAMARA),
            # Lo pasado por línea de comandos tiene prioridad sobre el YAML.
            {"video_device": LaunchConfiguration("video_device")},
        ],
        # usb_cam publica en topics relativos; se agrupan bajo /usb_cam para
        # que el resto de nodos de la práctica usen nombres estables.
        remappings=[
            ("image_raw", TOPIC_IMAGEN),
            ("camera_info", TOPIC_INFO_CAMARA),
        ],
    )

    nodo_visor = Node(
        package=NOMBRE_PAQUETE,
        executable="visor_imagenes",
        output="screen",
        parameters=[{"topic_imagen": TOPIC_IMAGEN}],
        condition=IfCondition(LaunchConfiguration("mostrar_visor")),
    )

    return LaunchDescription(
        [argumento_dispositivo, argumento_visor, nodo_camara, nodo_visor]
    )
