# Navigation Configuration Changes Summary

## Overview
Updated `nav2_params.yaml` based on a proven working configuration for a mecanum wheel robot, adapted for your differential drive robot.

---

## Key Changes Made

### 1. **AMCL (Localization) - CRITICAL**
- ✅ **KEPT**: `robot_model_type: "nav2_amcl::DifferentialMotionModel"` (Correct for your robot!)
- ✅ Added `laser_model_type: "likelihood_field"` for better scan matching
- ⚠️ **Changed `update_min_a: 0.2 → 0.05`** (More responsive to rotation changes)
- ⚠️ **Changed `update_min_d: 0.25 → 0.05`** (More responsive to translation)
- ✅ Changed `scan_topic: /scan → scan` (no leading slash is standard)
- ❌ **Removed** `use_map_topic` and `first_map_only` (not in reference, likely unnecessary)

### 2. **Controller Server (MPPI Controller) - IMPORTANT**
- ✅ **KEPT**: `motion_model: "DiffDrive"` (Correct for your robot!)
- ✅ **KEPT**: `vy_max: 0.0` (Differential drive cannot strafe)
- ⚠️ **Changed `vx_min: -0.35 → 0.0`** (Prefer forward motion initially, safer)
- ✅ Added advanced tuning parameters:
  - `ax_max/ax_min`: Acceleration limits
  - `vx_std, vy_std, wz_std`: Noise parameters for trajectory sampling
  - `temperature: 0.3`, `gamma: 0.015`: MPPI algorithm tuning
  - `visualize: false`, `regenerate_noises: false`
  - `TrajectoryVisualizer` section for debugging
- ✅ Enhanced all critic parameters with additional fields from reference
- ✅ Added `min_y_velocity_threshold: 0.5` (correct for differential drive)
- ✅ Added `costmap_update_timeout`, `failure_tolerance`, etc.
- ⚠️ **Relaxed goal tolerances**: `xy: 0.25→0.35`, `yaw: 0.25→0.50` (more realistic)

### 3. **Behavior Server**
- ✅ Added `drive_on_heading` and `assisted_teleop` behaviors
- ✅ Added costmap topic parameters
- ✅ Added velocity and acceleration limits for behaviors

### 4. **Costmaps (Local & Global) - IMPORTANT**
- ⚠️ **Inflation radius: 0.35 → 1.75 meters** (MUCH more conservative obstacle avoidance)
  - This may make navigation safer but could struggle in tight spaces
  - **TUNE THIS** based on your environment!
- ⚠️ **Cost scaling factor: 3.0 → 2.58** (smoother cost gradients)
- ✅ **Local costmap size: 3x3 → 5x5 meters** (larger view for planning)
- ✅ Added `denoise_layer` to local costmap (filters noisy scan data)
- ✅ Added `raytrace_min_range` and `obstacle_min_range: 0.20` to scan sources
- ✅ Added `robot_radius: 0.15` parameter (adjust based on your actual robot size!)
- ✅ Update frequencies: 1.0 → 5.0 Hz (more responsive)
- ✅ Added `track_unknown_space: true` to global costmap

### 5. **Velocity Smoother - CRITICAL**
- ⚠️ **Max linear accel: 2.5 → 0.3 m/s²** (MUCH smoother acceleration)
- ⚠️ **Max linear decel: -2.5 → -0.5 m/s²** (MUCH smoother deceleration)
- ⚠️ **Max angular velocity: 1.9 → 2.5 rad/s** (slightly faster rotation)
- ✅ Added `scale_velocities: False`, `feedback: "OPEN_LOOP"`
- ✅ Added `deadband_velocity` and `velocity_timeout`
- ✅ **KEPT**: All Y-axis velocities at 0.0 (correct for differential drive)

### 6. **New Nodes Added**
- ✅ **Planner Server**: Added with NavFn planner configuration
- ✅ **Map Saver**: For saving maps during SLAM
- ✅ **Collision Monitor**: Safety feature to prevent collisions
- ✅ **SLAM Toolbox**: Full configuration for mapping mode

### 7. **Other Enhancements**
- ✅ Smoother server: Added tolerance, max iterations, and refinement parameters
- ✅ Waypoint follower: Added task executor and pause duration

---

## ⚠️ IMPORTANT TUNING PARAMETERS

### You Should Adjust Based on Your Robot:

1. **`robot_radius: 0.15`** (in both costmaps)
   - Measure your robot's actual footprint
   - Current value: 150mm radius (300mm diameter)

2. **`inflation_radius: 1.75`** (in both costmaps)
   - **START HERE**: If robot can't navigate narrow spaces, reduce this
   - Try values: 1.75 → 1.0 → 0.5 → 0.35
   - Smaller = tighter navigation, but less safety margin

3. **`vx_min: 0.0`** (controller)
   - Changed to 0.0 (no reverse) for initial safety
   - If you want reverse: change to `-0.35` or `-0.5`

4. **Velocity Limits** (velocity_smoother):
   - `max_accel: [0.3, 0.0, 3.2]` - Very conservative
   - If robot feels too sluggish, increase to `[0.5, 0.0, 3.2]`

5. **Lidar Parameters** (amcl):
   - `laser_max_range: 12.0` - Verify this matches your lidar
   - `max_beams: 720` - Verify this matches your lidar

---

## Testing Recommendations

### Phase 1: Static Localization
```bash
# Test AMCL localization first
ros2 launch auto_car_navigation localization.launch.py
```
- Robot should localize on a known map
- Check if position jumps around (tune `update_min_a/d` if needed)

### Phase 2: Navigation in Open Space
```bash
ros2 launch auto_car_navigation navigation.launch.py
```
- Set goal in open area first
- Observe if robot reaches goal smoothly
- If too cautious/slow: reduce `inflation_radius`
- If movements jerky: already improved with new accel limits

### Phase 3: Navigation Near Obstacles
- Test navigation in cluttered environments
- If robot gets stuck: reduce `inflation_radius`
- If robot hits obstacles: increase `inflation_radius`

### Phase 4: Enable Reverse (Optional)
- Change `vx_min: 0.0 → -0.35` in controller
- Robot can now back up when needed
- May help in tight corners

---

## What Was NOT Changed (Kept for Your Robot)

✅ `use_sim_time: True` - Kept for all nodes (simulation)
✅ `robot_model_type: "nav2_amcl::DifferentialMotionModel"` - Correct!
✅ `motion_model: "DiffDrive"` - Correct!
✅ All Y-axis velocities: 0.0 - Correct!
✅ `odom_topic: /odom` or `odom` - As per your setup
✅ Frame IDs: `base_footprint`, `base_link`, `odom`, `map` - Your setup

---

## Nodes That May Need Launch File Updates

Some of these new parameters require nodes to be launched:

1. **collision_monitor** - Add to navigation launch file if not present
2. **planner_server** - Should already be in Nav2 bringup
3. **map_saver** - Useful for SLAM, add if needed
4. **slam_toolbox** - Add to your mapping launch file

---

## Summary

**Major Philosophy Change**: The reference config is more **conservative and smoother**:
- Larger inflation radius (safer but may struggle in tight spaces)
- Smoother acceleration/deceleration (more realistic dynamics)
- More comprehensive critic parameters (better obstacle avoidance)
- Additional safety features (collision monitor)

**Your robot's differential drive nature is preserved** - all critical parameters are correct!

**Next Steps**:
1. Test in simulation first
2. Tune `inflation_radius` based on your environment
3. Adjust `vx_min` if you need reverse capability
4. Fine-tune velocity limits if robot feels too slow/fast
