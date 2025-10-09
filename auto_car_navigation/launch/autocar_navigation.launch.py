import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import AnyLaunchDescriptionSource, PythonLaunchDescriptionSource

def generate_launch_description():
    # Path to your custom robot's bringup package
    robot_bringup_pkg_path = get_package_share_directory('auto_car_bringup')
    
    # Path to your new navigation package
    navigation_pkg_path = get_package_share_directory('auto_car_navigation')

    # Path to your saved map file
    map_file_path = os.path.join(navigation_pkg_path, 'maps', 'my_world_map.yaml')

    # Path to your nav2 params file
    nav2_params_path = os.path.join(navigation_pkg_path, 'config', 'nav2_params.yaml')

    # Launch your robot simulation
    robot_simulation_launch = IncludeLaunchDescription(
        AnyLaunchDescriptionSource(
            os.path.join(robot_bringup_pkg_path, 'launch', 'auto_car_gazebo.launch.xml')
        )
    )

    # Launch the Nav2 stack
    nav2_bringup_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('nav2_bringup'),
                'launch',
                'bringup_launch.py' # The main Nav2 launch file
            )
        ),
        launch_arguments={
            'map': map_file_path,
            'params_file': nav2_params_path,
            'use_sim_time': 'true'
        }.items()
    )

    return LaunchDescription([
        robot_simulation_launch,
        nav2_bringup_launch
    ])