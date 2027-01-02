# orangepi@orangepizero2w:~$ lsusb
# Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
# Bus 001 Device 002: ID 05e3:0610 Genesys Logic, Inc. Hub
# Bus 001 Device 003: ID 0edc:2050 YJXU502S USB Camera
# Bus 001 Device 004: ID 0edc:2050 YJXU502S USB Camera
# Bus 001 Device 005: ID 1a86:7523 QinHeng Electronics CH340 serial converter
# Bus 002 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
# Bus 003 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
# Bus 004 Device 001: ID 1d6b:0001 Linux Foundation 1.1 root hub
# Bus 005 Device 001: ID 1d6b:0001 Linux Foundation 1.1 root hub
# Bus 006 Device 001: ID 1d6b:0001 Linux Foundation 1.1 root hub

import cv2
import rclpy
from rclpy.lifecycle import (
    LifecycleNode,
    LifecyclePublisher,
    TransitionCallbackReturn,
)
from sensor_msgs.msg import CompressedImage
from std_msgs.msg import String


class CameraNode(LifecycleNode):
    def __init__(self):
        super().__init__('camera_node')
        self.is_activated = False
        self.camera_status = None
        self.camera_status_sub = None
        self.picture_pub: LifecyclePublisher | None = None
        self.timer = None
        self.cap = None

        self.declare_parameter('camera_index', 0)
        self.declare_parameter('camera_device', '')
        self.declare_parameter('frame_width', 640)
        self.declare_parameter('frame_height', 480)
        self.declare_parameter('jpeg_quality', 80)

        self.get_logger().info('Camera Node created')

    def on_configure(self, state):
        self.get_logger().info('IN on_configure state')
        # front_on, front_off, back_on, back_off, all_off
        self.camera_status_sub = self.create_subscription(
            String, 'control/camera/status', self.handle_camera_status, 10
        )
        self.picture_pub = self.create_lifecycle_publisher(
            CompressedImage, 'robot/camera/image/compressed', 10
        )

        camera_device = self.get_parameter('camera_device').value
        camera_source = (
            camera_device
            if camera_device
            else self.get_parameter('camera_index').value
        )
        self.cap = cv2.VideoCapture(camera_source)
        if not self.cap.isOpened():
            self.get_logger().error(f'Failed to open camera {camera_source}')
            self.cap.release()
            self.cap = None
            return TransitionCallbackReturn.FAILURE

        self.cap.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            self.get_parameter('frame_width').value,
        )
        self.cap.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            self.get_parameter('frame_height').value,
        )
        self.get_logger().info('Returning SUCCESS')
        return TransitionCallbackReturn.SUCCESS

    def on_activate(self, state):
        self.get_logger().info('IN on_activate state')
        result = super().on_activate(state)
        if result != TransitionCallbackReturn.SUCCESS:
            return result

        self.is_activated = True
        self.set_camera_state('front_on')
        # 5 pictures in one second
        self.timer = self.create_timer(0.2, self.timer_callback)
        return TransitionCallbackReturn.SUCCESS

    def on_deactivate(self, state):
        self.get_logger().info('IN on_deactivate state')
        self.is_activated = False
        self.set_camera_state('all_off')
        self.destroy_capture_timer()
        return super().on_deactivate(state)

    def on_cleanup(self, state):
        self.get_logger().info('IN on_cleanup state')
        self.destroy_capture_timer()
        self.release_camera()
        return super().on_cleanup(state)

    def on_shutdown(self, state):
        self.get_logger().info('IN on_shutdown state')
        self.destroy_capture_timer()
        self.release_camera()
        return super().on_shutdown(state)

    def handle_camera_status(self, msg: String):
        if not self.is_activated:
            return
        command = msg.data
        self.set_camera_state(command)

    def set_camera_state(self, command):
        if command not in {'front_on', 'front_off', 'back_on', 'back_off', 'all_off'}:
            self.get_logger().error(f'Unknown command: {command}')
            return

        if command == 'front_on':
            # Activate front camera
            pass
        if command == 'front_off':
            # Deactivate front camera
            pass
        if command == 'back_on':
            # Activate back camera
            pass
        if command == 'back_off':
            # Deactivate back camera
            pass
        if command == 'all_off':
            # Deactivate  front and back camera
            pass
        self.camera_status = command

    def timer_callback(self):
        if self.cap is None or self.picture_pub is None:
            return

        ret, frame = self.cap.read()
        if not ret:
            self.get_logger().warning('Failed to read a frame from the camera')
            return

        # Pack picture using configurable JPEG quality.
        encoded, buffer = cv2.imencode(
            '.jpg',
            frame,
            [
                int(cv2.IMWRITE_JPEG_QUALITY),
                self.get_parameter('jpeg_quality').value,
            ],
        )
        if not encoded:
            self.get_logger().warning('Failed to encode camera frame as JPEG')
            return

        msg = CompressedImage()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.format = 'jpeg'
        msg.data = buffer.tobytes()
        self.picture_pub.publish(msg)

    def destroy_capture_timer(self):
        if self.timer is not None:
            self.destroy_timer(self.timer)
            self.timer = None

    def release_camera(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None


def main(args=None):
    rclpy.init(args=args)
    node = CameraNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
