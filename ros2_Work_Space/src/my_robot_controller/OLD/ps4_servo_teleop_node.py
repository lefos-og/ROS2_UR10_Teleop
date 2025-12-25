#!/usr/bin/env python3
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"  # για pygame χωρίς παράθυρο

import time
import pygame

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TwistStamped


def dz(v: float, d: float = 0.15) -> float:
    return 0.0 if abs(v) < d else v


class PS4ServoTeleop(Node):
    def __init__(self):
        super().__init__("ps4_servo_teleop")

        # Publisher προς MoveIt Servo (servo_node~/delta_twist_cmds)
        self.pub = self.create_publisher(
            TwistStamped,
            "/servo_node/delta_twist_cmds",
            10
        )

        pygame.init()
        pygame.joystick.init()

        # Wait για controller
        while pygame.joystick.get_count() == 0:
            self.get_logger().warn("No controller detected, retrying...")
            time.sleep(1.0)
            pygame.joystick.quit()
            pygame.joystick.init()

        self.j = pygame.joystick.Joystick(0)
        self.j.init()
        self.get_logger().info(f"[OK] Controller: {self.j.get_name()}")
        self.get_logger().info("PS4 → MoveIt Servo teleop READY")

        # Κλίμακες (πρέπει να ταιριάζουν με το servo yaml)
        self.lin_speed = 0.3   # m/s
        self.ang_speed = 0.8   # rad/s

        self.timer = self.create_timer(0.01, self.update)  # 100 Hz

    def update(self):
        pygame.event.pump()

        # Axes (όπως πριν)
        ax0 = dz(self.j.get_axis(0))   # LS X
        ax1 = dz(self.j.get_axis(1))   # LS Y
        ax3 = dz(self.j.get_axis(3))   # RS X
        ax4 = dz(self.j.get_axis(4))   # RS Y
        ax2 = self.j.get_axis(2)       # LT
        ax5 = self.j.get_axis(5)       # RT
        hat_x, hat_y = self.j.get_hat(0)  # D-pad

        # Build TwistStamped
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "tool0"   # πρέπει να ταιριάζει με robot_link_command_frame

        # --- Μεταφορές TCP ---
        # LS: X/Y στο workspace
        msg.twist.linear.x = -ax1 * self.lin_speed   # εμπρός/πίσω
        msg.twist.linear.y =  ax0 * self.lin_speed   # αριστερά/δεξιά

        # Z: D-pad + triggers
        z_hat = hat_y * self.lin_speed
        z_trig = ((ax5 - ax2) / 2.0) * self.lin_speed
        msg.twist.linear.z = z_hat + z_trig

        # --- Περιστροφές TCP ---
        # RS: yaw / pitch
        msg.twist.angular.z = ax3 * self.ang_speed   # yaw γύρω από Z εργαλείου
        msg.twist.angular.y = -ax4 * self.ang_speed  # pitch

        # roll με LB/RB
        roll = 0.0
        if self.j.get_button(4):  # LB
            roll += 1.0
        if self.j.get_button(5):  # RB
            roll -= 1.0
        msg.twist.angular.x = roll * self.ang_speed

        self.pub.publish(msg)

        # START → έξοδος
        if self.j.get_button(7):
            self.get_logger().warn("START pressed → shutting down teleop")
            rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = PS4ServoTeleop()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
