"""Launch del publicador de imágenes (punto 1 de la Práctica 2).

Arranca el nodo ``usb_cam`` (publica ``/usb_cam/image_raw`` y
``/usb_cam/camera_info``) y, opcionalmente, el visor que muestra las imágenes.

Uso:
    ros2 launch publicador_camara.launch.py
    ros2 launch publicador_camara.launch.py video_device:=/dev/video2
    ros2 launch publicador_camara.launch.py mostrar_visor:=false
"""

from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

DIRECTORIO_PRACTICA: Path = Path(__file__).resolve().parent
RUTA_PARAMETROS_CAMARA: Path = DIRECTORIO_PRACTICA / "config" / "usb_cam_params.yaml"
RUTA_VISOR: Path = DIRECTORIO_PRACTICA / "visor_imagenes.py"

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

    # El visor es un script suelto (no hay entry point de paquete todavía),
    # así que se lanza como proceso de Python.
    proceso_visor = ExecuteProcess(
        cmd=["python3", str(RUTA_VISOR), "--ros-args", "-p", f"topic_imagen:={TOPIC_IMAGEN}"],
        output="screen",
        condition=IfCondition(LaunchConfiguration("mostrar_visor")),
    )

    return LaunchDescription(
        [argumento_dispositivo, argumento_visor, nodo_camara, proceso_visor]
    )
