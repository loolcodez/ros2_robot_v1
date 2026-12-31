# Get the current statePermalink
ros2 lifecycle get /driver_node

# List available transitionsPermalink
ros2 lifecycle list /driver_node

# Configure the node
ros2 lifecycle set /driver_node configure

# Activate it
ros2 lifecycle set /driver_node activate

# Deactivate
ros2 lifecycle set /driver_node deactivate

# Cleanup (back to Unconfigured)
ros2 lifecycle set /driver_node cleanup

# Shutdown
ros2 lifecycle set /driver_node shutdown

# Watch state transitions in real time
ros2 topic echo /driver_node/transition_event


# Listen topics

# Websocket connection status change (old not used anymore)
ros2 topic echo robot/connection/status

# ODO meter
ros2 topic echo robot/wheel_encoders

# Proximity sensors to Nav2
ros2 topic echo robot/tof/front_left
ros2 topic echo robot/tof/front_right
ros2 topic echo robot/tof/back_left
ros2 topic echo robot/tof/back_right

# IMU data
ros2 topic echo robot/imu/data_raw

# Power status
ros2 topic echo robot/power/alert
ros2 topic echo robot/power/shutdown
ros2 topic echo robot/power/battery_voltage

# Steering data
##ros2 topic echo /move/direction <-- not used
ros2 topic echo control/cmd_vel_manual
ros2 topic echo ai/cmd_vel_ai
ros2 topic echo robot/cmd_vel
##ros2 topic echo range <-- not used

# Lights
ros2 topic echo control/cmd_lights
ros2 topic echo robot/lights_status

# Publish on a topic
## ros2 topic pub --once robot/move/direction std_msgs/msg/String "{data: "backward"}"


# Listen sensor publish statistics
ros2 topic hz robot/tof/front_left
ros2 topic hz robot/tof/front_right
ros2 topic hz robot/tof/back_left
ros2 topic hz robot/tof/back_right


# How to Publish & Subscribe to a ROS2 Topic Using Command line
https://www.theconstruct.ai/publish-subscribe-ros2-topic

# ROS2 topic Command Line Tool – Debug ROS2 Topics From the Terminal
https://roboticsbackend.com/ros2-topic-cmd-line-tool-debug-ros2-topics-from-the-terminal

ros2 topic list

/camera_node/transition_event
/diagnostics
/driver_node/transition_event
/joint_states
/light_control_node/transition_event
/odometer_node/transition_event
/odometry/filtered
/odometer_node/transition_event
/odometry/filtered
/parameter_events
power_control_node/transition_event
proximity_sensor_node/transition_event
safety_control_node/transition_event
websocket_node/transition_event

robot/camera/status
control/cmd_lights
robot/lights_status
ai/cmd_vel
control/cmd_vel_manual
robot/cmd_vel
robot/connection/status
robot/imu/data_raw
robot/move/direction
robot/odom_wheel
robot/power/alert
robot/power/battery_status
robot/power/battery_voltage
robot/power/shutdown
robot/tof_back_left
robot/tof_back_right
robot/tof_front_left
robot/tof_front_right
robot/wheel_encoders

robot_description
rosout
set_pose
tf
tf_static

ros2 topic echo /odometry/filtered --once

ros2 topic hz /odometry

ros2 topic echo /odometry/filtered --field twist.twist

ros2 topic echo /wheel_encoders

