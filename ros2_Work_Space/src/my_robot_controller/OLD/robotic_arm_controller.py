#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from moveit_commander.move_group import MoveGroupCommander

def main():
    # Αρχικοποίηση ROS 2
    rclpy.init()
    node = Node("ur10_move_test")

    # Δημιουργία MoveGroup για τον UR10
    group = MoveGroupCommander("manipulator")

    # Εκτύπωση τρέχουσας θέσης
    current_pose = group.get_current_pose().pose
    print("Current pose:", current_pose)

    # Ορισμός νέας joint configuration
    # [joint_1, joint_2, joint_3, joint_4, joint_5, joint_6] σε radians
    target_joint_positions = [0.0, -1.57, 1.57, 0.0, 1.57, 0.0]
    group.set_joint_value_target(target_joint_positions)

    # Εκτέλεση της κίνησης
    group.go(wait=True)
    print("Movement executed!")

    # Κλείσιμο ROS
    rclpy.shutdown()

if __name__ == "__main__":
    main()
