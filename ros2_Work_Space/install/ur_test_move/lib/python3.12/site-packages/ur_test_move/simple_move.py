
import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from rclpy.action import ActionClient
from control_msgs.action import FollowJointTrajectory

class SimpleURMove(Node):
    def __init__(self):
        super().__init__('simple_ur_move')

        # Create Action Client for MoveIt execution controller
        self._client = ActionClient(
            self,
            FollowJointTrajectory,
            '/scaled_joint_trajectory_controller/follow_joint_trajectory'
        )

        self.joint_names = [
            'shoulder_pan_joint',
            'shoulder_lift_joint',
            'elbow_joint',
            'wrist_1_joint',
            'wrist_2_joint',
            'wrist_3_joint'
        ]

        self.timer = self.create_timer(2.0, self.send_goal)

    def send_goal(self):
        self.get_logger().info("Sending joint move goal...")

        trajectory = JointTrajectory()
        trajectory.joint_names = self.joint_names

        point = JointTrajectoryPoint()
        point.positions = [0.0, -1.0, 1.0, -1.0, 1.2, 0.0]
        point.time_from_start.sec = 3

        trajectory.points.append(point)

        goal_msg = FollowJointTrajectory.Goal()
        goal_msg.trajectory = trajectory

        self._client.wait_for_server()
        self._client.send_goal_async(goal_msg)

        self.get_logger().info("Goal sent!")
        self.destroy_timer(self.timer)

def main(args=None):
    rclpy.init(args=args)
    node = SimpleURMove()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
