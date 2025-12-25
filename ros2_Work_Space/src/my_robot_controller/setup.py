from setuptools import setup

package_name = 'my_robot_controller'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # ΕΔΩ δηλώνουμε ΜΟΝΟ τα launch files που υπάρχουν πραγματικά
        ('share/' + package_name + '/launch', [
            'launch/ur10_full_servo_teleop.launch.py',
            #'ur10_moveit_only.launch.py'
        ]),
        # ΕΔΩ τα config αρχεία
        ('share/' + package_name + '/config', [
            'config/ur10_servo.yaml',
        ]),
        ('share/' + package_name + '/scripts', [   # <--- ΠΡΟΣΘΗΚΗ
            'scripts/servo_sync.sh',
        ]),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='lefos',
    maintainer_email='',
    description='UR10 teleop with PS4 controller and MoveIt Servo',
    license='',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            # PS4 → Servo (TwistStamped)
            'ps4_servo_teleop = my_robot_controller.ps4_servo_teleop:main',
            'ps4_servo_rotations = my_robot_controller.ps4_servo_rotations:main',
            'ps4_servo_gripper = my_robot_controller.ps4_servo_gripper:main',
            # PS4 → Twist (παλιός κόμβος, αν τον θες ακόμη)
            #'ps4_teleop = my_robot_controller.ps4_teleop:main',
            # Twist → JointTrajectory bridge (αν θες joint-space teleop)
            'ur10_bridge = my_robot_controller.ur10_bridge:main',
            #'servo_param_loader = my_robot_controller.servo_param_loader:main'
            #'ps4_joint_teleop = my_robot_controller.ps4_joint_teleop:main',
            'ur10_go_home = my_robot_controller.ur10_go_home:main',
        ],
    },
)
