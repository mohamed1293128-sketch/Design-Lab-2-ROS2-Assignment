#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

class TrajectoryPublisher(Node):
    def __init__(self):
        super().__init__('trajectory_publisher')

        self.publisher = self.create_publisher(
            JointTrajectory,
            '/arm_controller/joint_trajectory',
            10
        )

        self.timer = self.create_timer(2.0, self.publish_trajectory)
        self.sent = False

    def publish_trajectory(self):
        if self.sent:
            return

        msg = JointTrajectory()

        msg.joint_names = [
            'joint1',
            'joint2',
            'joint3',
            'joint4'
        ]

        point = JointTrajectoryPoint()

        # Test position in radians
        point.positions = [
            0.0,
            0.2,
            0.3,
            -0.1
        ]

        point.time_from_start.sec = 3

        msg.points.append(point)

        self.publisher.publish(msg)

        self.get_logger().info('Joint trajectory published!')

        self.sent = True
        self.timer.cancel()

def main(args=None):
    rclpy.init(args=args)
    node = TrajectoryPublisher()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()