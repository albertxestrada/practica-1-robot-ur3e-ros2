# Estado del proyecto: Práctica 1, datos cinemáticos del robot UR3e con ROS 2

**Asignatura:** Robótica y Automatización Inteligente, Universidad de Deusto
**Fecha de entrega:** 30 de noviembre de 2026
**Última actualización:** 27 de noviembre de 2026

**Equipo:**

- Alberto Estrada: suscriptor, cálculo de aceleración, guardado en CSV, ingesta inteligente y trayectoria Joint
- Juan Camilo Bolaños: trayectorias Lineal y Circular y mensaje ROS 2 personalizado

Las instrucciones de ejecución y comprobación están en [README.md](README.md).

## Estado por requisito

| Requisito | Parte | Responsable | Implementado | Probado en simulación |
|---|---|---|---|---|
| Suscriptor de `/joint_states` | Obligatoria | Alberto | Sí | Sí (antes de añadir el mensaje propio) |
| Trayectoria Joint | Obligatoria | Alberto | Sí | Sí |
| Posición, velocidad y aceleración en CSV | Obligatoria | Alberto | Sí | Sí, con Joint |
| Trayectoria Lineal | Obligatoria | Juan Camilo | Sí | Pendiente |
| Trayectoria Circular | Obligatoria | Juan Camilo | Sí | Pendiente |
| Ingesta inteligente | Opcional | Alberto | Sí | Pendiente de comprobar las filas en reposo |
| Mensaje ROS 2 personalizado | Opcional | Juan Camilo | Sí | Pendiente |

## Resultado de las pruebas

Prueba de la trayectoria Joint en simulación (27 de noviembre): `joint.csv` con 5461 líneas (cabecera y 5460 muestras), todas con las 19 columnas completas. La prueba se hizo antes de integrar la publicación del mensaje personalizado en el suscriptor.

## Componentes

### Suscriptor (`suscriptor_articulaciones.py`)

- Lee `/joint_states` y selecciona las seis articulaciones del brazo en un orden fijo.
- Calcula la aceleración por diferencia finita hacia atrás: `a = (v_actual - v_previa) / dt`. El mensaje `JointState` no la incluye.
- Guarda un CSV por trayectoria en `/tmp/datos_trayectorias/`, con la marca de tiempo del mensaje.
- Solo guarda si hay una trayectoria activa y alguna articulación supera 0,001 rad/s.
- Publica cada muestra guardada en `/estado_cinematico`.

### Trayectorias

| Archivo | Movimiento | Señal en `/trayectoria_activa` |
|---|---|---|
| `trayectoria_joint.py` | Home, izquierda, derecha y regreso | `joint` |
| `trayectoria_Lineal.py` | 10 cm hacia abajo, subida y vuelta a home | `lineal` |
| `trayectoria_Circular.py` | Círculo horizontal de 8 cm de radio | `circular` |

Todas envían una cadena vacía al terminar y usan la clase `ControlRobot` de `pruebas/pruebas/control_robot.py`.

### Mensaje personalizado (`interfaces_practica_1`)

`EstadoArticulaciones.msg` agrupa `timestamp`, `posicion`, `velocidad` y `aceleracion`. Está en un paquete `ament_cmake` propio porque la generación de interfaces lo requiere.

## Cambios sobre el ejemplo `control_robot.py`

Respecto a `ejemplos/control_robot.py`, la copia que usan las trayectorias añade:

- Una pausa de 0,5 s tras arrancar el hilo del ejecutor. Se añadió al investigar el error `cannot use Destroyable because destruction was requested`; no se confirmó que sea su única causa.
- Mensajes de registro durante la conexión con MoveIt.

La lógica de movimiento no cambia.

## Problemas encontrados y soluciones

| Problema | Causa | Solución |
|---|---|---|
| CSV solo con la cabecera | La trayectoria Joint solo movía el robot a home; si ya estaba allí no había movimiento | Recorrer dos configuraciones más y volver a home |
| Avisos de inicio que podían perderse | Se publicaban antes de que el suscriptor estuviera conectado | La trayectoria Joint espera a que haya un suscriptor |
| Filas sin aceleración | La pinza publica en `/joint_states` sin velocidades | El suscriptor descarta esos mensajes |
| El suscriptor no arrancaba tras añadir el mensaje | Nombre de paquete incorrecto en el `import` y publicador sin crear | Corregidos el `import` y la creación del publicador |

---

# Estado del proyecto: Práctica 2, ingesta, calibración y procesamiento de imágenes

**Fecha de entrega:** 15 de diciembre de 2026
**Última actualización:** 8 de diciembre de 2026

**Equipo:**

- Alberto Estrada: captura de imágenes y aplicación de la calibración
- Juan Camilo Bolaños: publicador de la cámara y calibración

Las instrucciones de ejecución y comprobación están en [README.md](README.md).

## Estado por requisito

| Requisito | Responsable | Implementado | Probado con imágenes sintéticas | Probado con cámara real |
|---|---|---|---|---|
| 1. Publicador de imágenes | Juan Camilo | Sí: puente por red; launch de `usb_cam` incluido | No aplica | Puente: sí. `usb_cam`: no |
| 2. Captura de 10 imágenes distintas | Alberto | Sí | Sí | Sí, con el puente por red |
| 3. Calibración con `camera_calibration` | Juan Camilo | Sí, 1920x1080 | No aplica | Sí, con el puente por red |
| 4. Aplicación de la calibración con `cv_bridge` y OpenCV | Alberto | Sí | Sí | Sí, con el puente por red |
| Calidad de código | Ambos | Sí | | |

## Decisión sobre la cámara

El equipo solo dispone de macOS y Windows, y `usb_cam` necesita un dispositivo de vídeo de Linux accesible desde el contenedor. Como alternativa se publica en `/usb_cam/image_raw` el vídeo de una cámara por red con `webcam_bridge.py`. Con ella se hicieron la captura, la calibración y la corrección. El enunciado pide `usb_cam`, por lo que el requisito 1 se cumple mediante esta alternativa y no con ese paquete. La justificación completa está en el README.

## Resultado de las pruebas

Prueba en el contenedor con `image_tools cam2image` a 640x480 (8 de diciembre):

- `practica2_vision` compila.
- La captura guardó 10 de 10 imágenes con el umbral por defecto.
- El corrector publicó la imagen corregida a unos 30 Hz.
- Sin archivo de calibración, el corrector indica la ruta que falta.
- Con los cambios posteriores, el paquete compila y los dos launch cargan sus argumentos. El publicador no se puede ejecutar sin una cámara en el equipo.
- Con `config/calibracion.yaml`, el corrector publica con imágenes de 1920x1080 y rechaza las de 640x480.
- El equipo probó los programas con una cámara física conectada por red mediante `webcam_bridge.py`, no con `usb_cam`.

## Componentes

| Archivo | Función | Topics |
|---|---|---|
| `publicador_camara.launch.py` | Arranca `usb_cam` y el visor | Publica `/usb_cam/image_raw` |
| `calibracion_camara.launch.py` | Arranca `cameracalibrator` | Lee `/usb_cam/image_raw` |
| `visor_imagenes.py` | Muestra las imágenes | Lee `/usb_cam/image_raw` |
| `captura_imagenes.py` | Guarda 10 imágenes distintas | Lee `/usb_cam/image_raw` |
| `corrector_imagen.py` | Corrige la distorsión | Lee `/usb_cam/image_raw`, publica `/practica2/imagen_corregida` |

## Problemas encontrados y soluciones

| Problema | Causa | Solución |
|---|---|---|
| Sin cámara en el contenedor en macOS | Docker Desktop no expone la cámara del equipo | Desarrollar con imágenes sintéticas y validar con cámara en otro equipo |
| `camera_calibration` no disponible | No está en la imagen del contenedor | Instalarlo antes de calibrar |

## Consideraciones

- La calibración incluida se obtuvo con la cámara por red, a 1920x1080. No corresponde a una cámara de `usb_cam`, configurada a 640x480.
- El launch de `usb_cam` no se ha probado con una cámara.
- La calibración solo es válida para la cámara con la que se obtuvo.
- `webcam_bridge.py` requiere escribir la dirección de la cámara en la constante `URL_CAMARA`.
- Las pruebas con cámara real se hicieron con la versión anterior del puente. La versión actual se ha probado en el contenedor con un vídeo de prueba.

