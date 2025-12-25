from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    ur10_fake_share = get_package_share_directory('ur10_control_fake')
    ur_moveit_share = get_package_share_directory('ur_moveit_config')
    my_share = get_package_share_directory('my_robot_controller')

    ur10_fake_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ur10_fake_share, 'launch', 'ur10_fake_control.launch.py')
        )
    )

    controllers_yaml = os.path.join(my_share, 'config', 'controllers.yaml')

    ur_moveit_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ur_moveit_share, 'launch', 'ur_moveit.launch.py')
        ),
        launch_arguments={
            'ur_type': 'ur10',
            'moveit_controller_parameters_file': controllers_yaml,
        }.items(),
    )

    return LaunchDescription([
        ur10_fake_launch,
        ur_moveit_launch,
    ])
