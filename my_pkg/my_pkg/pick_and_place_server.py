#!/usr/bin/env python3
import math
import time
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from interfaces.action import PickAndPlace
from my_pkg.fk import forward_kinematics
from my_pkg.ik import pick_solution

TOLERANCE = 0.015   # 15 mm tolerance for smooth Gazebo arrival
TIMEOUT = 15.0

NAMES = ['joint1', 'joint2', 'joint3', 'joint4']
GRIPPER_OPEN = math.pi / 2
GRIPPER_CLOSED = 0.0

class PickAndPlaceServer(Node):
    def __init__(self):
        super().__init__('pick_and_place_server')
        group = ReentrantCallbackGroup()
        self.joints = {}

        self.traj_pub = self.create_publisher(
            JointTrajectory,
            '/arm_controller/joint_trajectory',
            10)

        self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_cb,
            10,
            callback_group=group)

        self.server = ActionServer(
            self,
            PickAndPlace,
            'pick_and_place',
            self.execute_cb,
            callback_group=group)

        self.get_logger().info('Pick and place server ready')

    def joint_cb(self, msg):
        self.joints = dict(zip(msg.name, msg.position))

    def current_xyz(self):
        if not all(n in self.joints for n in NAMES):
            return None
        return forward_kinematics(*[self.joints[n] for n in NAMES])

    def send(self, arm=None):
        if arm is None:
            arm = [self.joints[n] for n in NAMES]

        msg = JointTrajectory()
        msg.joint_names = NAMES

        point = JointTrajectoryPoint()
        point.positions = list(arm)
        point.time_from_start.sec = 2

        msg.points.append(point)
        self.traj_pub.publish(msg)

    def move_to(self, goal_handle, pose, status):
        p = pose.position
        sol = pick_solution(p.x, p.y, p.z)

        if sol is None:
            self.get_logger().error('Pose unreachable')
            return False

        self.send(arm=sol)
        start = time.time()

        while time.time() - start < TIMEOUT:
            xyz = self.current_xyz()
            if xyz is None:
                time.sleep(0.1)
                continue
            x, y, z = xyz
            dist = math.dist((x, y, z), (p.x, p.y, p.z))
            goal_handle.publish_feedback(PickAndPlace.Feedback(
                distance=int(dist * 1000), status=status))

            if dist < TOLERANCE:
                return True

            time.sleep(0.1)

        return False

    def move_gripper(self, goal_handle, status, target):
        # Simulated gripper phase (no physical joint5 in URDF)
        for _ in range(10):
            goal_handle.publish_feedback(
                PickAndPlace.Feedback(distance=0, status=status))
            time.sleep(0.1)
        return True

    def execute_cb(self, goal_handle):
        goal = goal_handle.request

        if self.current_xyz() is None:
            self.get_logger().error('No /joint_states received yet!')
            goal_handle.abort()
            return PickAndPlace.Result(success=False)

        ok = (
            self.move_to(goal_handle, goal.pick_pose, 0)
            and self.move_gripper(goal_handle, 1, GRIPPER_CLOSED)
            and self.move_to(goal_handle, goal.drop_pose, 2)
            and self.move_gripper(goal_handle, 3, GRIPPER_OPEN)
        )

        if ok:
            goal_handle.succeed()
        else:
            goal_handle.abort()

        return PickAndPlace.Result(success=ok)

def main(args=None):
    rclpy.init(args=args)
    node = PickAndPlaceServer()
    executor = MultiThreadedExecutor()
    executor.add_node(node)

    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
