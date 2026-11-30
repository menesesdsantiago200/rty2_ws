# RTY2 – Carro robot de tres ruedas con ROS 2

Proyecto final de **Junior 2** (RAS Javeriana). RTY2 es un robot móvil diferencial de tres ruedas, diseñado en SolidWorks y simulado en **Gazebo Harmonic** con **ROS 2 Humble**:

- 2 ruedas traseras motrices y 1 rueda loca delantera
- Sensores: **LiDAR 2D**, **cámara de profundidad (RGB-D)** e **IMU**
- Control con **ros2_control** (`diff_drive_controller`)
- Mapeo con **slam_toolbox** y navegación autónoma con **Nav2**

**Video demo:** _(pegar aquí el enlace al video del robot funcionando)_

---

## Estructura del workspace

```text
rty2_ws/src/
├── rty2_description/   URDF/Xacro con macros, mallas del CAD, RViz
│   ├── urdf/rty2.urdf.xacro          ← robot completo (parámetros + llamadas a macros)
│   ├── urdf/rty2_base.xacro          ← chasis + base_footprint
│   ├── urdf/rty2_wheel.xacro         ← macro de rueda (se llama 2 veces)
│   ├── urdf/rty2_caster.xacro        ← rueda loca
│   ├── urdf/rty2_sensors.xacro       ← links de LiDAR, cámara e IMU
│   ├── urdf/inertial_macros.xacro    ← inercias de caja, cilindro y esfera
│   └── launch/display.launch.py
├── rty2_control/       ros2_control: bloque de hardware + diff_drive_controller
├── rty2_gazebo/        mundos SDF, sensores de Gazebo, ros_gz_bridge y launch de simulación
└── rty2_navigation/    slam_toolbox, Nav2 (AMCL), mapas y RViz
```

## Cumplimiento de los requisitos

| Requisito | Dónde está |
|---|---|
| TF completo y consistente | `odom → base_footprint → base_link → {ruedas, caster, lidar, cámara, imu}` (ver paso 4) |
| URDF con visual, colisión, inercia y macros | `rty2_description/urdf/` |
| Simulación en gz-sim con `ros_gz_sim` y launch | `rty2_gazebo/launch/rty2_gz.launch.py` |
| Sensor de render (LiDAR / cámara) | LiDAR `gpu_lidar`, cámara `rgbd_camera` e IMU en `rty2_gazebo/urdf/rty2_sensors.gazebo.xacro` |
| SLAM | `rty2_navigation/launch/slam.launch.py` (slam_toolbox) |
| ros2_control | `rty2_control/` (`diff_drive_controller` + `joint_state_broadcaster`) |
| Navegación Nav2 | `rty2_navigation/launch/nav2.launch.py` |

## Árbol de TF

```text
map ── odom ── base_footprint ── base_link ─┬─ left_wheel_link   (continuous)
 (AMCL/SLAM)  (diff_drive_controller)        ├─ right_wheel_link  (continuous)
                                             ├─ caster_link
                                             ├─ lidar_link
                                             ├─ camera_link ── camera_optical_link
                                             └─ imu_link
```

## Tópicos principales

| Tópico | Tipo | Origen |
|---|---|---|
| `/cmd_vel` | `geometry_msgs/Twist` | teleop / Nav2 → diff_drive_controller |
| `/odom` | `nav_msgs/Odometry` | diff_drive_controller |
| `/scan` | `sensor_msgs/LaserScan` | LiDAR (bridge) |
| `/imu/data` | `sensor_msgs/Imu` | IMU (bridge) |
| `/camera/image`, `/camera/depth_image`, `/camera/points`, `/camera/camera_info` | imagen, profundidad, nube de puntos | cámara RGB-D (bridge) |
| `/map` | `nav_msgs/OccupancyGrid` | slam_toolbox / map_server |

---

## Instalación (Ubuntu 22.04 + ROS 2 Humble + Gazebo Harmonic)

> En las clases se usa ROS 2 Jazzy. Nosotros usamos **Humble**, que oficialmente trae Gazebo Fortress,
> así que Harmonic y `gz_ros2_control` se instalan aparte.

### 1. Gazebo Harmonic y el puente ros_gz para Humble

Gazebo Harmonic se instala desde el repositorio de OSRF (ver <https://gazebosim.org/docs/harmonic/ros_installation>):

```bash
sudo apt-get install curl lsb-release gnupg
sudo curl https://packages.osrfoundation.org/gazebo.gpg --output /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null
sudo apt-get update
sudo apt-get install gz-harmonic ros-humble-ros-gzharmonic
```

No instalar `ros-humble-ros-gz` (es la versión para Fortress y choca con `ros-humble-ros-gzharmonic`).

### 2. Paquetes de ROS 2

```bash
sudo apt install ros-humble-xacro ros-humble-joint-state-publisher-gui \
  ros-humble-ros2-control ros-humble-ros2-controllers \
  ros-humble-teleop-twist-keyboard ros-humble-tf2-tools \
  ros-humble-slam-toolbox ros-humble-navigation2 ros-humble-nav2-bringup
```

### 3. gz_ros2_control desde el código fuente

Para Humble + Harmonic no hay paquete apt: se compila la rama `humble` con `GZ_VERSION=harmonic`.

```bash
cd ~/rty2_ws/src
git clone -b humble https://github.com/ros-controls/gz_ros2_control.git
# solo necesitamos el paquete gz_ros2_control
touch gz_ros2_control/gz_ros2_control_demos/COLCON_IGNORE \
      gz_ros2_control/gz_ros2_control_tests/COLCON_IGNORE \
      gz_ros2_control/ign_ros2_control/COLCON_IGNORE \
      gz_ros2_control/ign_ros2_control_demos/COLCON_IGNORE
```

Recomendamos agregar `export GZ_VERSION=harmonic` al `~/.bashrc`.

## Compilar

```bash
cd ~/rty2_ws
source /opt/ros/humble/setup.bash
export GZ_VERSION=harmonic
colcon build --symlink-install
source install/setup.bash
```

---

## Cómo correr el proyecto

Cada terminal nueva necesita `source ~/rty2_ws/install/setup.bash`.

### 1. Ver el robot en RViz (sin Gazebo)

```bash
ros2 launch rty2_description display.launch.py
```

### 2. Simulación en Gazebo con ros2_control

```bash
ros2 launch rty2_gazebo rty2_gz.launch.py
# mundo vacío:  world_name:=empty.sdf
```

Comprobar los controladores:

```bash
ros2 control list_controllers            # joint_state_broadcaster y diff_drive_controller: active
ros2 control list_hardware_interfaces    # 2 interfaces de velocidad [claimed]
```

### 3. Mover el robot con el teclado

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

### 4. Verificar el árbol de TF y los sensores

```bash
ros2 run tf2_tools view_frames          # genera frames_<fecha>.pdf
ros2 topic hz /scan
ros2 topic hz /imu/data
ros2 topic hz /camera/depth_image
```

### 5. SLAM: crear el mapa

```bash
# Terminal 1
ros2 launch rty2_gazebo rty2_gz.launch.py rviz:=false
# Terminal 2
ros2 launch rty2_navigation slam.launch.py
# Terminal 3: recorrer todo el mundo
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

En vez del teclado se puede usar el recorrido automático:

```bash
python3 ~/rty2_ws/src/rty2_navigation/scripts/explorar.py
```

> El repositorio ya incluye un mapa hecho (`maps/rty2_map.yaml`), así que este paso solo hace falta si se cambia el mundo.

Guardar el mapa y volver a compilar para que se instale:

```bash
ros2 run nav2_map_server map_saver_cli -f ~/rty2_ws/src/rty2_navigation/maps/rty2_map --ros-args -p use_sim_time:=true
cd ~/rty2_ws && colcon build --symlink-install && source install/setup.bash
```

> Para cerrar: Ctrl+C en la terminal del launch. Si las ventanas de Gazebo se quedan abiertas: `pkill -f "gz sim"`.

Mapa generado con slam_toolbox:

![Mapa del mundo RTY2](docs/mapa_slam.png)

### 6. Navegación autónoma con Nav2

```bash
# Terminal 1
ros2 launch rty2_gazebo rty2_gz.launch.py rviz:=false
# Terminal 2
ros2 launch rty2_navigation nav2.launch.py
```

En RViz:
1. AMCL arranca con el robot en el origen del mapa (el punto donde empezó el SLAM). Si el robot no coincide con el mapa, corregirlo con **2D Pose Estimate**.
2. **Nav2 Goal**: marcar el destino. El robot planea la ruta y esquiva los obstáculos.

---

## Notas de diseño

- **Mallas del CAD**: se exportaron de SolidWorks con el eje Y hacia arriba. Se convirtieron a la convención de ROS (X adelante, Y izquierda, Z arriba) y se guardaron como STL en `rty2_description/meshes/`.
- **Rueda loca**: se modela como un link fijo con una esfera de colisión casi sin fricción, que es más estable en Gazebo que un caster con dos articulaciones.
- **Cinemática**: `wheel_radius = 0.0658 m` y `wheel_separation = 0.21 m`. Si cambian `wheel_offset_y` en el xacro, también hay que cambiarlo en `rty2_control/config/rty2_controllers.yaml`.
- **Humble**: el `diff_drive_controller` de Humble escucha `Twist` en `~/cmd_vel_unstamped`; en el plugin de `gz_ros2_control` se remapea a `/cmd_vel` y la odometría a `/odom`.

## Equipo

_David Santiago Meneses Quintana - Dylan Felipe Granados Berdugo_
