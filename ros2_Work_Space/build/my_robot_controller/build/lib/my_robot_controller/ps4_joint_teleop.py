#!/usr/bin/env python3
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"  # να μη ανοίγει παράθυρο pygame

import pygame
import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState
from builtin_interfaces.msg import Duration

JOINT_NAMES = [
    "shoulder_pan_joint",
    "shoulder_lift_joint",
    "elbow_joint",
    "wrist_1_joint",
    "wrist_2_joint",
    "wrist_3_joint",
]


def dz(v: float, deadzone: float = 0.10) -> float:
    """Νεκρή ζώνη για sticks."""
    return 0.0 if abs(v) < deadzone else v


class PS4JointTeleop(Node):
    def __init__(self):
        super().__init__("ps4_joint_teleop")

        # Κρατάμε το τελευταίο JointState
        self.current_pos = None
        self.create_subscription(
            JointState,
            "/joint_states",
            self.joint_cb,
            10,
        )

        # Publisher προς τον joint_trajectory_controller
        self.pub_traj = self.create_publisher(
            JointTrajectory,
            "/joint_trajectory_controller/joint_trajectory",
            10,
        )

        pygame.init()
        pygame.joystick.init()
        if pygame.joystick.get_count() == 0:
            self.get_logger().error("ΔΕΝ βρέθηκε gamepad!")
            raise SystemExit(1)

        self.joy = pygame.joystick.Joystick(0)
        self.joy.init()
        self.get_logger().info(f"[OK] Controller: {self.joy.get_name()}")

        self.dt = 0.02          # 50 Hz
        self.max_speed = 0.8    # rad/s
        self.timer = self.create_timer(self.dt, self.timer_cb)
        self.get_logger().info("PS4 Joint teleop READY")

    def joint_cb(self, msg: JointState):
        # αντιστοίχιση joint_names -> position
        name_to_pos = dict(zip(msg.name, msg.position))
        try:
            self.current_pos = [name_to_pos[n] for n in JOINT_NAMES]
        except KeyError:
            # αν λείπει κάποιο joint, αγνόησε αυτό το μήνυμα
            return

    def timer_cb(self):
        if self.current_pos is None:
            # περιμένουμε πρώτο valid joint_state
            return

        pygame.event.pump()

        # Αξονες PS4
        lx = dz(self.joy.get_axis(0))  # left stick X
        ly = dz(self.joy.get_axis(1))  # left stick Y
        rx = dz(self.joy.get_axis(3))  # right stick X
        ry = dz(self.joy.get_axis(4))  # right stick Y

        if all(abs(v) < 1e-3 for v in (lx, ly, rx, ry)):
            return

        # q(t+dt) = q(t) + v * dt
        dq = self.max_speed * self.dt
        q = self.current_pos[:]  # copy

        q[0] += lx * dq           # shoulder_pan_joint
        q[1] += -ly * dq          # shoulder_lift_joint
        q[2] += rx * dq           # elbow_joint
        q[3] += -ry * dq          # wrist_1_joint

        traj = JointTrajectory()
        traj.joint_names = JOINT_NAMES

        point = JointTrajectoryPoint()
        point.positions = q
        point.time_from_start = Duration(
            sec=0,
            nanosec=int(self.dt * 1e9 * 2),
        )

        traj.points.append(point)
        self.pub_traj.publish(traj)

        # START/OPTIONS -> shutdown
        if self.joy.get_button(7):
            self.get_logger().warn("START pressed -> shutting down teleop")
            rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = PS4JointTeleop()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
