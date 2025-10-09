import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import AnyLaunchDescriptionSource, PythonLaunchDescriptionSource

def generate_launch_description():
    # Path to your robot's simulation launch file
    robot_sim_launch_path = os.path.join(
        get_package_share_directory('auto_car_bringup'),
        'launch',
        'auto_car_gazebo.launch.xml'
    )

    # Path to your new navigation package launch files
    nav_launch_path = get_package_share_directory('auto_car_navigation')

    return LaunchDescription([
        IncludeLaunchDescription(
            AnyLaunchDescriptionSource([robot_sim_launch_path])
        ),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(nav_launch_path, 'launch', 'map_loader.launch.py')
            )
        ),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(nav_launch_path, 'launch', 'localization.launch.py')
            )
        ),

        # We will add the navigation launch file here in the next step
    ])