#!/usr/bin/env python3
import math

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.duration import Duration

from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint

# Τα ονόματα των αρθρώσεων όπως στο URDF / YAML
JOINT_NAMES = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]


class UR10SimpleMotion(Node):
    def __init__(self):
        super().__init__("ur10_simple_motion")

        # Action client προς τον joint_trajectory_controller
        self._client = ActionClient(
            self,
            FollowJointTrajectory,
            "/joint_trajectory_controller/follow_joint_trajectory",
        )

        self.repeat = 10  # πόσες φορές θα κάνουμε τον κύκλο κίνησης

    def wait_for_server(self):
        self.get_logger().info("Περιμένω το action server...")
        self._client.wait_for_server()
        self.get_logger().info("Το action server είναι διαθέσιμο.")

    def send_one_cycle(self, idx: int):
        """Στέλνει μία τροχιά home -> pose1 -> home (αργά)."""
        goal_msg = FollowJointTrajectory.Goal()
        goal_msg.trajectory.joint_names = JOINT_NAMES

        # home στάση (σε radians)
        home = [0.0, -math.pi / 2, math.pi / 2, 0.0, 0.0, 0.0]

        # μία απλή στάση εργασίας
        pose1 = [0.5, -1.2, 1.2, 0.5, 0.0, 0.0]

        # Πρώτο σημείο: πάμε από home -> pose1 σε 5s
        p1 = JointTrajectoryPoint()
        p1.positions = pose1
        p1.time_from_start = Duration(seconds=5.0).to_msg()

        # Δεύτερο σημείο: επιστροφή σε home στα 10s
        p2 = JointTrajectoryPoint()
        p2.positions = home
        p2.time_from_start = Duration(seconds=10.0).to_msg()

        goal_msg.trajectory.points = [p1, p2]

        self.get_logger().info(f"Στέλνω κύκλο κίνησης {idx}/ {self.repeat}")

        # Στέλνουμε goal και περιμένουμε να ολοκληρωθεί
        send_future = self._client.send_goal_async(goal_msg)
        rclpy.spin_until_future_complete(self, send_future)
        goal_handle = send_future.result()

        if not goal_handle.accepted:
            self.get_logger().error("Το goal απορρίφθηκε από τον controller!")
            return False

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        result = result_future.result()

        self.get_logger().info(
            f"Τελείωσε ο κύκλος {idx}, error_code={result.result.error_code}"
        )
        return True

    def run_sequence(self):
        self.wait_for_server()

        for i in range(1, self.repeat + 1):
            ok = self.send_one_cycle(i)
            if not ok:
                break

        self.get_logger().info("Όλες οι κινήσεις ολοκληρώθηκαν. Τερματισμός node.")


def main(args=None):
    rclpy.init(args=args)
    node = UR10SimpleMotion()
    node.run_sequence()
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
