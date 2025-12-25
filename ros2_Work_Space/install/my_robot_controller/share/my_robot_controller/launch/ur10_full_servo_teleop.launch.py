from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch.substitutions import Command
from ament_index_python.packages import get_package_share_directory
import os

# Διάλεξε ποιο UR θες: 'ur3', 'ur5', 'ur10', 'ur16', κτλ.
ROBOTIC_ARM = 'ur10'


def generate_launch_description():
    #1) UR fake hardware + ros2_control (το δικό σου πακέτο)
    ur_fake_share = get_package_share_directory('ur10_control_fake')
    ur_fake_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                ur_fake_share,
                'launch',
                'ur10_fake_control.launch.py',
            )
        )
    )

    # 2) MoveIt config για UR (από ur_moveit_config)
    ur_moveit_share = get_package_share_directory('ur_moveit_config')
    ur_moveit_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                ur_moveit_share,
                'launch',
                'ur_moveit.launch.py',
            )
        ),
        launch_arguments={
            'ur_type': ROBOTIC_ARM,
        }.items(),
    )

    # 3) URDF για το robot_description του servo_node
    urdf_file = os.path.join(
        get_package_share_directory("ur_description"),
        "urdf",
        "ur_mocked.urdf.xacro",
    )

    robot_description = {
        "robot_description": Command([
            "xacro ",
            urdf_file,
            " ",
            f"name:={ROBOTIC_ARM} ",
            f"ur_type:={ROBOTIC_ARM} ",
            "safety_limits:=false ",
            "force_abs_paths:=true ",
        ])
    }

    srdf_file = os.path.join(
        get_package_share_directory("ur_moveit_config"),
        "srdf",
        "ur.srdf.xacro",
    )

    robot_description_semantic = {
        "robot_description_semantic": Command([
            "xacro ",
            srdf_file,
            " ",
            f"name:={ROBOTIC_ARM} ",
            f"ur_type:={ROBOTIC_ARM} ",
        ])
    }

    # 4) MoveIt Servo node
    my_share = get_package_share_directory('my_robot_controller')

    servo_node = Node(
        package="moveit_servo",
        executable="servo_node",
        name="servo_node",
        output="screen",
        parameters=[
            robot_description,
            robot_description_semantic,
            os.path.join(my_share, "config", "ur10_servo.yaml"),
        ],
    )

    # 5) PS4 → Servo teleop (γραμμικές + περιστροφές TCP)
    ps4_node = Node(
        package='my_robot_controller',
        executable='ps4_servo_teleop',
        name='ps4_servo_teleop',
        output='screen',
    )

    # 6) PS4 → Servo rotations (αν θες ξεχωριστό κόμβο)
    ps4_rot_node = Node(
        package='my_robot_controller',
        executable='ps4_servo_rotations',
        name='ps4_servo_rotations',
        output='screen',
    )

    # 6b) PS4 → Gripper open/close
    ps4_gripper_node = Node(
        package='my_robot_controller',
        executable='ps4_servo_gripper',
        name='ps4_servo_gripper',
        output='screen',
    )

    # 7) RViz (αν το θες ενεργό)
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', os.path.join(ur_moveit_share, 'config', 'moveit.rviz')],
        output='screen',
    )

    return LaunchDescription([
        ur_fake_launch,
        ur_moveit_launch,
        servo_node,
        ps4_node,
        ps4_rot_node,
        ps4_gripper_node,
        #rviz_node,   
    ])
