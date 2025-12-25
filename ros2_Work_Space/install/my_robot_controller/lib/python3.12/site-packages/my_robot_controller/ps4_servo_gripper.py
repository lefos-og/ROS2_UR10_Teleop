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

        # Publisher προς /joint_states (μόνο gripper joints)
        self.pub_js = self.create_publisher(JointState, "/joint_states", 10)

        # Pygame / gamepad
        pygame.init()
        pygame.joystick.init()

        self.joy = None
        self.joy_connected = False
        self._check_joystick(initial=True)

        self.BUTTON_SHARE   = 6
        self.BUTTON_OPTIONS = 7

        # Όρια άρθρωσης (ίδια με limit στο xacro)
        self.gripper_min = 0.0
        self.gripper_max = 0.02
        self.gripper_pos = 0.0   # ξεκινάει κλειστό

        # Ταχύτητα κίνησης: σε "μέτρα" ανά δευτερόλεπτο (εδώ: ανοίγει πλήρως σε ~1s)
        self.speed = 0.02

        self.dt = 1.0 / 30.0  # 30 Hz
        self.debug_counter = 0

        self.create_timer(self.dt, self.timer_cb)

        # self.get_logger().info(
        #     "PS4 Gripper teleop READY:\n"
        #     "  - Κράτα SHARE πατημένο: gripper OPEN (σταδιακά μέχρι max)\n"
        #     "  - Κράτα OPTIONS πατημένο: gripper CLOSE (σταδιακά μέχρι min)\n"
        #     "  - Αν πατήσεις και τα δύο μαζί, προτεραιότητα δεν-κίνηση."
        # )

    def _check_joystick(self, initial: bool = False):
        count = pygame.joystick.get_count()
        if count == 0:
            if initial and not self.joy_connected:
                self.get_logger().warn(
                    "ΔΕΝ βρέθηκε gamepad στην εκκίνηση (gripper). Περιμένω να συνδεθεί..."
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

        # Υπολογισμός "ταχύτητας" gripper
        vel = 0.0
        if btn_share and not btn_options:
            # ανοίγει
            vel = +self.speed
        elif btn_options and not btn_share:
            # κλείνει
            vel = -self.speed
        else:
            vel = 0.0  # και τα δύο ή κανένα -> σταθερό

        # Ενημέρωση θέσης με κορεσμό στα όρια
        self.gripper_pos += vel * self.dt
        if self.gripper_pos > self.gripper_max:
            self.gripper_pos = self.gripper_max
        if self.gripper_pos < self.gripper_min:
            self.gripper_pos = self.gripper_min

        # Δημοσίευση JointState μόνο για τα gripper joints
        js = JointState()
        js.header.stamp = self.get_clock().now().to_msg()
        js.name = [
            "gripper_left_finger_joint",
            "gripper_right_finger_joint",
        ]
        # Ίδια θέση, αλλά στο URDF ο ένας έχει axis +Y, ο άλλος -Y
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
