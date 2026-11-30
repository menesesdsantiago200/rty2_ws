"""SLAM con slam_toolbox (modo asincrono) para el RTY2.

Primero lanzar la simulacion:
    ros2 launch rty2_gazebo rty2_gz.launch.py rviz:=false
Luego:
    ros2 launch rty2_navigation slam.launch.py
Y manejar con teleop. Para guardar el mapa:
    ros2 run nav2_map_server map_saver_cli -f ~/rty2_ws/src/rty2_navigation/maps/rty2_map --ros-args -p use_sim_time:=true

Basado en ras_navigation/launch/slam.launch.py de la clase.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_nav = get_package_share_directory('rty2_navigation')
    pkg_slam_toolbox = get_package_share_directory('slam_toolbox')

    use_sim_time = LaunchConfiguration('use_sim_time')
    slam_params = LaunchConfiguration('params')

    slam = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_slam_toolbox, 'launch', 'online_async_launch.py')),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'slam_params_file': slam_params,
        }.items(),
    )

    rviz = Node(
        package='rviz2', executable='rviz2', output='screen',
        arguments=['-d', os.path.join(pkg_nav, 'rviz', 'slam.rviz')],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(LaunchConfiguration('rviz')),
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true'),
        DeclareLaunchArgument('params',
                              default_value=os.path.join(pkg_nav, 'config', 'slam.yaml'),
                              description='Archivo de configuracion de slam_toolbox'),
        DeclareLaunchArgument('rviz', default_value='true'),
        slam,
        rviz,
    ])
