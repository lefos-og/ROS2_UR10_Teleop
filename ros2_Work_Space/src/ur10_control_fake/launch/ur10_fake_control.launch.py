import os
import pathlib
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.substitutions import Command
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    urdf_file = os.path.join(
        get_package_share_directory("ur_description"),
        "urdf",
        "ur_mocked.urdf.xacro",
    )

    robot_description = {
        "robot_description": Command([
            "xacro ", urdf_file,
            " ",
            "name:=ur10",
            " ",
            "ur_type:=ur10",
            " ",
            "safety_limits:=false",
            " ",
            "force_abs_paths:=true",
        ])
    }

    # Φάκελος που βρίσκεται το .launch.py
    launch_dir = pathlib.Path(__file__).resolve().parent

    # ur10_control_fake/config/ur10_ros_control.yaml
    controllers_yaml = str((launch_dir.parent / "config" / "ur10_ros_control.yaml").resolve())



    return LaunchDescription([
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            parameters=[robot_description],
        ),
        Node(
            package="controller_manager",
            executable="ros2_control_node",
            parameters=[robot_description, controllers_yaml],
            output="screen",
        ),
        Node(
            package="controller_manager",
            executable="spawner",
            arguments=["joint_state_broadcaster"],
            output="screen",
        ),
        Node(
            package="controller_manager",
            executable="spawner",
            arguments=["joint_trajectory_controller"],
            output="screen",
        ),
    ])
