# Auto Car Navigation Setup - COMPLETE SOLUTION

---

## The Problem We Faced

**Nav2 in ROS 2 Jazzy includes a docking_server by default** in all launch files (`bringup_launch.py` and `navigation_launch.py`). Since we don't have docking configured (and don't need it), the docking_server would:
1. Crash immediately on startup
2. Prevent the entire navigation stack from activating
3. Block the lifecycle manager, stopping all other nodes

**Result**: No map visible, no navigation, constant errors.

---

## The Solution - What We Did

### 1. **Created Custom Navigation Launch File** (Most Important!)

We created `/launch/navigation_no_docking.launch.py` that launches **only the nodes we need**, excluding the problematic docking_server:

**Nodes Included:**
- ✅ `controller_server` (MPPI controller for path following)
- ✅ `smoother_server` (path smoothing)
- ✅ `planner_server` (global path planning)
- ✅ `behavior_server` (recovery behaviors)
- ✅ `bt_navigator` (behavior tree navigator)
- ✅ `waypoint_follower` (following waypoints)
- ✅ `velocity_smoother` (smooth velocity commands)
- ✅ `collision_monitor` (safety monitoring)
- ✅ `lifecycle_manager_navigation` (manages all the above)
- ❌ **NO docking_server** (excluded!)

### 2. **Added Static Map→Odom Transform Publisher**

Added a `static_transform_publisher` node in the main launch file to publish the `map→odom` transform at startup:
```python
Node(
    package='tf2_ros',
    executable='static_transform_publisher',
    name='static_map_to_odom_publisher',
    arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
    parameters=[{'use_sim_time': True}]
)
```

**Why?** This creates the `map` frame in the TF tree so:
- The map is visible in RViz immediately
- You can set the initial pose
- Once AMCL gets the initial pose, it takes over publishing this transform

### 3. **Updated Nav2 Parameters** (`nav2_params.yaml`)

Based on a proven working configuration, we made these key changes:

#### **AMCL (Localization):**
- ✅ `robot_model_type: "nav2_amcl::DifferentialMotionModel"` (correct for your robot)
- ✅ `laser_model_type: "likelihood_field"` (better scan matching)
- ✅ `update_min_a: 0.05` (more responsive to rotation)
- ✅ `update_min_d: 0.05` (more responsive to translation)
- ✅ `laser_max_range: 12.0` (matches your lidar)
- ✅ `max_beams: 720` (matches your lidar)

#### **Controller Server (MPPI):**
- ✅ `motion_model: "DiffDrive"` (correct for differential drive)
- ✅ `vy_max: 0.0` (no sideways movement)
- ✅ `vx_min: 0.0` (forward motion only initially)
- ✅ Added all advanced MPPI tuning parameters
- ✅ Enhanced all critic parameters with thresholds and weights
- ✅ `min_y_velocity_threshold: 0.5` (correct for diff drive)

#### **Costmaps (Safety):**
- ⚠️ `inflation_radius: 1.75m` (conservative - can tune down if too cautious)
- ✅ `cost_scaling_factor: 2.58`
- ✅ Added `denoise_layer` to local costmap (filters noisy scans)
- ✅ `robot_radius: 0.15m` (adjust based on your actual robot)
- ✅ `raytrace_min_range: 0.20`
- ✅ `obstacle_min_range: 0.20`

#### **Velocity Smoother:**
- ✅ `max_accel: [0.3, 0.0, 3.2]` (much smoother acceleration)
- ✅ `max_decel: [-0.5, 0.0, -3.2]` (much smoother deceleration)
- ✅ `max_velocity: [0.5, 0.0, 2.5]`
- ✅ All Y-axis values = 0.0 (differential drive)

#### **Behavior Server:**
- ✅ Added `drive_on_heading` and `assisted_teleop` behaviors
- ✅ Added velocity and acceleration limits

#### **Added New Nodes:**
- ✅ Planner server configuration
- ✅ Map saver configuration  
- ✅ Collision monitor (safety)
- ✅ SLAM toolbox (for future mapping)

#### **Docking Server:**
- ✅ Added minimal dummy configuration (prevents parameter errors if accidentally launched)

### 4. **Main Launch File Structure** (`autocar_navigation.launch.py`)

```
1. Start Gazebo + Robot (auto_car_gazebo.launch.xml)
2. Publish static map→odom transform (static_transform_publisher)
3. Start Localization (localization_launch.py) → Map Server + AMCL
4. Start Navigation (navigation_no_docking.launch.py) → All nav nodes WITHOUT docking
```

---

## File Structure (Keep These!)

```
auto_car_navigation/
├── launch/
│   ├── autocar_navigation.launch.py          ← Main launch file (USE THIS)
│   ├── navigation_no_docking.launch.py       ← Custom nav without docking (IMPORTANT!)
│   ├── localization.launch.py                ← For localization only
│   └── mapping.launch.py                     ← For SLAM mapping
├── config/
│   ├── nav2_params.yaml                      ← All navigation parameters (TUNED!)
│   ├── amcl_params.yaml                      ← (Can remove if not used separately)
│   └── slam_params.yaml                      ← For SLAM
├── maps/
│   ├── my_world_map.yaml                     ← Your map
│   └── my_world_map.pgm                      ← Map image
└── README.md                                  ← This file!
```

---

## How to Use

### **Launch Navigation:**
```bash
cd ~/auto_car
colcon build
source install/setup.bash
ros2 launch auto_car_navigation autocar_navigation.launch.py
```

### **In RViz:**
1. **Set Initial Pose** (2D Pose Estimate button):
   - Click and drag on the map where your robot is located in Gazebo
   - Make sure the arrow points in the robot's facing direction
   - Frame must be `map` (not `base_link`)

2. **Set Navigation Goal** (2D Goal Pose button):
   - Click and drag where you want the robot to go
   - Robot will plan and navigate to the goal

### **What You'll See:**
- ✅ Gazebo window with robot
- ✅ RViz window with map visible
- ✅ Robot localizes on map
- ✅ Laser scans visible
- ✅ Costmaps (local and global)
- ✅ Planned path (green line)
- ✅ Robot navigates to goal!

---

## Key Parameters to Tune

### **If robot is too cautious / gets stuck:**
```yaml
# In nav2_params.yaml, both costmaps:
inflation_radius: 1.75  # Reduce to: 1.0 → 0.5 → 0.35
```

### **If you want reverse motion:**
```yaml
# In controller_server:
vx_min: 0.0  # Change to: -0.35 or -0.5
```

### **If movements are too sluggish:**
```yaml
# In velocity_smoother:
max_accel: [0.3, 0.0, 3.2]  # Increase to: [0.5, 0.0, 3.2]
```

### **Verify your robot size:**
```yaml
# In both costmaps:
robot_radius: 0.15  # Adjust based on actual robot size
```

---

## Why This Works

1. **No Docking Server** = No crashes = Navigation stack activates properly
2. **Static TF at startup** = Map visible immediately in RViz
3. **Correct motion model** = DifferentialMotionModel for your 2-wheeled robot
4. **Proper parameters** = Tuned for differential drive (no Y velocity/acceleration)
5. **Conservative settings** = Safer navigation with tunable parameters

---

## Troubleshooting

### Map not visible?
- Check if `static_transform_publisher` is running: `ros2 node list`
- Check TF tree: `ros2 run tf2_tools view_frames`

### AMCL warnings about initial pose?
- Normal! Set initial pose in RViz (2D Pose Estimate)
- Make sure frame is `map`, not `base_link`

### Robot doesn't move?
- Check if lifecycle_manager_navigation is active
- Check: `ros2 lifecycle get /controller_server`
- Should be: `active [3]`

### Navigation nodes not starting?
- Check logs: `ros2 node list`
- Verify all nodes are present (no docking_server should be listed)

---

## What We Learned

1. **Nav2 Jazzy has a design issue**: Docking is hardcoded in launch files even when not needed
2. **Solution**: Create custom launch files without docking
3. **TF tree matters**: Map frame must exist for RViz to show the map
4. **Motion model is critical**: DifferentialMotionModel ≠ OmniMotionModel
5. **Parameters must match hardware**: No Y velocity for differential drive robots

---

## Credits

Configuration based on proven working setup from:
- GitHub: `automaticaddison/yahboom_rosmaster`
- Adapted for differential drive robot
- Docking server completely removed
- Static TF publisher added

---

## Quick Reference

### Topics:
- `/cmd_vel` - Velocity commands (after smoothing)
- `/odom` - Odometry from Gazebo
- `/scan` - Lidar data
- `/map` - Static map
- `/goal_pose` - Navigation goals

### Frames:
- `map` → `odom` → `base_footprint` → `base_link` → `lidar_link`

### Launch Arguments:
```bash
# Use a different map:
ros2 launch auto_car_navigation autocar_navigation.launch.py \
    map:=/path/to/different_map.yaml

# Use different parameters:
ros2 launch auto_car_navigation autocar_navigation.launch.py \
    params_file:=/path/to/custom_params.yaml
```

---

**Date:** October 10, 2025  
**Status:** ✅ WORKING  
**Version:** ROS 2 Jazzy, Nav2, Gazebo Harmonic
