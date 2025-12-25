#!/usr/bin/env python3
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"  # για pygame χωρίς παράθυρο/παράθυρο X

import time
import pygame

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


def deadzone(v: float, dz: float = 0.12) -> float:
    """Μικρή νεκρή ζώνη για τα sticks."""
    return 0.0 if abs(v) < dz else v


class PS4Teleop(Node):
    """
    PS4 controller -> /ur_speed_cmd (Twist):

    - Left stick: κίνηση στο επίπεδο X/Y
    - Triggers: λεπτός έλεγχος στον άξονα Z
    - START/OPTIONS (button 7): τερματισμός node
    """

    def __init__(self) -> None:
        super().__init__("ps4_teleop")

        # Publisher προς UR10 bridge
        self.pub = self.create_publisher(Twist, "/ur_speed_cmd", 10)

        pygame.init()
        pygame.joystick.init()

        # Περιμένουμε μέχρι να βρούμε controller
        while True:
            pygame.joystick.quit()
            pygame.joystick.init()

            if pygame.joystick.get_count() > 0:
                self.j = pygame.joystick.Joystick(0)
                self.j.init()
                self.get_logger().info(f"[OK] Controller: {self.j.get_name()}")
                break
            else:
                self.get_logger().warn("⚠ Δεν βρέθηκε controller... retry σε 1s")
                time.sleep(1.0)

        # Ταχύτητες (παίξε με αυτά)
        self.lin_speed = 0.15   # για vx, vy, vz

        # Loop στα 50 Hz
        self.timer = self.create_timer(0.02, self.update)

        self.get_logger().info("ps4_teleop READY")

    def update(self) -> None:
        pygame.event.pump()

        msg = Twist()

        # ----- Διαβάζουμε άξονες -----
        ls_x = deadzone(self.j.get_axis(0))   # left stick X
        ls_y = deadzone(self.j.get_axis(1))   # left stick Y

        lt = self.j.get_axis(2)               # LT
        rt = self.j.get_axis(5)               # RT

        # ----- ΓΡΑΜΜΙΚΕΣ ΤΑΧΥΤΗΤΕΣ (vx, vy, vz) -----
        # Left stick: X/Y στο workspace
        # ls_y: πάνω ~ -1, κάτω ~ +1 → αντιστρέφουμε για πιο intuitive
        vx = -ls_y * self.lin_speed           # μπροστά/πίσω
        vy =  ls_x * self.lin_speed           # αριστερά/δεξιά

        # Triggers: Z
        vz_triggers = ((rt - lt) / 2.0) * self.lin_speed

        msg.linear.x = vx
        msg.linear.y = vy
        msg.linear.z = vz_triggers

        # Προς το παρόν ΔΕΝ κάνουμε περιστροφές
        msg.angular.x = 0.0
        msg.angular.y = 0.0
        msg.angular.z = 0.0

        # Publish
        self.pub.publish(msg)

        # START / OPTIONS (button 7) → shutdown
        if self.j.get_button(7):
            self.get_logger().warn("START/OPTIONS πατήθηκε → shutdown ps4_teleop")
            self.destroy_node()
            rclpy.shutdown()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = PS4Teleop()
    rclpy.spin(node)
    # destroy_node() καλείται ήδη στο shutdown, αλλά για σιγουριά:
    if rclpy.ok():
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
