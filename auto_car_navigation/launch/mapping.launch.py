# In auto_car_navigation/launch/mapping.launch.py
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    # Path to the robot simulation launch file
    robot_sim_launch_path = os.path.join(
        get_package_share_directory('auto_car_bringup'),
        'launch',
        'auto_car_gazebo.launch.xml'
    )
    
    # Path to your slam_params.yaml file
    slam_params_path = os.path.join(
        get_package_share_directory('auto_car_navigation'),
        'config',
        'slam_params.yaml'
    )

    # Include the robot simulation launch file
    robot_simulation = IncludeLaunchDescription(
        AnyLaunchDescriptionSource([robot_sim_launch_path])
    )
    
    # Launch the SLAM Toolbox node
    start_async_slam_toolbox_node = Node(
        parameters=[
          slam_params_path,
          {'use_sim_time': True}
        ],
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen'
    )

    # Launch the Lifecycle Manager to manage the SLAM node
    lifecycle_manager_slam = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_slam',
        output='screen',
        parameters=[
            {'use_sim_time': True},
            {'autostart': True},
            {'node_names': ['slam_toolbox']}
        ]
    )

    return LaunchDescription([
        robot_simulation,
        start_async_slam_toolbox_node,
        lifecycle_manager_slam
    ])