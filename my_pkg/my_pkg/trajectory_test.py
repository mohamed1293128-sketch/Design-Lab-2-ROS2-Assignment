#!/usr/bin/env python3
import math
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory

NAMES = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5']
SPEED = 0.8      # max rad/s per joint
DT = 0.02        # 50 Hz

class JointStates(Node):
    def __init__(self):
        super().__init__('joint_states')
        # joint5 = gripper, starts open (90 deg)
        self.pos = [0.0, 0.0, 0.0, 0.0, math.pi / 2]
        self.target = list(self.pos)

        self.pub = self.create_publisher(
            JointState, 
            '/joint_states', 
            10)
        
        self.create_subscription(
            JointTrajectory, 
            '/arm_controller/joint_trajectory',
            self.on_trajectory, 
            10)
        
        self.create_timer(DT, self.step)

        self.get_logger().info('JointStates node started.')

    def on_trajectory(self, msg):
        if not msg.points:
            return
        for name, p in zip(msg.joint_names, msg.points[-1].positions):
            if name in NAMES:
                self.target[NAMES.index(name)] = p

    def step(self):
        max_step = SPEED * DT
        for i in range(5):
            err = self.target[i] - self.pos[i]
            self.pos[i] += max(-max_step, min(max_step, err))

        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = NAMES
        msg.position = list(self.pos)
        self.pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = JointStates()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()

    if rclpy.ok():
        rclpy.shutdown()

if __name__ == '__main__':
    main()