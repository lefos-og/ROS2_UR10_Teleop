#!/usr/bin/env python3
import rclpy
from rclpy.node import Node

from rcl_interfaces.srv import GetParameters, SetParameters
from rcl_interfaces.msg import Parameter


class ServoParamLoader(Node):
    """Αντιγράφει ΜΟΝΟ το SRDF (robot_description_semantic) από /move_group στο /servo_node."""

    def __init__(self):
        super().__init__("servo_param_loader")

        # Από εδώ διαβάζουμε το semantic
        self.get_client = self.create_client(
            GetParameters, "/move_group/get_parameters"
        )
        # Εδώ το γράφουμε στο servo_node
        self.set_client = self.create_client(
            SetParameters, "/servo_node/set_parameters"
        )

    def run(self):
        self.get_logger().info("Waiting for /move_group/get_parameters ...")
        while not self.get_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().warn("Still waiting for /move_group/get_parameters ...")

        self.get_logger().info("Waiting for /servo_node/set_parameters ...")
        while not self.set_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().warn("Still waiting for /servo_node/set_parameters ...")

        # --- SRDF από move_group ---
        req = GetParameters.Request()
        req.names = ["robot_description_semantic"]

        self.get_logger().info("Requesting SRDF from /move_group ...")
        future_get = self.get_client.call_async(req)
        rclpy.spin_until_future_complete(self, future_get)

        if not future_get.result() or not future_get.result().values:
            self.get_logger().error("Failed to get SRDF from /move_group")
            return

        srdf_value = future_get.result().values[0]

        # --- Set το SRDF στο servo_node ---
        set_req = SetParameters.Request()
        p = Parameter()
        p.name = "robot_description_semantic"
        p.value = srdf_value
        set_req.parameters = [p]

        self.get_logger().info("Setting SRDF on /servo_node ...")
        future_set = self.set_client.call_async(set_req)
        rclpy.spin_until_future_complete(self, future_set)

        if not future_set.result():
            self.get_logger().error("Failed to set SRDF on /servo_node")
            return

        ok = all(r.successful for r in future_set.result().results)
        if ok:
            self.get_logger().info(
                "Successfully synced robot_description_semantic to /servo_node ✅"
            )
        else:
            self.get_logger().warn(
                f"SetParameters results: {future_set.result().results}"
            )


def main(args=None):
    rclpy.init(args=args)
    node = ServoParamLoader()
    node.run()
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
