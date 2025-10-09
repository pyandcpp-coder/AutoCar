import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    nav_pkg_path = get_package_share_directory('auto_car_navigation')
    map_file_path = os.path.join(nav_pkg_path, 'maps', 'my_world_map.yaml')

    map_server_node = Node(
        package='nav2_map_server',
        executable='map_server',
        name='map_server',
        output='screen',
        parameters=[
            {'use_sim_time': True},
            {'yaml_filename': map_file_path}
        ]
    )

    lifecycle_manager_map_server_node = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_map_server',
        output='screen',
        parameters=[
            {'use_sim_time': True},
            {'autostart': True},
            {'node_names': ['map_server']}
        ]
    )

    # YOUR FIX: Add the static transform publisher to link map -> odom
    # This creates the 'map' frame in the TF tree.
    static_transform_publisher_node = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_map_to_odom_publisher',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
        parameters=[{'use_sim_time': True}]
    )

    return LaunchDescription([
        map_server_node,
        lifecycle_manager_map_server_node,
        static_transform_publisher_node  #on
    ])