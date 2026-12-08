"""Launch de la calibración de la cámara (punto 3 de la Práctica 2).

Arranca ``cameracalibrator`` del paquete ``camera_calibration`` escuchando el
topic de la cámara. La cámara (usb_cam o WebcamBridge) debe estar ya en marcha.

Uso:
    ros2 launch practica2_vision calibracion_camara.launch.py
    ros2 launch practica2_vision calibracion_camara.launch.py tablero:=9x6 cuadro:=0.024
    # Con WebcamBridge, que no ofrece el servicio set_camera_info:
    ros2 launch practica2_vision calibracion_camara.launch.py sin_servicio:=true
"""

from typing import List

from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

# Esquinas INTERIORES del tablero (columnas x filas), no número de cuadros.
TABLERO_POR_DEFECTO: str = "8x6"
# Lado de un cuadro en metros: medirlo con regla tras imprimir el tablero.
CUADRO_POR_DEFECTO_M: str = "0.025"
TOPIC_IMAGEN_POR_DEFECTO: str = "/usb_cam/image_raw"
# Espacio de nombres donde el calibrador busca el servicio set_camera_info.
CAMARA_POR_DEFECTO: str = "/usb_cam"
VALOR_VERDADERO: str = "true"


def _crear_calibrador(contexto: LaunchContext) -> List[Node]:
    """Construye el nodo calibrador con los argumentos ya resueltos.

    Se usa OpaqueFunction porque ``--no-service-check`` debe añadirse o no a
    la línea de comandos según un argumento, y eso requiere conocer su valor.

    Args:
        contexto: Contexto del launch con los argumentos resueltos.

    Returns:
        Lista con el nodo de camera_calibration.
    """
    tablero = LaunchConfiguration("tablero").perform(contexto)
    cuadro = LaunchConfiguration("cuadro").perform(contexto)
    topic_imagen = LaunchConfiguration("topic_imagen").perform(contexto)
    camara = LaunchConfiguration("camara").perform(contexto)
    sin_servicio = LaunchConfiguration("sin_servicio").perform(contexto)

    argumentos: List[str] = ["--size", tablero, "--square", cuadro]
    # Sin el servicio, el calibrador se quedaría esperándolo indefinidamente.
    if sin_servicio.lower() == VALOR_VERDADERO:
        argumentos.append("--no-service-check")

    calibrador = Node(
        package="camera_calibration",
        executable="cameracalibrator",
        name="calibrador_camara",
        output="screen",
        arguments=argumentos,
        parameters=[{"camera": camara}],
        remappings=[("image", topic_imagen)],
    )
    return [calibrador]


def generate_launch_description() -> LaunchDescription:
    """Declara los argumentos y añade el calibrador."""
    return LaunchDescription([
        DeclareLaunchArgument(
            "tablero", default_value=TABLERO_POR_DEFECTO,
            description="Esquinas interiores del tablero, p. ej. 8x6"),
        DeclareLaunchArgument(
            "cuadro", default_value=CUADRO_POR_DEFECTO_M,
            description="Lado de un cuadro del tablero en metros"),
        DeclareLaunchArgument(
            "topic_imagen", default_value=TOPIC_IMAGEN_POR_DEFECTO,
            description="Topic de imagen de la cámara"),
        DeclareLaunchArgument(
            "camara", default_value=CAMARA_POR_DEFECTO,
            description="Espacio de nombres de la cámara (servicio set_camera_info)"),
        DeclareLaunchArgument(
            "sin_servicio", default_value="false",
            description="true si la cámara no ofrece set_camera_info (WebcamBridge)"),
        OpaqueFunction(function=_crear_calibrador),
    ])
