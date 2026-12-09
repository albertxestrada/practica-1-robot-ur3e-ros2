# Práctica 1: Extracción y análisis de datos cinemáticos del robot UR3e con ROS 2

**Asignatura:** Robótica y Automatización Inteligente, Universidad de Deusto
**Equipo:** Alberto Estrada y Juan Camilo Bolaños

El proyecto ejecuta tres trayectorias en un UR3e (articular, lineal y circular) y registra la posición, velocidad y aceleración de sus seis articulaciones, con un archivo CSV por trayectoria. Se ejecuta sobre ROS 2 Jazzy dentro de Docker.

## Estructura del proyecto

```
.
├── lab.sh / lab.bat / lab.ps1       Scripts para arrancar y usar el entorno
├── docker-compose.yml, dockerfiles/ Imagen de ROS 2 Jazzy con escritorio web
├── ejemplos/                        Ejemplos originales de la asignatura
└── ros_workspace/src/
    ├── practica1_robot/             Paquete propio de la práctica
    │   ├── practica1_robot/
    │   │   ├── suscriptor_articulaciones.py   Lectura, cálculo, CSV y mensaje propio
    │   │   ├── trayectoria_joint.py           Trayectoria articular
    │   │   ├── trayectoria_Lineal.py          Trayectoria lineal
    │   │   └── trayectoria_Circular.py        Trayectoria circular
    │   ├── package.xml
    │   └── setup.py
    ├── interfaces_practica_1/       Paquete del mensaje personalizado
    │   └── msg/EstadoArticulaciones.msg
    ├── pruebas/pruebas/
    │   └── control_robot.py         Clase ControlRobot que usan las trayectorias
    ├── launcher_robots_lab_robotica/  Lanzadores de simulación y robot real
    └── rg2_driver/                    Driver de la pinza
```

`control_robot.py` es el ejemplo de la asignatura, con una pausa de 0,5 s tras arrancar el ejecutor y mensajes de registro durante la conexión con MoveIt. Las trayectorias lo importan desde esa ruta, por lo que la carpeta `pruebas` es necesaria.

## Cómo funciona

```
trayectoria_*.py ──/trayectoria_activa──► suscriptor_articulaciones.py ──► <nombre>.csv
robot UR3e       ──/joint_states───────► suscriptor_articulaciones.py ──► /estado_cinematico
```

1. Cada trayectoria publica su nombre (`joint`, `lineal` o `circular`) en `/trayectoria_activa` y una cadena vacía al terminar.
2. El suscriptor lee `/joint_states` y descarta los mensajes de la pinza, que comparten topic y no incluyen velocidades.
3. La aceleración no viene en el mensaje: se calcula como la diferencia de velocidad entre dos muestras dividida por el tiempo transcurrido.
4. **Ingesta inteligente:** solo se guardan datos si hay una trayectoria activa y alguna articulación supera 0,001 rad/s.
5. **Mensaje personalizado:** cada muestra guardada se publica también en `/estado_cinematico` con el tipo `interfaces_practica_1/msg/EstadoArticulaciones` (`timestamp`, `posicion`, `velocidad`, `aceleracion`).

| Trayectoria | Movimiento |
|---|---|
| Joint | Desde home, dos configuraciones simétricas a izquierda y derecha, y regreso |
| Lineal | El efector baja 10 cm en línea recta, sube y vuelve a home |
| Circular | El efector describe un círculo horizontal de 8 cm de radio |

## Requisitos

- Git
- Docker (Docker Desktop en Windows y macOS). Si no está instalado: `./lab.sh instalar-docker`

En Windows, sustituir `./lab.sh` por `.\lab.bat` en todos los comandos.

## Ejecución en simulación

Se necesitan cuatro terminales. El número de robot puede ser 203, 204, 205 o 206.

### Terminal 1: arrancar, compilar y simular

Abrir antes Docker Desktop (o el servicio de Docker).

```bash
git clone https://github.com/albertxestrada/practica-1-robot-ur3e-ros2.git
```

```bash
cd practica-1-robot-ur3e-ros2
```

```bash
./lab.sh iniciar
```

La primera vez se construye la imagen, lo que puede tardar varios minutos.

```bash
./lab.sh compilar
```

```bash
./lab.sh sim 206
```

El escritorio con la simulación está en `http://localhost:6081` (contraseña `laboratorio`). Dejar esta terminal abierta.

### Terminal 2: suscriptor

Desde la carpeta del proyecto:

```bash
./lab.sh terminal
```

Ya dentro del contenedor:

```bash
ros2 run practica1_robot suscriptor_articulaciones
```

No imprime datos hasta que empieza una trayectoria. Debe seguir abierto mientras se ejecutan las tres.

### Terminal 3: trayectorias

```bash
./lab.sh terminal
```

Ejecutar una cada vez, esperando a que termine:

```bash
ros2 run practica1_robot trayectoria_joint
```

```bash
python3 ~/ros_workspace/src/practica1_robot/practica1_robot/trayectoria_Lineal.py
```

```bash
python3 ~/ros_workspace/src/practica1_robot/practica1_robot/trayectoria_Circular.py
```

## Comprobación de resultados

### Terminal 4

```bash
./lab.sh terminal
```

**Archivos generados**, uno por trayectoria:

```bash
wc -l /tmp/datos_trayectorias/*.csv
```

Deben aparecer `joint.csv`, `lineal.csv` y `circular.csv`, todos con más de una línea.

**Columnas completas** (`timestamp` más posición, velocidad y aceleración de 6 articulaciones):

```bash
for f in /tmp/datos_trayectorias/*.csv; do echo "$f"; awk -F, '{print NF}' "$f" | sort | uniq -c; done
```

Cada archivo debe mostrar un único valor: `19`.

**Ingesta inteligente** (filas con el robot quieto):

```bash
awk -F, 'NR>1{m=0; for(i=8;i<=13;i++){v=$i+0; if(v<0)v=-v; if(v>0.001)m=1} if(!m)s++} END{print "filas quietas:", s+0}' /tmp/datos_trayectorias/joint.csv
```

El resultado esperado es 0. Un valor muy bajo puede deberse al redondeo a 6 decimales en el umbral.

**Mensaje personalizado.** Ejecutar este comando antes de lanzar una trayectoria; mostrará el primer mensaje publicado:

```bash
ros2 topic echo /estado_cinematico --once
```

**Copiar los CSV al equipo anfitrión** (desde una terminal fuera del contenedor, en la carpeta del proyecto):

```bash
docker compose cp desktop:/tmp/datos_trayectorias ./datos_trayectorias
```

Los CSV se sobrescriben en cada ejecución y se pierden si se elimina el contenedor.

## Parar el entorno

`Ctrl+C` detiene la simulación y el suscriptor. Para parar el contenedor:

```bash
./lab.sh parar
```

## Problemas frecuentes

| Problema | Solución |
|---|---|
| Docker no está en ejecución | Abrir Docker Desktop y esperar a que esté listo |
| `Package 'practica1_robot' not found` | Ejecutar `./lab.sh compilar` y abrir una terminal nueva |
| `No hay suscriptor` al lanzar Joint | Arrancar antes `suscriptor_articulaciones` |
| No hay ningún contenedor en marcha | Ejecutar `./lab.sh iniciar` |
| `lab.sh` no es ejecutable | Usar `bash lab.sh iniciar` |
| Permisos al compilar en Linux | `chmod -R a+rwX ros_workspace` |
| El contenedor se bloquea por memoria | `LAB_MEM=6g LAB_CPUS=2 ./lab.sh iniciar` |

En los equipos del laboratorio (Linux con X11) se puede usar `./lab.sh iniciar --lab` o `--lab-gpu`.

---

# Práctica 2: Ingesta, calibración y procesamiento de imágenes con ROS 2

**Equipo:** Alberto Estrada y Juan Camilo Bolaños

El proyecto publica en ROS 2 las imágenes de una cámara, captura 10 imágenes distintas, calibra la cámara con `camera_calibration` y aplica esa calibración con OpenCV. El robot UR3e no interviene.

## Tareas

| # | Tarea | Responsable |
|---|---|---|
| 1 | Publicar las imágenes de la cámara (`usb_cam`; ver la solución adoptada) | Juan Camilo |
| 2 | Suscriptor que captura y almacena 10 imágenes distintas | Alberto |
| 3 | Calibrar la cámara con `camera_calibration` | Juan Camilo |
| 4 | Aplicar la calibración con OpenCV, convirtiendo con `cv_bridge` | Alberto |

El estado de cada una está en [ESTADO_PROYECTO.md](ESTADO_PROYECTO.md).

## Conexión de la cámara: solución adoptada

El enunciado pide publicar las imágenes con `usb_cam`. Ese paquete necesita un dispositivo de vídeo de Linux (`/dev/video*`) y el equipo solo dispone de ordenadores con macOS y Windows:

- En macOS, Docker Desktop no expone la cámara del ordenador al contenedor.
- El servicio `desktop` del entorno, el único utilizable fuera de Linux, no tiene acceso a los dispositivos del ordenador anfitrión.

La solución adoptada es `webcam_bridge.py`: un nodo propio que lee con OpenCV el vídeo de una cámara accesible por la red local, lo convierte con `cv_bridge` y lo publica como `sensor_msgs/Image` en `/usb_cam/image_raw`, el mismo topic que usa `usb_cam` en este proyecto. Así la captura, la calibración y la corrección funcionan sin cambios con cualquiera de las dos fuentes.

**Alcance:** las pruebas con cámara real se hicieron con este puente, no con `usb_cam`. El launch y los parámetros de `usb_cam` se incluyen para equipos Linux con cámara USB, pero no se han probado con una cámara.

## Estructura

```
ros_workspace/src/practica2_vision/      Paquete propio de la práctica
├── practica2_vision/
│   ├── captura_imagenes.py        Captura de 10 imágenes (tarea 2)
│   ├── corrector_imagen.py        Corrección de distorsión (tarea 4)
│   ├── visor_imagenes.py          Muestra las imágenes recibidas
│   └── webcam_bridge.py           Publicador desde cámara por red (usado en las pruebas)
├── launch/
│   ├── publicador_camara.launch.py    Arranca usb_cam y el visor (tarea 1)
│   └── calibracion_camara.launch.py   Arranca el calibrador (tarea 3)
├── config/
│   ├── usb_cam_params.yaml        Parámetros de la cámara (640x480)
│   ├── calibracion.yaml           Calibración de la cámara por red (1920x1080)
│   └── calibracion_ejemplo.yaml   Valores inventados, solo para pruebas
├── package.xml
└── setup.py
```

## Calibración incluida

`config/calibracion.yaml` se obtuvo a **1920x1080** con una cámara conectada por red mediante `webcam_bridge.py`. Por tanto:

- Para reproducir el resultado hay que publicar las imágenes con `webcam_bridge.py` desde esa misma cámara.
- Con `usb_cam` (640x480) u otra cámara hay que calibrar de nuevo (tarea 3), guardar el resultado en `config/calibracion.yaml` y compilar. El corrector rechaza las imágenes de otra resolución.

## Cómo funciona

```
cámara ──/usb_cam/image_raw──► captura_imagenes.py ──► 10 archivos PNG
cámara ──/usb_cam/image_raw──► corrector_imagen.py ──► /practica2/imagen_corregida y ventana
(cámara: webcam_bridge.py, o usb_cam en Linux)
```

- **Captura:** cada imagen se convierte con `cv_bridge`, se pasa a gris y se compara con todas las ya guardadas. Se guarda si la diferencia media de píxeles supera 5 niveles (sobre 255). Al llegar a 10, el programa termina.
- **Corrección:** se leen la matriz de la cámara y los coeficientes de distorsión del YAML y se aplica `cv2.undistort`. Las imágenes con una resolución distinta a la de la calibración se rechazan.

## Preparación

Seguir los requisitos de la Práctica 1. Después, desde la carpeta del proyecto:

```bash
./lab.sh iniciar
```

```bash
./lab.sh compilar
```

Para el puente, la cámara y el ordenador deben estar en la misma red. La cámara USB con `usb_cam` requiere un anfitrión Linux y `./lab.sh iniciar --lab`.

Las terminales que abren ventanas deben ejecutarse en el escritorio del contenedor (en el entorno por defecto, `http://localhost:6081`).

## Ejecución con cámara

### Terminal 1: publicador (tarea 1)

**Con cámara por red (solución usada).** Escribir la dirección del vídeo de la cámara en la constante `URL_CAMARA` de `webcam_bridge.py`, y ejecutar:

```bash
ros2 run practica2_vision webcam_bridge
```

Comprobar que llegan imágenes:

```bash
ros2 topic hz /usb_cam/image_raw
```

**Con cámara USB en Linux (`usb_cam`, sin probar con cámara):**

```bash
ros2 launch practica2_vision publicador_camara.launch.py
```

Admite `video_device:=/dev/video2` y `mostrar_visor:=false`.

### Terminal 2: captura (tarea 2)

```bash
ros2 run practica2_vision captura_imagenes
```

Hay que mover la escena para que las imágenes sean distintas. Se guardan en `ros_workspace/capturas_practica2/`.

### Terminal 3: calibración (tarea 3)

`camera_calibration` no viene instalado en el contenedor:

```bash
sudo apt update && sudo apt install ros-jazzy-camera-calibration
```

```bash
ros2 launch practica2_vision calibracion_camara.launch.py tablero:=8x6 cuadro:=0.025
```

`tablero` son las esquinas interiores del tablero y `cuadro` el lado de cada cuadro en metros; ajustar al tablero usado. Con `webcam_bridge.py`, o si el calibrador se queda esperando el servicio `set_camera_info`, añadir `sin_servicio:=true`. El resultado se copia a `ros_workspace/src/practica2_vision/config/calibracion.yaml` y se vuelve a compilar.

### Terminal 4: corrección (tarea 4)

```bash
ros2 run practica2_vision corrector_imagen
```

Muestra la imagen original y la corregida, usando `config/calibracion.yaml`. Se cierra con `q`. A 1920x1080 la ventana de comparación es muy ancha.

## Prueba sin cámara

En una terminal, publicar imágenes sintéticas:

```bash
ros2 run image_tools cam2image --ros-args -p burger_mode:=true -p width:=640 -p height:=480 -r image:=/usb_cam/image_raw
```

En otra, capturar:

```bash
ros2 run practica2_vision captura_imagenes
```

Y corregir con la calibración de ejemplo:

```bash
ros2 run practica2_vision corrector_imagen --ros-args -p archivo_calibracion:=$HOME/ros_workspace/src/practica2_vision/config/calibracion_ejemplo.yaml
```

La imagen corregida aparece deformada porque los valores de ejemplo son inventados.

Para probar sin cámara la calibración real, publicar las imágenes sintéticas con `-p width:=1920 -p height:=1080` y ejecutar `ros2 run practica2_vision corrector_imagen` sin parámetros.

## Comprobación de resultados

```bash
ls ~/ros_workspace/capturas_practica2/
```

Deben aparecer de `captura_01.png` a `captura_10.png`.

```bash
ros2 topic hz /practica2/imagen_corregida
```

Con el corrector en marcha debe mostrar una frecuencia de publicación.

## Problemas frecuentes

| Problema | Solución |
|---|---|
| La captura no llega a 10 | Mover la escena, o añadir `--ros-args -p umbral_diferencia:=1.0` |
| `No existe el archivo de calibración` | Copiar `calibracion.yaml` a `config/` y ejecutar `./lab.sh compilar` |
| `Imagen de 640x480, calibración de 1920x1080` | Calibrar la cámara que se está usando |
| `usb_cam` no arranca por el formato | Cambiar `pixel_format` a `yuyv2rgb` en `usb_cam_params.yaml` y compilar |
| No se abre ninguna ventana | Ejecutar desde el escritorio del contenedor, o añadir `-p mostrar_ventana:=false` |
