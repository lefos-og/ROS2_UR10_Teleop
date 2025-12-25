#!/usr/bin/env python3
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"

import io
import signal
import contextlib

import pygame
import rclpy
from rclpy.node import Node

from geometry_msgs.msg import TwistStamped
from moveit_msgs.srv import ServoCommandType


def dz(v: float, deadzone: float = 0.10) -> float:
    """Νεκρή ζώνη για sticks / άξονες."""
    return 0.0 if abs(v) < deadzone else v


class PS4ServoTeleop(Node):
    def __init__(self):
        super().__init__("ps4_servo_teleop")

        # -------------------------------------------------
        # Flags για logging / usage
        # -------------------------------------------------
        self.ready_to_print_usage = False    # θα γίνει True αφού μπει σε TWIST
        self.usage_printed = False           # να τυπωθεί ΜΙΑ φορά
        self.waiting_servo_logged = False    # dedup για το "περιμένω service"
        self.no_joy_logged = False           # dedup για "δεν βρέθηκε gamepad"

        # Timer που περιμένει λίγο και τυπώνει τις οδηγίες ΜΟΝΟ όταν όλα είναι έτοιμα
        self.usage_timer = self.create_timer(1.0, self.usage_timer_cb)

        # Publisher προς MoveIt Servo
        self.pub_twist = self.create_publisher(
            TwistStamped,
            "/delta_twist_cmds",
            10,
        )

        # Service client για να αλλάξουμε σε TWIST mode
        self.switch_cli = self.create_client(
            ServoCommandType,
            "/servo_node/switch_command_type",
        )

        # ---- Pygame / Gamepad init (χωρίς τα banners της pygame) ----
        pygame_out = io.StringIO()
        with contextlib.redirect_stdout(pygame_out):
            pygame.init()
            pygame.joystick.init()

        self.joy = None
        self.joy_connected = False
        self._check_joystick(initial=True)

        # ---- Ρυθμίσεις ρυθμού & scaling ----
        self.dt = 1.0 / 50.0          # 50 Hz
        self.lin_scale = 0.15         # m/s
        self.rot_scale = 0.5          # rad/s

        # Μπουτόν / άξονες (PS-style πάνω σε Generic X-Box pad mapping)
        self.BUTTON_L1 = 4       # πάνω σε Z (γραμμικό)
        self.AXIS_L2   = 2       # trigger L2 για κάτω σε Z (γραμμικό)

        self.BUTTON_R1 = 5       # +Z περιστροφή (yaw)
        self.AXIS_R2   = 5       # trigger R2 για -Z περιστροφή (yaw)

        # Face buttons με ονόματα PS:
        # Cross ≈ A (0), Circle ≈ B (1), Square ≈ X (2), Triangle ≈ Y (3)
        self.BUTTON_CROSS    = 0   # Χ
        self.BUTTON_CIRCLE   = 1   # Κύκλος
        self.BUTTON_SQUARE   = 2   # Τετράγωνο
        self.BUTTON_TRIANGLE = 3   # Τρίγωνο

        self.BUTTON_PS = 8  # PS/START για global shutdown

        # Κατάσταση
        self.switched = False

        # --- Long-press state για global shutdown ---
        self.start_hold_steps = 0
        self.start_hold_threshold = int(2.0 / self.dt)  # ~2 δευτ. σε 50Hz

        # Timer για switch σε TWIST
        self.create_timer(0.5, self.try_switch_mode)

        # Timer για αποστολή εντολών
        self.cmd_timer = self.create_timer(self.dt, self.timer_cb)

    # -------------------------------------------------
    #  Εκτύπωση οδηγιών με καθυστέρηση
    # -------------------------------------------------
    def usage_timer_cb(self):
        if not self.ready_to_print_usage or self.usage_printed:
            return

        self.usage_printed = True
        self.usage_timer.cancel()

        self.get_logger().info(
            "\n"
            "\n"
            "#----------------------------------------------------------------------------------------------\n"
            "\n"
            "PS4 Servo teleop READY (TWIST mode):\n"
            "   - Βελάκι πάνω : γραμμική κίνηση +X (μπροστά)\n"
            "   - Βελάκι κάτω : γραμμική κίνηση -X (πίσω)\n"
            "   - Βελάκι αριστερά : γραμμική κίνηση +Y (αριστερά)\n"
            "   - Βελάκι δεξιά : γραμμική κίνηση -Y (δεξιά)\n"
            "   - D-pad : γραμμική κίνηση στο X/Y άξονα\n"
            "   - L1 : +Z (πάνω)\n"
            "   - L2 : -Z (κάτω)\n"
            "   - Τετράγωνο : περιστροφή γύρω από -X \n"
            "   - Κύκλος : περιστροφή γύρω από +X \n"
            "   - Χ : περιστροφή γύρω από -Y \n"
            "   - Τρίγωνο : περιστροφή γύρω από +Y \n"
            "   - R1 (trigger): περιστροφή γύρω από +Z \n"
            "   - R2 (trigger): περιστροφή γύρω από -Z \n"
            "   - Left Stick (αριστερά / δεξιά) : περιστροφή βραχίονα (αριστερά / δεξιά) \n"
            "   - Left Stick (πάνω / κάτω) : περιστροφή άκρη βραχίονα (πάνω / κάτω) \n"
            "   - Κράτα πατημένο το PS button ~2s: τερματίζει το launch.\n"
            "   - SHARE : gripper OPEN (μέχρι max)\n"
            "   - OPTIONS : gripper CLOSE (μέχρι min)\n"
            "\n"
            "#----------------------------------------------------------------------------------------------\n"
            "\n"
        )

    # ------------------------------------------------------------------
    #  Global shutdown helper
    # ------------------------------------------------------------------
    def shutdown_system(self):
        """
        Στέλνει SIGINT στον parent process (ros2 launch),
        ώστε να τερματίσουν ΟΛΑ τα nodes του launch.
        """
        parent_pid = os.getppid()
        self.get_logger().warn(
            f"PS button held -> Sending SIGINT to parent PID {parent_pid} (ros2 launch)."
        )
        try:
            os.kill(parent_pid, signal.SIGINT)
        except Exception as e:
            self.get_logger().error(f"Failed to send SIGINT to parent: {e}")
        rclpy.shutdown()

    # ------------------------------------------------------------------
    #  Joystick helper
    # ------------------------------------------------------------------
    def _check_joystick(self, initial: bool = False):
        count = pygame.joystick.get_count()
        if count == 0:
            if not self.no_joy_logged:
                if initial:
                    self.get_logger().warn(
                        "ΔΕΝ βρέθηκε gamepad στην εκκίνηση. Περιμένω να συνδεθεί..."
                    )
                else:
                    self.get_logger().warn(
                        "Δεν υπάρχει gamepad. Συνδέστε το PS4 controller."
                    )
                self.no_joy_logged = True
            self.joy = None
            self.joy_connected = False
            return

        # Αν φτάσαμε εδώ, υπάρχει τουλάχιστον 1 joystick
        if not self.joy_connected:
            self.joy = pygame.joystick.Joystick(0)
            self.joy.init()
            self.joy_connected = True
            self.no_joy_logged = False
            self.get_logger().info(f"[OK] Controller: {self.joy.get_name()}")

    # ------------------------------------------------------------------
    #  TWIST mode setup
    # ------------------------------------------------------------------
    def try_switch_mode(self):
        if self.switched:
            return

        if not self.switch_cli.wait_for_service(timeout_sec=0.1):
            # Dedup warning: μία φορά μόνο
            if not self.waiting_servo_logged:
                self.get_logger().warn(
                    "Περιμένω /servo_node/switch_command_type service..."
                )
                self.waiting_servo_logged = True
            return

        req = ServoCommandType.Request()
        req.command_type = 1  # 1 = TWIST mode
        future = self.switch_cli.call_async(req)

        def done_cb(fut):
            try:
                resp = fut.result()
                if resp.success:
                    self.switched = True
                    self.get_logger().info("Servo mode set to TWIST.")
                    # Μόλις σιγουρευτούμε ότι Servo είναι ΟΚ, ενεργοποιούμε την εκτύπωση usage
                    self.ready_to_print_usage = True
                else:
                    self.get_logger().error(
                        "ServoCommandType returned success=False"
                    )
            except Exception as e:
                self.get_logger().error(f"ServoCommandType call failed: {e}")

        future.add_done_callback(done_cb)

    # ------------------------------------------------------------------
    #  ΕΙΣΟΔΟΙ χειριστηρίου
    # ------------------------------------------------------------------
    def read_dpad(self):
        """(hat_x, hat_y) από D-pad, αλλιώς (0,0)."""
        if self.joy is None:
            return 0.0, 0.0
        if self.joy.get_numhats() > 0:
            hat_x, hat_y = self.joy.get_hat(0)
            return float(hat_x), float(hat_y)
        return 0.0, 0.0

    def read_linear_xyz(self):
        if self.joy is None:
            return 0.0, 0.0, 0.0

        # D-pad για X/Y
        hat_x, hat_y = self.read_dpad()
        vx = self.lin_scale * hat_x        # δεξιά/αριστερά -> X
        vy = self.lin_scale * hat_y        # πάνω/κάτω -> Y

        # L1 / L2 για Z
        btn_l1 = float(self.joy.get_button(self.BUTTON_L1))

        try:
            l2_axis = self.joy.get_axis(self.AXIS_L2)
        except pygame.error:
            l2_axis = 0.0

        # -1.0 (released) -> 0.0, +1.0 (pressed) -> 1.0
        l2_val = max(0.0, (l2_axis + 1.0) / 2.0)

        vz = self.lin_scale * (btn_l1 - l2_val)

        return vx, vy, vz

    def read_angular_xyz(self):
        if self.joy is None:
            return 0.0, 0.0, 0.0

        # --- X rotation ---
        btn_square = float(self.joy.get_button(self.BUTTON_SQUARE))
        btn_circle = float(self.joy.get_button(self.BUTTON_CIRCLE))
        wx = self.rot_scale * (btn_circle - btn_square)

        # --- Y rotation ---
        btn_cross    = float(self.joy.get_button(self.BUTTON_CROSS))
        btn_triangle = float(self.joy.get_button(self.BUTTON_TRIANGLE))
        wy = self.rot_scale * (btn_triangle - btn_cross)

        # --- Z rotation (yaw) ---
        btn_r1 = float(self.joy.get_button(self.BUTTON_R1))

        try:
            r2_axis = self.joy.get_axis(self.AXIS_R2)
        except pygame.error:
            r2_axis = 0.0

        r2_val = max(0.0, (r2_axis + 1.0) / 2.0)

        wz = self.rot_scale * (btn_r1 - r2_val)

        return wx, wy, wz

    def build_twist(self, vx, vy, vz, wx, wy, wz) -> TwistStamped:
        twist = TwistStamped()
        twist.header.stamp = self.get_clock().now().to_msg()
        twist.header.frame_id = "base_link"

        twist.twist.linear.x = vx
        twist.twist.linear.y = vy
        twist.twist.linear.z = vz

        twist.twist.angular.x = wx
        twist.twist.angular.y = wy
        twist.twist.angular.z = wz

        return twist

    # ------------------------------------------------------------------
    #  Κύριο loop
    # ------------------------------------------------------------------
    def timer_cb(self):
        if not self.switched:
            # Δεν έχει γυρίσει ακόμη σε TWIST, μην στέλνεις τίποτα
            return

        pygame.event.pump()
        self._check_joystick()

        if self.joy is None:
            return

        # --------- PS long-press για global shutdown ----------
        start_pressed = bool(self.joy.get_button(self.BUTTON_PS))

        if start_pressed:
            self.start_hold_steps += 1
        else:
            self.start_hold_steps = 0

        if self.start_hold_steps >= self.start_hold_threshold:
            self.shutdown_system()
            return
        # -------------------------------------------------------------------

        # Γραμμικά
        vx, vy, vz = self.read_linear_xyz()
        # Γωνιακά
        wx, wy, wz = self.read_angular_xyz()

        # Αν όλα 0, μην στέλνεις
        if (
            abs(vx) < 1e-6 and abs(vy) < 1e-6 and abs(vz) < 1e-6 and
            abs(wx) < 1e-6 and abs(wy) < 1e-6 and abs(wz) < 1e-6
        ):
            return

        twist = self.build_twist(vx, vy, vz, wx, wy, wz)
        self.pub_twist.publish(twist)


def main(args=None):
    rclpy.init(args=args)
    node = PS4ServoTeleop()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
