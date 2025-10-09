import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import AnyLaunchDescriptionSource, PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    # Get package share directories
    robot_bringup_pkg_path = get_package_share_directory('auto_car_bringup')
    navigation_pkg_path = get_package_share_directory('auto_car_navigation')

    # Define paths to config files
    map_file_path = os.path.join(navigation_pkg_path, 'maps', 'my_world_map.yaml')
    nav2_params_path = os.path.join(navigation_pkg_path, 'config', 'nav2_params.yaml')

    # Launch the robot simulation
    robot_simulation_launch = IncludeLaunchDescription(
        AnyLaunchDescriptionSource(
            os.path.join(robot_bringup_pkg_path, 'launch', 'auto_car_gazebo.launch.xml')
        )
    )

    # Launch localization (map_server + amcl) 
    localization_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('nav2_bringup'),
                'launch',
                'localization_launch.py'
            )
        ),
        launch_arguments={
            'map': map_file_path,
            'params_file': nav2_params_path,
            'use_sim_time': 'true',
        }.items()
    )

    # Launch Nav2 navigation stack - USE OUR OWN (NO DOCKING BULLSHIT)
    navigation_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(navigation_pkg_path, 'launch', 'navigation.launch.py')
        ),
        launch_arguments={
            'params_file': nav2_params_path,
            'use_sim_time': 'true',
        }.items()
    )
    
    # Add the static transform from map -> odom
    static_transform_publisher_node = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_map_to_odom_publisher',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
        parameters=[{'use_sim_time': True}]
    )

    # Combine all nodes and launch descriptions
    return LaunchDescription([
        robot_simulation_launch,
        localization_launch,
        navigation_launch,
        static_transform_publisher_node
    ])