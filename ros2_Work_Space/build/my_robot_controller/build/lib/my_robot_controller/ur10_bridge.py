#!/usr/bin/env python3
import math

import rclpy
from rclpy.node import Node

from geometry_msgs.msg import Twist
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState


def dz(v: float, deadzone: float = 0.01) -> float:
    """Μικρή νεκρή ζώνη στο Twist για να μην τρεμοπαίζει."""
    return 0.0 if abs(v) < deadzone else v


class UR10Bridge(Node):
    """
    Bridge:
      /ur_speed_cmd (Twist: vx, vy, vz, rx, ry, rz)
        → joint velocities (jvel[0..5])
        → integration σε joint positions
        → JointTrajectory προς joint_trajectory_controller

    Δεν είναι πραγματικό IK, αλλά καλή βάση για teleop.
    """

    def __init__(self) -> None:
        super().__init__("ur10_bridge")

        # Ονόματα joints (πρέπει να ταιριάζουν με το URDF σου)
        self.joint_names = [
            "shoulder_pan_joint",   # base rotation
            "shoulder_lift_joint",
            "elbow_joint",
            "wrist_1_joint",
            "wrist_2_joint",
            "wrist_3_joint",
        ]
        self.name_to_idx = {n: i for i, n in enumerate(self.joint_names)}

        # Τρέχουσες θέσεις αρθρώσεων
        self.positions = [0.0] * 6

        # Απλά joint limits (±360°)
        self.lower_limits = [math.radians(-360.0)] * 6
        self.upper_limits = [math.radians(360.0)] * 6

        # Βήμα χρόνου integration
        self.dt = 0.02   # 50 Hz

        # Τελευταίο Twist από teleop
        self.last_twist = Twist()

        # Max joint velocity (ασφάλεια)
        self.max_joint_vel = math.radians(30.0)  # 30°/s

        # Παράμετρος για το topic του controller
        self.declare_parameter(
            "traj_topic",
            "/joint_trajectory_controller/joint_trajectory"
            # Αν στο UR driver σου είναι /scaled_joint_trajectory_controller/joint_trajectory
            # το αλλάζεις από το launch.
        )
        traj_topic = (
            self.get_parameter("traj_topic")
            .get_parameter_value()
            .string_value
        )

        # Subscribers
        self.sub_twist = self.create_subscription(
            Twist, "/ur_speed_cmd", self.twist_cb, 10
        )

        self.sub_js = self.create_subscription(
            JointState, "/joint_states", self.joint_state_cb, 10
        )

        # Publisher προς controller
        self.pub_traj = self.create_publisher(
            JointTrajectory,
            traj_topic,
            10,
        )

        # Timer
        self.timer = self.create_timer(self.dt, self.update)

        self.get_logger().info(
            f"UR10Bridge ONLINE (publishing to {traj_topic})"
        )

    # ---------------------- Callbacks ---------------------- #

    def twist_cb(self, msg: Twist) -> None:
        self.last_twist = msg

    def joint_state_cb(self, msg: JointState) -> None:
        """Συγχρονίζουμε τις θέσεις με το state του controller."""
        for name, pos in zip(msg.name, msg.position):
            idx = self.name_to_idx.get(name)
            if idx is not None:
                self.positions[idx] = pos

    # ---------------------- Main loop ---------------------- #

    def update(self) -> None:
        # Βγάζουμε deadzone
        vx = dz(self.last_twist.linear.x)
        vy = dz(self.last_twist.linear.y)
        vz = dz(self.last_twist.linear.z)
        rx = dz(self.last_twist.angular.x)
        ry = dz(self.last_twist.angular.y)
        rz = dz(self.last_twist.angular.z)

        # Αν δεν έχει ουσιαστική κίνηση, μην στέλνεις trajectory
        if (abs(vx) < 1e-4 and abs(vy) < 1e-4 and abs(vz) < 1e-4 and
                abs(rx) < 1e-4 and abs(ry) < 1e-4 and abs(rz) < 1e-4):
            return

        jvel = [0.0] * 6

        # --------------- MAPPING BLOCK ---------------
        # Εδώ ρυθμίζουμε το feeling:
        # vy → βάση (στροφή γύρω από z)
        jvel[0] = vy * 0.6           # αν γυρνάει πολύ, κατέβασε το 0.6

        # vz → κυρίως ώμος (πάνω/κάτω)
        jvel[1] = vz * 0.7

        # vx → συνδυασμός ώμου + αγκώνα για "μπρος-πίσω"
        jvel[1] += vx * 0.3
        jvel[2] =  vx * 0.5

        # Προς το παρόν κλειδώνουμε καρπούς
        jvel[3] = 0.0
        jvel[4] = 0.0
        jvel[5] = 0.0
        # --------------- END MAPPING BLOCK ---------------

        # Clamp joint velocities
        for i in range(6):
            if jvel[i] > self.max_joint_vel:
                jvel[i] = self.max_joint_vel
            elif jvel[i] < -self.max_joint_vel:
                jvel[i] = -self.max_joint_vel

        # Integrate: pos += vel * dt, με όρια
        for i in range(6):
            self.positions[i] += jvel[i] * self.dt
            if self.positions[i] < self.lower_limits[i]:
                self.positions[i] = self.lower_limits[i]
            elif self.positions[i] > self.upper_limits[i]:
                self.positions[i] = self.upper_limits[i]

        # Φτιάχνουμε JointTrajectory
        traj = JointTrajectory()
        traj.header.stamp = self.get_clock().now().to_msg()
        traj.joint_names = self.joint_names

        pt = JointTrajectoryPoint()
        pt.positions = list(self.positions)
        pt.time_from_start.sec = 0
        pt.time_from_start.nanosec = int(self.dt * 1e9)

        traj.points.append(pt)
        self.pub_traj.publish(traj)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = UR10Bridge()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
