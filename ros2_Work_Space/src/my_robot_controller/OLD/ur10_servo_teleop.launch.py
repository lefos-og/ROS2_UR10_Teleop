from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from launch.substitutions import PathJoinSubstitution
import os


def generate_launch_description():
    # 1) UR10 fake bringup (το παλιό που ήδη παίζει)
    ur10_fake_share = get_package_share_directory('ur10_control_fake')

    ur10_fake_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                ur10_fake_share,
                'launch',
                'ur10_fake_control.launch.py'   # <-- αυτό ΞΕΡΟΥΜΕ ότι υπάρχει
            )
        )
    )

    # 2) MoveIt Servo node (TCP control)
    my_share = get_package_share_directory('my_robot_controller')

    servo_node = Node(
        package='moveit_servo',
        executable='servo_node',
        name='servo_node',
        output='screen',
        parameters=[
            PathJoinSubstitution([my_share, 'config', 'ur10_servo.yaml']),
        ],
    )

    # 3) RViz (αν δεν το ανοίγει ήδη άλλο launch)
    rviz_config = "/home/lefos/ros2_Work_Space/ur10.rviz"  # άλλαξέ το αν είναι αλλού
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config],
    )

    # 4) PS4 → Servo teleop node (vx, vy, vz στο TCP)
    ps4_node = Node(
        package='my_robot_controller',
        executable='ps4_servo_teleop',
        name='ps4_servo_teleop',
        output='screen',
    )

    return LaunchDescription([
        ur10_fake_launch,
        servo_node,
        rviz_node,
        ps4_node,
    ])
