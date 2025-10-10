# Launch File Fix - Docking Server Error

## Problem
The launch was failing with this error:
```
[ERROR] [docking_server]: Charging dock plugins not given!
[ERROR] [lifecycle_manager_navigation]: Failed to change state for node: docking_server
[ERROR] [lifecycle_manager_navigation]: Failed to bring up all requested nodes. Aborting bringup.
```

## Root Cause
Nav2's `bringup_launch.py` in ROS 2 Jazzy **includes the docking_server by default**, but you don't have docking configured (and don't need it). When the docking_server tried to start without proper configuration, it failed and aborted the entire navigation stack.

## Solution
Modified `autocar_navigation.launch.py` to:
1. Use `localization_launch.py` for map server + AMCL
2. Use `navigation_launch.py` for navigation nodes (which excludes docking_server)
3. Instead of using `bringup_launch.py` (which includes everything + docking)

## What Changed

### Before:
```python
# Single launch that included docking_server
start_ros2_navigation_cmd = IncludeLaunchDescription(
    PythonLaunchDescriptionSource(
        os.path.join(nav2_bringup_pkg, 'launch', 'bringup_launch.py')
    ),
    ...
)
```

### After:
```python
# Separate localization (map + AMCL)
start_localization_cmd = IncludeLaunchDescription(
    PythonLaunchDescriptionSource(
        os.path.join(nav2_bringup_pkg, 'launch', 'localization_launch.py')
    ),
    ...
)

# Separate navigation (planner, controller, behaviors, etc. - NO docking)
start_navigation_cmd = IncludeLaunchDescription(
    PythonLaunchDescriptionSource(
        os.path.join(nav2_bringup_pkg, 'launch', 'navigation_launch.py')
    ),
    ...
)
```

## Now Running

The launch file will now start:
- ✅ Gazebo simulation
- ✅ Map server (loads your map)
- ✅ AMCL (localization)
- ✅ Controller server (MPPI controller)
- ✅ Planner server
- ✅ Behavior server
- ✅ BT Navigator
- ✅ Waypoint follower
- ✅ Velocity smoother
- ✅ Collision monitor
- ❌ **NO docking_server** (not needed)

## How to Run

```bash
cd ~/auto_car
source install/setup.bash
ros2 launch auto_car_navigation autocar_navigation.launch.py
```

## Next Steps After Launch

1. **Wait for Gazebo to fully load**
2. **Set initial pose in RViz** (2D Pose Estimate button)
   - Click and drag on the map where your robot is
3. **Set navigation goal** (2D Goal Pose button)
   - Click and drag where you want the robot to go

The AMCL warnings will stop once you set the initial pose!
