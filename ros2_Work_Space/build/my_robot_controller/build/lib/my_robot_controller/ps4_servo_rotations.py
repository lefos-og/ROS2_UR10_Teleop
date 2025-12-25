#!/usr/bin/env python3
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"  # να μην ανοίγει παράθυρο

import pygame
import rclpy
from rclpy.node import Node

from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from builtin_interfaces.msg import Duration


JOINT_NAMES = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",   # index 3 -> ΤΩΡΑ αυτό θα κουνάμε με τον Y
    "wrist_2_joint",
    "wrist_3_joint",
]


def dz(v: float, deadzone: float = 0.30) -> float:
    """Νεκρή ζώνη για τον μοχλό (π.χ. ±0.3)."""
    return 0.0 if abs(v) < deadzone else v


class PS4JointBaseRotate(Node):
    def __init__(self):
        super().__init__("ps4_joint_base_rotate")

        # --- Joint states ---
        self.current_pos = None
        self.create_subscription(
            JointState,
            "/joint_states",
            self.joint_cb,
            10,
        )

        # --- Trajectory publisher προς ros2_control ---
        self.pub_traj = self.create_publisher(
            JointTrajectory,
            "/joint_trajectory_controller/joint_trajectory",
            10,
        )

        # --- Pygame / gamepad ---
        pygame.init()
        pygame.joystick.init()

        self.joy = None
        self.joy_connected = False
        self._check_joystick(initial=True)

        # Ρυθμός & ταχύτητες
        self.dt = 1.0 / 30.0          # 30 Hz
        self.max_speed = 1         # rad/s για full μοχλό

        # Mapping PS4:
        # Left stick X -> βάση (joint 0)
        # Left stick Y -> wrist_1_joint (joint 3)
        self.AXIS_BASE = 0          # left stick X
        self.AXIS_WRIST_PITCH = 1   # left stick Y
        self.BUTTON_PS = 8          # PS button για έξοδο

        self.debug_counter = 0

        self.create_timer(self.dt, self.timer_cb)

    # ----------------- Joystick helper -----------------
    def _check_joystick(self, initial: bool = False):
        count = pygame.joystick.get_count()
        if count == 0:
            self.joy = None
            self.joy_connected = False
            return

        if not self.joy_connected:
            self.joy = pygame.joystick.Joystick(0)
            self.joy.init()
            self.joy_connected = True
            self.get_logger().info(f"[OK] Controller: {self.joy.get_name()}")

    # ----------------- Callbacks -----------------
    def joint_cb(self, msg: JointState):
        """Κρατάμε τις τελευταίες θέσεις των αρθρώσεων με σωστή σειρά."""
        name_to_pos = dict(zip(msg.name, msg.position))
        try:
            self.current_pos = [name_to_pos[n] for n in JOINT_NAMES]
        except KeyError:
            return

    def timer_cb(self):
        if self.current_pos is None:
            # περιμένουμε πρώτο valid joint_state
            return

        pygame.event.pump()
        self._check_joystick()

        if self.joy is None:
            # Δεν έχουμε controller, απλά περιμένουμε
            return

        # Άξονες αριστερού μοχλού με deadzone 0.3
        base_axis_raw = self.joy.get_axis(self.AXIS_BASE)
        wrist_axis_raw = self.joy.get_axis(self.AXIS_WRIST_PITCH)

        base_axis = dz(base_axis_raw, deadzone=0.45)
        # axis 1: πάνω = -1, κάτω = +1 → βάζουμε "-" για πιο φυσικό control
        wrist_axis = dz(-wrist_axis_raw, deadzone=0.45)

        # Debug κάθε ~0.5s
        # self.debug_counter += 1
        # if self.debug_counter % 25 == 0:
        #     self.get_logger().info(
        #         f"[AXES] base={base_axis:.2f}, wrist_pitch={wrist_axis:.2f} | "
        #         f"q0={self.current_pos[0]:.3f}, q3={self.current_pos[3]:.3f}"
        #     )

        # Αν δεν κουνιέται ΚΑΘΟΛΟΥ ο μοχλός, απλά έλεγξε PS και βγες
        if abs(base_axis) < 1e-3 and abs(wrist_axis) < 1e-3:
            if self.joy.get_button(self.BUTTON_PS):
                self.get_logger().warn("PS pressed -> shutting down teleop")
                rclpy.shutdown()
            return

        # q_new = q_old + v * dt
        dq_base = self.max_speed * self.dt * base_axis
        dq_wrist = self.max_speed * self.dt * wrist_axis

        q = self.current_pos[:]   # αντιγραφή λίστας
        q[0] += dq_base           # βάση
        q[3] += dq_wrist          # ΤΩΡΑ κουνάμε το joint 3 (wrist_1_joint)

        traj = JointTrajectory()
        traj.joint_names = JOINT_NAMES

        point = JointTrajectoryPoint()
        point.positions = q
        point.time_from_start = Duration(
            sec=0,
            nanosec=int(self.dt * 1e9),
        )

        traj.points.append(point)
        self.pub_traj.publish(traj)

        # PS -> shutdown
        if self.joy.get_button(self.BUTTON_PS):
            self.get_logger().warn("PS pressed -> shutting down teleop")
            rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = PS4JointBaseRotate()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
