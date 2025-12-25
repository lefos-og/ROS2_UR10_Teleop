from launch import LaunchDescription
from launch_ros.actions import Node
from launch.substitutions import Command, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():

    # UR10 Xacro path
    urdf_xacro = PathJoinSubstitution([
        FindPackageShare("ur_description"),
        "urdf",
        "ur10.urdf.xacro"
    ])

    # Robot Description (URDF parsed from xacro)
    robot_description = {
        "robot_description": Command(["xacro ", urdf_xacro]),
        "use_sim_time": False
    }

    # Controllers config (MoveIt fake controllers)
    controllers_yaml = PathJoinSubstitution([
        FindPackageShare("ur_moveit_config"),
        "config",
        "controllers.yaml"
    ])

    return LaunchDescription([

        # ros2_control node with fake hardware (MoveIt uses this)
        Node(
            package="controller_manager",
            executable="ros2_control_node",
            parameters=[robot_description, controllers_yaml],
            output="screen"
        ),

        # Fake Joint State Broadcaster
        Node(
            package="controller_manager",
            executable="spawner",
            arguments=["joint_state_broadcaster"],
            output="screen"
        ),

        # Fake Joint Trajectory Controller
        Node(
            package="controller_manager",
            executable="spawner",
            arguments=["joint_trajectory_controller"],
            output="screen"
        ),

        # MoveGroup node (MoveIt planner)
        Node(
            package="moveit_ros_move_group",
            executable="move_group",
            output="screen"
        ),

        # RViz2 with MoveIt configuration
        Node(
            package="rviz2",
            executable="rviz2",
            arguments=["-d",
                       PathJoinSubstitution([
                           FindPackageShare("ur_moveit_config"),
                           "config",
                           "moveit.rviz"
                       ])
            ],
            output="screen"
        )
    ])

