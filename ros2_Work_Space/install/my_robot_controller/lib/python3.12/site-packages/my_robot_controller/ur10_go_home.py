#!/usr/bin/env python3
import time

import rclpy
from rclpy.node import Node

from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint


class UR10GoHome(Node):
    def __init__(self):
        super().__init__("ur10_go_home")

        # ΠΡΟΣΟΧΗ: τα ονόματα joints *ίδια* με αυτά στο ur10_ros_control.yaml
        self.joint_names = [
            "shoulder_pan_joint",
            "shoulder_lift_joint",
            "elbow_joint",
            "wrist_1_joint",
            "wrist_2_joint",
            "wrist_3_joint",
        ]

        self.pub = self.create_publisher(
            JointTrajectory,
            "/joint_trajectory_controller/joint_trajectory",
            10,
        )

        # Μικρό delay να σηκωθεί ο controller
        self.timer = self.create_timer(1.0, self.send_trajectory)
        self.sent = False
        self.get_logger().info("UR10GoHome node started")

    def send_trajectory(self):
        if self.sent:
            return

        # Ένα "ωραίο" safe home pose (σε rad)
        home = [
            0.0,        # shoulder_pan
            -1.57,      # shoulder_lift
            1.57,       # elbow
            0.0,        # wrist_1
            1.57,       # wrist_2
            0.0,        # wrist_3
        ]

        traj = JointTrajectory()
        traj.joint_names = self.joint_names

        point = JointTrajectoryPoint()
        point.positions = home
        point.time_from_start.sec = 5   # να πάει εκεί σε ~5 δευτ.

        traj.points.append(point)

        self.pub.publish(traj)
        self.get_logger().info("Sent home trajectory to joint_trajectory_controller")
        self.sent = True


def main(args=None):
    rclpy.init(args=args)
    node = UR10GoHome()
    rclpy.spin_once(node, timeout_sec=6.0)  # αρκετός χρόνος να σταλεί το msg
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
