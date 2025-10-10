# Auto Car Navigation Setup - My Complete Journey

## 🎉 IT FINALLY WORKED!

After hours of debugging, I got Nav2 navigation working with my differential drive robot in Gazebo. This document explains **everything I tried**, what failed, and what ultimately worked.

---

## The Problem I Was Facing

I started with a working Nav2 configuration from a mecanum wheel robot (from `automaticaddison/yahboom_rosmaster`), and I needed to adapt it for my differential drive robot. 

**Initial Issue:** The navigation stack kept crashing immediately on startup with this error:
```
[ERROR] [docking_server]: Charging dock plugins not given!
[ERROR] [lifecycle_manager_navigation]: Failed to change state for node: docking_server
```

The problem was that **Nav2 in ROS 2 Jazzy includes a docking_server by default** in all launch files (`bringup_launch.py` and `navigation_launch.py`). Since I don't have docking configured (and don't need it for my project), the docking_server would:
1. Crash immediately on startup
2. Prevent the entire navigation stack from activating
3. Block the lifecycle manager, stopping all other nodes

**Result**: No map visible in RViz, no navigation working, constant errors in the terminal.

---

## What I Tried (That Didn't Work)

### Attempt 1: Setting `use_composition=False`
I thought maybe composition mode was the issue, so I tried:
```python
use_composition=False
```
**Result:** ❌ Failed - Docking server still launched and crashed

### Attempt 2: Adding Empty Dock Plugins
I tried adding an empty dock plugins list to the parameters:
```yaml
docking_server:
  ros__parameters:
    dock_plugins: []
```
**Result:** ❌ Failed - Got parameter parsing errors

### Attempt 3: Creating Dummy Dock Plugin Config
I tried creating a minimal dummy configuration:
```yaml
docking_server:
  ros__parameters:
    controller_frequency: 50.0
    dock_plugins: ['simple_charging_dock']
    simple_charging_dock:
      plugin: 'opennav_docking::SimpleChargingDock'
      # minimal params
```
**Result:** ❌ Failed - Still crashed because I don't have the actual dock plugin configured

### Attempt 4: Using Nav2's Standard Launch Files
I tried using Nav2's `bringup_launch.py` and `navigation_launch.py` directly.
**Result:** ❌ Failed - They all hardcode the docking_server, no way to disable it

---

## The Solution - What Finally Worked


After realizing Nav2's architecture hardcodes docking_server everywhere, I decided to **bypass Nav2's standard launch files completely** and create my own navigation launch file.

### 1. **Created Custom Navigation Launch File** (The Breakthrough!)

I created `/launch/navigation_no_docking.launch.py` that launches **only the nodes I actually need**, completely excluding the problematic docking_server.

**My approach:**
- Instead of using `nav2_bringup`'s `navigation_launch.py`, I manually launched each Nav2 node individually
- Created my own `lifecycle_manager_navigation` to manage only the nodes I need
- Passed the same `nav2_params.yaml` to each node for configuration

**Nodes I Included:**
- ✅ `controller_server` (MPPI controller for path following)
- ✅ `smoother_server` (path smoothing)
- ✅ `planner_server` (global path planning)
- ✅ `behavior_server` (recovery behaviors like backup, spin, wait)
- ✅ `bt_navigator` (behavior tree navigator - the brain)
- ✅ `waypoint_follower` (for following waypoint sequences)
- ✅ `velocity_smoother` (smooth velocity commands to avoid jerky motion)
- ✅ `collision_monitor` (safety monitoring)
- ✅ `lifecycle_manager_navigation` (manages all the above)
- ❌ **NO docking_server** (excluded entirely!)

This was the key insight: **I don't need Nav2's launch files at all - I can launch the individual nodes myself.**

### 2. **Fixed the Missing Map Frame Issue**

After getting the docking issue solved, I faced another problem: **The map wasn't showing in RViz!**

Looking at the TF tree, I realized the `map` frame didn't exist. The transform chain was broken:
- `odom → base_footprint → base_link` ✅ (from Gazebo)
- `map → odom` ❌ (missing!)

**Why?** AMCL publishes the `map→odom` transform, but AMCL won't start publishing until it gets an initial pose. But I can't set an initial pose in RViz if the map frame doesn't exist yet. **Chicken and egg problem!**

**My Solution:** Add a `static_transform_publisher` node in the main launch file to publish a temporary `map→odom` identity transform at startup:

```python
Node(
    package='tf2_ros',
    executable='static_transform_publisher',
    name='static_map_to_odom_publisher',
    arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
    parameters=[{'use_sim_time': True}]
)
```

**How it works:**
1. Static publisher creates the `map` frame immediately → Map visible in RViz
2. I can now set the initial pose in RViz (2D Pose Estimate)
3. AMCL receives the initial pose and starts localizing
4. AMCL takes over publishing `map→odom` transform (the static one gets overridden)

**Result:** ✅ Map visible immediately, can set initial pose, AMCL works perfectly!

### 3. **Adapted Nav2 Parameters for Differential Drive**

I had a working config from a mecanum wheel robot, but my robot is differential drive (2-wheeled). I needed to make critical changes:

#### **AMCL (Localization) - What I Changed:**
```yaml
robot_model_type: "nav2_amcl::DifferentialMotionModel"  # Was: OmniMotionModel
```
- ✅ Changed to `DifferentialMotionModel` (correct for my 2-wheeled robot)
- ✅ Set `laser_model_type: "likelihood_field"` (better scan matching than beam)
- ✅ Increased responsiveness: `update_min_a: 0.05`, `update_min_d: 0.05`
- ✅ Tuned for my lidar: `laser_max_range: 12.0`, `max_beams: 720`
- ✅ Adjusted particle filter parameters for better localization

#### **Controller Server (MPPI) - Critical Changes:**
```yaml
motion_model: "DiffDrive"  # Was: "Ackermann" in some configs
vy_max: 0.0                # Differential drive CANNOT move sideways!
vx_min: 0.0                # Forward only (can enable reverse later)
```
- ✅ Set `motion_model: "DiffDrive"` (matches my robot's kinematics)
- ✅ **All Y-axis velocities = 0.0** (differential drive cannot strafe)
- ✅ Added all advanced MPPI tuning parameters from working reference
- ✅ Set `min_y_velocity_threshold: 0.5` (critical for differential drive)
- ✅ Tuned all critic weights (PathAlign, GoalAngle, PathFollow, etc.)

**Note:** This took me a while to figure out - if you don't set the motion model correctly, the robot will try to move in ways it physically can't!

#### **Costmaps (Safety) - My Tuning:**
```yaml
inflation_radius: 1.75      # Conservative - robot keeps good distance from obstacles
cost_scaling_factor: 2.58
robot_radius: 0.15          # Actual size of my robot
```
- ✅ Started with conservative `inflation_radius: 1.75m` (can tune down if too cautious)
- ✅ Added `denoise_layer` to local costmap (filters noisy lidar scans)
- ✅ Set proper obstacle detection ranges: `raytrace_min_range: 0.20`, `obstacle_min_range: 0.20`
- ⚠️ **Note to self:** If robot is too cautious or gets stuck, reduce inflation_radius to 1.0 or even 0.5

#### **Velocity Smoother - Much Better Acceleration:**
```yaml
max_accel: [0.3, 0.0, 3.2]   # Smooth acceleration (was too aggressive before)
max_decel: [-0.5, 0.0, -3.2] # Smooth deceleration
max_velocity: [0.5, 0.0, 2.5]
```
- ✅ Reduced acceleration for smoother motion (no jerky starts)
- ✅ All Y-axis values = 0.0 (differential drive)
- ✅ This made a HUGE difference in motion quality!

#### **Behavior Server - Recovery Behaviors:**
- ✅ Added `drive_on_heading` behavior (drive straight for recovery)
- ✅ Added `assisted_teleop` behavior (for manual control assistance)
- ✅ Set velocity and acceleration limits for safe recovery

#### **Additional Configurations I Added:**
- ✅ Planner server configuration (NavFn planner)
- ✅ Map saver configuration (for saving maps from SLAM)
- ✅ Collision monitor (extra safety layer)
- ✅ SLAM toolbox (for future mapping sessions)
- ✅ Minimal dummy docking_server config (just in case something tries to reference it)

**Mistakes I Made:**
- Initially added collision_monitor configuration twice (copy-paste error!)
- Forgot to change motion model from Ackermann at first
- Didn't realize Y-axis velocities needed to be exactly 0.0, not just small values

### 4. **Final Launch File Structure**

My `autocar_navigation.launch.py` now does this in order:

```
1. Launch Gazebo + Robot
   └─ IncludeLaunchDescription(auto_car_gazebo.launch.xml)
   
2. Publish static map→odom transform (temporary, until AMCL takes over)
   └─ Node: static_transform_publisher
   
3. Start Localization
   └─ IncludeLaunchDescription(localization_launch.py)
      ├─ map_server (loads the map)
      ├─ amcl (localization)
      └─ lifecycle_manager_localization
      
4. Start Navigation (MY CUSTOM LAUNCH!)
   └─ IncludeLaunchDescription(navigation_no_docking.launch.py)
      ├─ controller_server
      ├─ smoother_server
      ├─ planner_server
      ├─ behavior_server
      ├─ bt_navigator
      ├─ waypoint_follower
      ├─ velocity_smoother
      ├─ collision_monitor
      └─ lifecycle_manager_navigation
```

**Key insight:** I split localization (uses Nav2's standard launch) from navigation (uses my custom launch without docking).

---

## Files I Kept vs Deleted

### **Files I Created/Modified:**
1. ✅ `launch/navigation_no_docking.launch.py` - **MY CUSTOM SOLUTION** (140 lines)
2. ✅ `launch/autocar_navigation.launch.py` - Main launch file (updated with static TF)
3. ✅ `config/nav2_params.yaml` - Fully tuned for differential drive (500+ lines)

### **Files I Kept:**
- ✅ `launch/localization.launch.py` - For running localization separately if needed
- ✅ `launch/mapping.launch.py` - For SLAM mapping sessions
- ✅ `maps/my_world_map.yaml` & `.pgm` - My map files

### **Files I Deleted (obsolete):**
- ❌ `launch/bringup_navigation.launch.py` - Was trying to use Nav2's bringup (didn't work)
- ❌ `launch/map_loader.launch.py` - Redundant with localization.launch.py
- ❌ `launch/navigation.launch.py` - Old broken version before I made custom one
- ❌ `LAUNCH_FIX.md` - Old notes from failed attempts
- ❌ `NAVIGATION_CONFIG_CHANGES.md` - Old notes, now in this README

---

## My Final File Structure

```
auto_car_navigation/
├── launch/
│   ├── autocar_navigation.launch.py          ← MAIN LAUNCH (use this!)
│   ├── navigation_no_docking.launch.py       ← MY CUSTOM SOLUTION ⭐
│   ├── localization.launch.py                ← For localization only
│   └── mapping.launch.py                     ← For SLAM mapping
├── config/
│   ├── nav2_params.yaml                      ← FULLY TUNED ⭐
│   ├── amcl_params.yaml                      ← (not used anymore)
│   └── slam_params.yaml                      ← For SLAM
├── maps/
│   ├── my_world_map.yaml                     ← My map
│   └── my_world_map.pgm                      ← Map image
└── README.md                                  ← You're reading it!
```

---

## How I Use It Now

### **To Launch Navigation:**
```bash
cd ~/auto_car
colcon build
source install/setup.bash
ros2 launch auto_car_navigation autocar_navigation.launch.py
```

### **What Happens:**
1. Gazebo opens with my robot spawned
2. RViz opens with map already visible (thanks to static TF!)
3. All Nav2 nodes launch successfully
4. Terminal shows all nodes in "active" state ✅
5. **No docking_server errors!** 🎉

### **In RViz - My Workflow:**

**Step 1: Set Initial Pose** (2D Pose Estimate button)
- Click on the map where my robot is in Gazebo
- Drag to set the orientation (arrow direction)
- **Important:** Make sure Fixed Frame is `map` (not `base_link`)
- AMCL particles appear and converge around the robot

**Step 2: Set Navigation Goal** (2D Goal Pose button)
- Click where I want the robot to go
- Drag to set goal orientation
- Green path appears immediately
- Robot starts navigating! 🚗

### **What I See Working:**
- ✅ Gazebo window with my robot
- ✅ RViz window with map fully visible
- ✅ Robot correctly localized on map
- ✅ Lidar scans overlaid on map
- ✅ Costmaps (local and global) shown
- ✅ Planned path (green line from robot to goal)
- ✅ Robot navigates smoothly, avoids obstacles
- ✅ **IT ACTUALLY WORKS!** 😭

---

## Parameters I Can Tune Later

### **If my robot is too cautious / gets stuck near obstacles:**
```yaml
# In nav2_params.yaml, in both local_costmap and global_costmap:
inflation_radius: 1.75  # Try: 1.0 → 0.5 → 0.35
```
Smaller = robot gets closer to obstacles (faster paths but less safe)

### **If I want to enable reverse motion:**
```yaml
# In controller_server:
vx_min: 0.0  # Change to: -0.35 or -0.5
```
Currently robot only goes forward. Negative allows backing up.

### **If movements feel too sluggish:**
```yaml
# In velocity_smoother:
max_accel: [0.3, 0.0, 3.2]  # Increase first value: [0.5, 0.0, 3.2]
```
Higher = faster acceleration (but less smooth)

### **If I need to adjust robot size:**
```yaml
# In both costmaps:
robot_radius: 0.15  # Measure actual robot and update
```
Must match actual robot dimensions for safety!

---

## Why My Solution Works

1. **No Docking Server** = No crashes = Navigation stack activates properly ✅
2. **Static TF at startup** = Map visible immediately in RViz ✅
3. **Correct motion model** = DifferentialMotionModel for my 2-wheeled robot ✅
4. **Proper parameters** = All configs tuned for differential drive (no Y velocity) ✅
5. **Conservative settings** = Safe navigation with room to tune ✅
6. **Custom launch architecture** = Full control over which nodes launch ✅

---

## Troubleshooting (For Future Me)

### Problem: Map not visible in RViz?
**Check:**
- Is `static_transform_publisher` running? → `ros2 node list | grep static`
- Is the map frame in TF tree? → `ros2 run tf2_tools view_frames` (creates frames.pdf)
- Is Fixed Frame set to `map` in RViz?

### Problem: AMCL warnings about initial pose?
**This is normal!** AMCL complains until I set the initial pose:
- Use "2D Pose Estimate" button in RViz
- Make sure I'm clicking on the map where robot actually is in Gazebo
- Frame must be `map`, not `base_link`

### Problem: Robot doesn't move when I set a goal?
**Check node states:**
```bash
ros2 lifecycle get /controller_server
ros2 lifecycle get /bt_navigator
ros2 lifecycle get /planner_server
```
All should show: `active [3]`

**If not active:**
```bash
ros2 node list  # Verify all nodes are running
ros2 topic echo /cmd_vel  # Check if commands are being published
```

### Problem: Navigation nodes not starting?
**Check logs:**
```bash
ros2 node list  # Should NOT see /docking_server
ros2 topic list  # Should see /cmd_vel, /plan, /local_plan, etc.
```

**If docking_server appears in node list:**
- I'm using the wrong launch file!
- Use: `autocar_navigation.launch.py` (mine)
- NOT: `bringup_launch.py` (Nav2's standard)

### Problem: Robot oscillates or doesn't follow path well?
**Try tuning MPPI critics:**
```yaml
# In nav2_params.yaml, controller_server critics:
PathFollowCritic.weight: 5.0  # Increase for better path following
GoalCritic.weight: 5.0        # Increase to reach goal more directly
```

---

## What I Learned

1. **Nav2 Jazzy Architecture Issue**: Docking is hardcoded in launch files even when not needed
   - Solution: Don't use Nav2's launch files, create custom ones

2. **TF Tree is Critical**: Every frame must exist and be connected
   - Map frame must exist before you can set initial pose
   - Solution: Static TF publisher as temporary bridge

3. **Motion Model Matters**: DifferentialMotionModel ≠ OmniMotionModel
   - Differential drive: 2 wheels, cannot strafe
   - Omni/Mecanum: Can move in any direction
   - Wrong model = robot tries impossible motions

4. **Parameters Must Match Hardware**: 
   - No Y velocity for differential drive (physically impossible)
   - Robot radius must be accurate
   - Lidar parameters must match actual sensor

5. **Start Conservative, Then Tune**:
   - High inflation radius = safe but slow
   - Low acceleration = smooth but sluggish  
   - Can always increase performance after it works safely

6. **Copy-Paste is Dangerous**:
   - I duplicated collision_monitor config (wasted hours debugging)
   - Always check for duplicates in large config files

---

## Credits & References

- **Base Configuration:** `automaticaddison/yahboom_rosmaster` (GitHub)
  - Excellent working Nav2 setup for mecanum robot
  - I adapted it for differential drive

- **Nav2 Documentation:** https://navigation.ros.org/
  - MPPI controller documentation
  - Costmap parameters reference

- **Key Insight:** Realizing I could bypass Nav2's launch files entirely
  - This was the breakthrough after many failed attempts

---

## Quick Reference (For Future Me)

### Important Topics:
```bash
/cmd_vel          # Velocity commands (after smoothing)
/cmd_vel_nav      # Raw commands from controller
/odom             # Odometry from Gazebo
/scan             # Lidar data
/map              # Static map from map_server
/goal_pose        # Navigation goals from RViz
/plan             # Global path from planner
/local_plan       # Local path from controller
```

### Transform Frames:
```
map → odom → base_footprint → base_link → lidar_link
  ↑      ↑           ↑
AMCL   Gazebo    Robot URDF
(or static TF initially)
```

### Useful Commands:
```bash
# Check node states
ros2 lifecycle list /controller_server

# Monitor velocity commands
ros2 topic echo /cmd_vel

# View TF tree
ros2 run tf2_tools view_frames

# Check parameters
ros2 param list /controller_server

# Monitor navigation status
ros2 topic echo /behavior_tree_log
```

### Launch With Custom Arguments:
```bash
# Use different map
ros2 launch auto_car_navigation autocar_navigation.launch.py \
    map:=/path/to/different_map.yaml

# Use different parameters file
ros2 launch auto_car_navigation autocar_navigation.launch.py \
    params_file:=/path/to/custom_params.yaml
```

---

## Next Steps (Future Improvements)

- [ ] Test navigation in different worlds (my_world2.sdf, my_world3.sdf)
- [ ] Fine-tune inflation_radius for faster paths
- [ ] Enable reverse motion (set vx_min to negative)
- [ ] Test waypoint following (multiple goals)
- [ ] Try different planners (NavFn vs Smac)
- [ ] Record rosbags of successful navigation runs
- [ ] Create more maps with SLAM
- [ ] Test recovery behaviors (backup, spin, wait)
- [ ] Tune MPPI critics for better path following
- [ ] Add dynamic obstacles in Gazebo for testing

---

**Date Created:** October 10, 2025  
**Status:** ✅ WORKING - NAVIGATION SUCCESSFUL!  
**Version:** ROS 2 Jazzy, Nav2, Gazebo Harmonic  
**Hours of Debugging:** Too many to count 😅  
**Final Feeling:** 🎉 FUCK YEAH IT WORKS! 🎉
