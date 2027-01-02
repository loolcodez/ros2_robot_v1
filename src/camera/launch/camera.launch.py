from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'camera_device',
            default_value='',
            description='V4L2 device path, for example /dev/v4l/by-id/...-video-index0',
        ),
        Node(
            package='camera',
            executable='camera_node',
            name='camera_node',
            output='screen',
            parameters=[{
                'camera_device': LaunchConfiguration('camera_device'),
            }],
        )
    ])
