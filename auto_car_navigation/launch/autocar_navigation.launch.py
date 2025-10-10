import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource, AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    # Define package paths
    auto_car_bringup_pkg = FindPackageShare('auto_car_bringup').find('auto_car_bringup')
    auto_car_navigation_pkg = FindPackageShare('auto_car_navigation').find('auto_car_navigation')
    nav2_bringup_pkg = FindPackageShare('nav2_bringup').find('nav2_bringup')

    # --- Declare Launch Arguments ---
    declare_use_sim_time_cmd = DeclareLaunchArgument(
        name='use_sim_time',
        default_value='true',
        description='Use simulation (Gazebo) clock if true')

    declare_map_cmd = DeclareLaunchArgument(
        name='map',
        default_value=PathJoinSubstitution([auto_car_navigation_pkg, 'maps', 'my_world_map.yaml']),
        description='Full path to the map file to load')

    declare_params_file_cmd = DeclareLaunchArgument(
        name='params_file',
        default_value=PathJoinSubstitution([auto_car_navigation_pkg, 'config', 'nav2_params.yaml']),
        description='Full path to the ROS2 parameters file for Nav2')

    declare_autostart_cmd = DeclareLaunchArgument(
        name='autostart',
        default_value='true',
        description='Automatically startup the Nav2 stack')

    declare_use_composition_cmd = DeclareLaunchArgument(
        name='use_composition',
        default_value='False',
        description='Whether to use composed bringup (set False to exclude docking)')

    declare_use_respawn_cmd = DeclareLaunchArgument(
        name='use_respawn',
        default_value='False',
        description='Whether to respawn if a node crashes')

    declare_namespace_cmd = DeclareLaunchArgument(
        name='namespace',
        default_value='',
        description='Top-level namespace')

    declare_use_namespace_cmd = DeclareLaunchArgument(
        name='use_namespace',
        default_value='false',
        description='Whether to apply a namespace to the navigation stack')

    # --- Retrieve Launch Configurations ---
    use_sim_time = LaunchConfiguration('use_sim_time')
    map_yaml_file = LaunchConfiguration('map')
    nav2_params_file = LaunchConfiguration('params_file')
    autostart = LaunchConfiguration('autostart')
    use_composition = LaunchConfiguration('use_composition')
    use_respawn = LaunchConfiguration('use_respawn')
    namespace = LaunchConfiguration('namespace')
    use_namespace = LaunchConfiguration('use_namespace')

    # --- Define Actions ---
    # 1. Launch the Gazebo simulation and robot
    start_gazebo_cmd = IncludeLaunchDescription(
        AnyLaunchDescriptionSource(
            os.path.join(auto_car_bringup_pkg, 'launch', 'auto_car_gazebo.launch.xml')
        )
    )

    # 2. Launch Nav2 LOCALIZATION (map server + AMCL) - NO DOCKING
    start_localization_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_pkg, 'launch', 'localization_launch.py')
        ),
        launch_arguments={
            'namespace': namespace,
            'map': map_yaml_file,
            'use_sim_time': use_sim_time,
            'params_file': nav2_params_file,
            'autostart': autostart,
            'use_composition': use_composition,
            'use_namespace': use_namespace,
        }.items()
    )

    # 3. Launch Nav2 NAVIGATION (planner, controller, behaviors) - CUSTOM WITHOUT DOCKING
    start_navigation_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(auto_car_navigation_pkg, 'launch', 'navigation_no_docking.launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'params_file': nav2_params_file,
        }.items()
    )

    # 3. Static transform publisher for map->odom (temporary, until AMCL takes over)
    # This creates the 'map' frame in the TF tree so you can see the map in RViz
    # Once you set initial pose in RViz, AMCL will take over publishing this transform
    static_map_to_odom_publisher = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_map_to_odom_publisher',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # --- Create the Launch Description ---
    ld = LaunchDescription()

    # Add the declared arguments
    ld.add_action(declare_use_sim_time_cmd)
    ld.add_action(declare_map_cmd)
    ld.add_action(declare_params_file_cmd)
    ld.add_action(declare_autostart_cmd)
    ld.add_action(declare_use_composition_cmd)
    ld.add_action(declare_use_respawn_cmd)
    ld.add_action(declare_namespace_cmd)
    ld.add_action(declare_use_namespace_cmd)

    # Add the actions to execute
    ld.add_action(start_gazebo_cmd)
    ld.add_action(static_map_to_odom_publisher)  # Add map->odom transform
    ld.add_action(start_localization_cmd)  # Localization (map + AMCL)
    ld.add_action(start_navigation_cmd)  # Navigation (everything else)

    return ld