#!/usr/bin/env python3
import rclpy
import serial
import math

from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory

# servo angle (deg) at which each joint is physically straight (URDF = 0)
OFFSETS = {'joint1': 90, 'joint2': 90, 'joint3': 90, 'joint4': 90}


class SerialBridge(Node):
    def __init__(self):
        super().__init__('serial_bridge')

        self.esp = serial.Serial(
            '/dev/ttyUSB0',
            115200,
            timeout=1
        )

        self.create_subscription(
            JointTrajectory,
            '/arm_controller/joint_trajectory',
            self.trajectory_callback,
            10
        )

        self.get_logger().info('Serial bridge started')

    #Angle conversion method
    def angle_to_servo(self, radians, offset):
        return round(math.degrees(radians) + offset)

    #Callback for trajectory messages
    def trajectory_callback(self, msg):
        if not msg.points:
            return

        positions = msg.points[-1].positions

        joints = [
            'joint1',
            'joint2',
            'joint3',
            'joint4',
            'joint5'
        ]

        # Ensure all required joints exist
        if not all(joint in msg.joint_names for joint in joints):
            self.get_logger().warn('Missing joint in trajectory')
            return

        # Map joint names to positions
        joint_positions = {
            name: positions[msg.joint_names.index(name)] for name in joints}

        # Convert from radians to servo degrees using each joint's offset
        base     = self.angle_to_servo(joint_positions['joint1'], OFFSETS['joint1'])
        shoulder = self.angle_to_servo(joint_positions['joint2'], OFFSETS['joint2'])
        elbow    = self.angle_to_servo(joint_positions['joint3'], OFFSETS['joint3'])
        wrist    = self.angle_to_servo(joint_positions['joint4'], OFFSETS['joint4'])

        # Gripper: absolute 0 to 90
        gripper = round(math.degrees(joint_positions['joint5']))

        # Constrain angles to valid ranges
        base = max(0, min(120, base))
        shoulder = max(60, min(165, shoulder))
        elbow = max(45, min(160, elbow))
        wrist = max(0, min(140, wrist))
        gripper = max(0, min(90, gripper))

        # Serial command
        command = f'{base},{shoulder},{elbow},{wrist},{gripper}\n'
        self.esp.write(command.encode())

        self.get_logger().info(
            f'Sent: {base},{shoulder},{elbow},{wrist},{gripper}'
        )

def main(args=None):
    rclpy.init(args=args)
    node = SerialBridge()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node.esp.is_open:
            node.esp.close()
                
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()