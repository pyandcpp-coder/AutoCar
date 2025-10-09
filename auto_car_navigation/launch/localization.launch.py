import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    # Path to your AMCL parameters file
    config_file_path = os.path.join(
        get_package_share_directory('auto_car_navigation'),
        'config',
        'amcl_params.yaml'
    )

    amcl_node = Node(
        package='nav2_amcl',
        executable='amcl',
        name='amcl',
        output='screen',
        parameters=[config_file_path] 
    )

    lifecycle_manager_amcl_node = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_amcl',
        output='screen',
        parameters=[
            {'use_sim_time': True},
            {'autostart': True},
            {'node_names': ['amcl']}
        ]
    )

    return LaunchDescription([
        amcl_node,
        lifecycle_manager_amcl_node
    ])