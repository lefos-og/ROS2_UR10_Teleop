from setuptools import setup

package_name = 'ur10_sim_bringup'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/ur10_fake.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='lefos',
    maintainer_email='lefos@example.com',
    description='UR10 MoveIt fake hardware bringup for ROS2 Jazzy',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [],
    },
)
