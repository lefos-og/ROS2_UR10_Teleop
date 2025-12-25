from setuptools import setup
import os
from glob import glob

package_name = 'ur10_control_fake'

setup(
    name=package_name,
    version='0.0.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),

        # install launch files
        (os.path.join('share', package_name, 'launch'),
            glob('launch/*.launch.py')),

        # install config files
        (os.path.join('share', package_name, 'config'),
            glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='lefos',
    maintainer_email='lefos@todo.todo',
    description='Fake ros2_control system for UR10',
    license='MIT',
    tests_require=['pytest'],
    entry_points={},
)
