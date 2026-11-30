"""RTY2 en Gazebo Harmonic (ROS 2 Humble), movido con ros2_control (diff_drive_controller).

    ros2 launch rty2_gazebo rty2_gz.launch.py
    ros2 launch rty2_gazebo rty2_gz.launch.py world_name:=empty.sdf rviz:=false

Basado en p3dx_ros2_control.launch.py (modulo 9 de la clase):
  1. Gazebo corriendo (-r) con el mundo elegido
  2. ros_gz_bridge: reloj y sensores (LiDAR, IMU, camara de profundidad)
  3. robot_state_publisher con el URDF completo
  4. Spawn del robot con ros_gz_sim create
  5. Controladores: joint_state_broadcaster y luego diff_drive_controller
  6. RViz (opcional)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (AppendEnvironmentVariable, DeclareLaunchArgument,
                            IncludeLaunchDescription, RegisterEventHandler)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from xacro import process_file

ARGUMENTS = [
    DeclareLaunchArgument('world_name', default_value='rty2_world.sdf',
                          description='Mundo dentro de rty2_gazebo/worlds (rty2_world.sdf o empty.sdf)'),
    DeclareLaunchArgument('entity', default_value='rty2'),
    DeclareLaunchArgument('x', default_value='-3.0'),
    DeclareLaunchArgument('y', default_value='0.0'),
    DeclareLaunchArgument('z', default_value='0.05'),
    DeclareLaunchArgument('yaw', default_value='0.0'),
    DeclareLaunchArgument('rviz', default_value='true', description='Abrir RViz'),
]


def robot_description():
    pkg_description = get_package_share_directory('rty2_description')
    xacro_file = os.path.join(get_package_share_directory('rty2_gazebo'),
                              'urdf', 'rty2_gz.urdf.xacro')
    urdf = process_file(xacro_file).toprettyxml(indent='  ')
    # Gazebo no entiende package://, se cambia por la ruta absoluta (igual que en la clase)
    return urdf.replace('package://rty2_description/', f'file://{pkg_description}/')


def generate_launch_description():
    pkg_gazebo = get_package_share_directory('rty2_gazebo')
    bridge_config = os.path.join(pkg_gazebo, 'config', 'bridge_config.yaml')
    rviz_config = os.path.join(pkg_gazebo, 'rviz', 'sim.rviz')

    # 1. Gazebo, CORRIENDO (-r): el controller_manager solo se actualiza si la simulacion corre
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('ros_gz_sim'), 'launch', 'gz_sim.launch.py')),
        launch_arguments={
            'gz_args': ['-r ', PathJoinSubstitution(
                [pkg_gazebo, 'worlds', LaunchConfiguration('world_name')])],
            'on_exit_shutdown': 'true',
        }.items(),
    )

    # 2. Puente de sensores y reloj
    bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge', name='ros_gz_bridge',
        parameters=[{'config_file': bridge_config, 'use_sim_time': True}],
        output='screen',
    )

    # 3. robot_state_publisher
    rsp = Node(
        package='robot_state_publisher', executable='robot_state_publisher', output='screen',
        parameters=[{'use_sim_time': True, 'robot_description': robot_description()}],
    )

    # 4. Spawn
    spawn = Node(
        package='ros_gz_sim', executable='create', output='screen',
        arguments=['-name', LaunchConfiguration('entity'), '-topic', 'robot_description',
                   '-x', LaunchConfiguration('x'), '-y', LaunchConfiguration('y'),
                   '-z', LaunchConfiguration('z'), '-Y', LaunchConfiguration('yaw')],
    )

    # 5. Controladores: primero el broadcaster, luego el diff drive
    jsb_spawner = Node(package='controller_manager', executable='spawner',
                       arguments=['joint_state_broadcaster'], output='screen')
    diff_spawner = Node(package='controller_manager', executable='spawner',
                        arguments=['diff_drive_controller'], output='screen')

    # 6. RViz
    rviz = Node(
        package='rviz2', executable='rviz2', output='screen',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(LaunchConfiguration('rviz')),
    )

    return LaunchDescription(ARGUMENTS + [
        AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH',
                                  os.path.join(get_package_share_directory('rty2_description'), '..')),
        gazebo, bridge, rsp, spawn, rviz,
        RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=[jsb_spawner])),
        RegisterEventHandler(OnProcessExit(target_action=jsb_spawner, on_exit=[diff_spawner])),
    ])
