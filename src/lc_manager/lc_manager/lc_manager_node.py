import time
import json
import threading
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from rclpy.qos import QoSProfile, DurabilityPolicy
from lifecycle_msgs.srv import ChangeState
from lifecycle_msgs.msg import Transition
from std_msgs.msg import String

# Robot states
class RobotState:
    UNCONFIGURED = "UNCONFIGURED"
    IDLE = "IDLE"
    MANUAL = "MANUAL"
    SCAN = "SCAN"
    AUTO_NAV = "AUTO_NAV"
    ERROR = "ERROR"

# Allowed movements from a state to states
# This controls status information and button colors in Control App in tablet
ALLOWED_TRANSITIONS = {
    RobotState.UNCONFIGURED: [],
    RobotState.IDLE: [RobotState.MANUAL],
    RobotState.MANUAL: [RobotState.IDLE, RobotState.SCAN, RobotState.AUTO_NAV],
    RobotState.SCAN: [RobotState.IDLE, RobotState.MANUAL],
    RobotState.AUTO_NAV: [RobotState.IDLE, RobotState.MANUAL],
    RobotState.ERROR: [RobotState.IDLE]
}

# Which nodes must be in lifecycle ACTIVE state in Robot's state
# Nodes not listed here are kept in lifecycle INACTIVE state
ACTIVE_NODES_PER_STATE = {
    RobotState.UNCONFIGURED: [],
    RobotState.IDLE: [],
    RobotState.MANUAL: [
        'proximity_sensor_node', 'safety_control_node', 'camera_node',
        'driver_node', 'power_control_node', 'odometer_node', 'light_control_node'
    ],
    RobotState.SCAN: [
        'proximity_sensor_node', 'safety_control_node', 'camera_node',
        'driver_node', 'power_control_node', 'odometer_node', 'light_control_node'
    ],
    RobotState.AUTO_NAV: [
        'proximity_sensor_node', 'safety_control_node', 'camera_node',
        'driver_node', 'power_control_node', 'odometer_node', 'light_control_node'
    ],
    RobotState.ERROR: [
        # On error sensors are kept active. DriverNode (motors) are switched off!
        'proximity_sensor_node', 'safety_control_node', 'camera_node',
        'power_control_node', 'odometer_node', 'light_control_node'
    ]
}

class LifecycleManagerNode(Node):
    def __init__(self, target_nodes=None):
        super().__init__('lifecycle_manager_node')

        self.target_nodes = target_nodes or [
            'power_control_node',
            'safety_control_node',
            'proximity_sensor_node',
            'odometer_node',
            'camera_node',
            'light_control_node',
            'driver_node'
        ]

        self.lifecycle_clients = {}
        # Follows nodes current state (True = Active, False = Inactive)
        self.node_active_status = {node: False for node in self.target_nodes}

        self.current_state = RobotState.UNCONFIGURED
        self.error_message = ""
        self.state_lock = threading.Lock() # Prevents parallel state changes

        for node_name in self.target_nodes:
            srv_name = f'/{node_name}/change_state'
            self.lifecycle_clients[node_name] = self.create_client(ChangeState, srv_name)

        # Transient Local QoS makes sure that Control App in tablet gets most recent state when connected
        status_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.status_pub = self.create_publisher(String, 'robot/status', status_qos)

        # Listen Control App's state change requests from tablet over Zenoh
        self.cmd_sub = self.create_subscription(String, 'control/set_state', self.handle_state_request, 10)

        # Listen alerts from SafetyNode
        self.error_sub = self.create_subscription(String, 'robot/safety/error', self.handle_safety_error, 10)

        # Publish current robot state regularly once per second
        self.create_timer(1.0, self.publish_status)

        # Startup sequence is run in background thread
        threading.Thread(target=self.startup_robot_sync, daemon=True).start()

    def publish_status(self):
        """Publish current state and allowed next states for Control App in tab (JSON)"""
        payload = {
            "current_state": self.current_state,
            "allowed_transitions": ALLOWED_TRANSITIONS.get(self.current_state, []),
            "error_message": self.error_message
        }
        msg = String()
        msg.data = json.dumps(payload)
        self.get_logger().info(f"Publishing current state {msg.data}")
        self.status_pub.publish(msg)

    def change_node_state(self, node_name: str, transition_id: int) -> bool:
        """Change state of one node"""
        client = self.lifecycle_clients[node_name]
        if not client.wait_for_service(timeout_sec=15.0):
            self.get_logger().error(f'Service {client.srv_name} not found!')
            return False

        request = ChangeState.Request()
        request.transition.id = transition_id
        # Sens asynchnorous state chnage request
        future = client.call_async(request)

        start_time = time.time()
        while not future.done():
            time.sleep(0.01)
            if time.time() - start_time > 20.0:
                self.get_logger().error(f'Timeout waiting for {node_name} state change!')
                return False

        response = future.result() # Wait response asynrohonously
        if response and response.success:
            if transition_id == Transition.TRANSITION_ACTIVATE:
                self.node_active_status[node_name] = True
            elif transition_id == Transition.TRANSITION_DEACTIVATE:
                self.node_active_status[node_name] = False
            return True
        self.get_logger().error(f'Unsuccessful state change for {node_name} {response}!')
        return False

    def startup_robot_sync(self):
        """Switch nodes to CONFIGURED (Inactive) lifecycle state -> Robot's state becomes IDLE"""
        time.sleep(1.0)
        self.publish_status() # Publishes UNCONFIGURED (All buttons light grey in Control App)

        self.get_logger().info('--- Configuring all nodes ---')
        for node_name in self.target_nodes:
            if not self.change_node_state(node_name, Transition.TRANSITION_CONFIGURE):
                self.trigger_error(f"Failed to configure {node_name}")
                return

        with self.state_lock:
            self.current_state = RobotState.IDLE
            self.get_logger().info('Robot is now in IDLE state.')
            self.publish_status()

    def handle_state_request(self, msg: String):
        """Handle Control App request in tablet to change state"""
        self.get_logger().info(f'State change request received: {msg.data}')
        try:
            data = json.loads(msg.data)
            if isinstance(data, dict):
                target_state = data.get("target_state")
            elif isinstance(data, str):
                target_state = data
            else:
                self.get_logger().warn('State request must be a JSON object or a state name.')
                return
        except json.JSONDecodeError:
            target_state = msg.data

        if not isinstance(target_state, str) or not target_state.strip():
            self.get_logger().warn('State request does not contain a valid target_state.')
            return

        target_state = target_state.strip().upper()

        # State change is done in own thread to avoid blocking ROS2 executor
        threading.Thread(target=self._execute_transition, args=(target_state,), daemon=True).start()

    def _execute_transition(self, target_state: str):
        if not self.state_lock.acquire(blocking=False):
            self.get_logger().warn('State transition already in progress, ignoring request.')
            return

        try:
            allowed = ALLOWED_TRANSITIONS.get(self.current_state, [])
            if target_state not in allowed:
                self.get_logger().warn(f'Transition {self.current_state} -> {target_state} is NOT allowed!')
                return

            self.get_logger().info(f'Transitioning: {self.current_state} -> {target_state}')
            desired_active_nodes = ACTIVE_NODES_PER_STATE.get(target_state, [])

            # 1. Deactivate nodes, which should not be ACTIVE in new robot's state
            # This is done in reverse order. DriverNode_node is deactivated first!
            for node_name in reversed(self.target_nodes):
                if node_name not in desired_active_nodes and self.node_active_status[node_name]:
                    if not self.change_node_state(node_name, Transition.TRANSITION_DEACTIVATE):
                        self.trigger_error(f"Failed to deactivate {node_name}", already_locked=True)
                        return

            # 2. Activate nodes, which should be ACTIVE in robot's new state
            for node_name in self.target_nodes:
                if node_name in desired_active_nodes and not self.node_active_status[node_name]:
                    if not self.change_node_state(node_name, Transition.TRANSITION_ACTIVATE):
                        self.trigger_error(f"Failed to activate {node_name}", already_locked=True)
                        return

            # 3. Update state and clear possible old error messages
            self.current_state = target_state
            if target_state == RobotState.IDLE:
                self.error_message = ""

            self.get_logger().info(f'Successfully moved to {self.current_state}')
            self.publish_status()

        finally:
            self.state_lock.release()

    def handle_safety_error(self, msg: String):
        """Handle error message from SafetyNode"""
        self.trigger_error(msg.data)

    def trigger_error(self, reason: str, already_locked=False):
        """Force robot to ERROR state and stop motors"""
        def _error_routine():
            if not already_locked:
                self.state_lock.acquire()
            try:
                self.get_logger().error(f'ENTERING ERROR STATE: {reason}')
                self.error_message = reason
                self.current_state = RobotState.ERROR

                desired_active_nodes = ACTIVE_NODES_PER_STATE[RobotState.ERROR]

                # Deactivate motors first and then apply the rest of ERROR state's node configuration.
                for node_name in reversed(self.target_nodes):
                    if node_name not in desired_active_nodes and self.node_active_status[node_name]:
                        if not self.change_node_state(node_name, Transition.TRANSITION_DEACTIVATE):
                            self.get_logger().error(f'Failed to deactivate {node_name} in ERROR state.')

                for node_name in self.target_nodes:
                    if node_name in desired_active_nodes and not self.node_active_status[node_name]:
                        if not self.change_node_state(node_name, Transition.TRANSITION_ACTIVATE):
                            self.get_logger().error(f'Failed to activate {node_name} in ERROR state.')

                self.publish_status()
            finally:
                if not already_locked:
                    self.state_lock.release()

        if already_locked:
            _error_routine()
        else:
            threading.Thread(target=_error_routine, daemon=True).start()

def main(args=None):
    rclpy.init(args=args)
    manager = LifecycleManagerNode()

    # ROS2 executor runs in own thread
    executor = MultiThreadedExecutor()
    executor.add_node(manager)

    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        manager.destroy_node()
        rclpy.shutdown()

