#!/usr/bin/env python3
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import rclpy
from rclpy.node import Node

from sensor_msgs.msg import JointState


class PS4GripperTeleop(Node):
    def __init__(self):
        super().__init__("ps4_gripper_teleop")

        # Publisher προς /joint_states (only gripper joints)
        self.pub_js = self.create_publisher(JointState, "/joint_states", 10)

        # Pygame / gamepad
        pygame.init()
        pygame.joystick.init()

        self.joy = None
        self.joy_connected = False
        self._check_joystick(initial=True)

        self.BUTTON_SHARE   = 6
        self.BUTTON_OPTIONS = 7

        # Joint Limits (same limits as stated in xacro)
        self.gripper_min = 0.0
        self.gripper_max = 0.02
        self.gripper_pos = 0.0   # Closed

        # Movement speed: meters per sec 
        self.speed = 0.02

        self.dt = 1.0 / 30.0  # 30 Hz
        self.debug_counter = 0

        self.create_timer(self.dt, self.timer_cb)


    def _check_joystick(self, initial: bool = False):
        count = pygame.joystick.get_count()
        if count == 0:
            if initial and not self.joy_connected:
                self.get_logger().warn(
                    "Controler not found on boot (gripper). Waiting to connect..."
                )
            self.joy = None
            self.joy_connected = False
            return

        if not self.joy_connected:
            self.joy = pygame.joystick.Joystick(0)
            self.joy.init()
            self.joy_connected = True
            self.get_logger().info(f"[OK] (gripper) Controller: {self.joy.get_name()}")

    def timer_cb(self):
        pygame.event.pump()
        self._check_joystick()

        if self.joy is None:
            return

        btn_share   = bool(self.joy.get_button(self.BUTTON_SHARE))
        btn_options = bool(self.joy.get_button(self.BUTTON_OPTIONS))

        # Calculating gripper's speed
        vel = 0.0
        if btn_share and not btn_options:
            # Open
            vel = +self.speed
        elif btn_options and not btn_share:
            # Close
            vel = -self.speed
        else:
            vel = 0.0  

        # Position update with limit checks
        self.gripper_pos += vel * self.dt
        if self.gripper_pos > self.gripper_max:
            self.gripper_pos = self.gripper_max
        if self.gripper_pos < self.gripper_min:
            self.gripper_pos = self.gripper_min

        # Publish JointState only for gripper joints
        js = JointState()
        js.header.stamp = self.get_clock().now().to_msg()
        js.name = [
            "gripper_left_finger_joint",
            "gripper_right_finger_joint",
        ]
        
        js.position = [self.gripper_pos, self.gripper_pos]

        self.pub_js.publish(js)

        self.debug_counter += 1
        if self.debug_counter % 50 == 0:
            self.get_logger().debug(f"[GRIPPER] pos={self.gripper_pos:.4f}")


def main(args=None):
    rclpy.init(args=args)
    node = PS4GripperTeleop()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
