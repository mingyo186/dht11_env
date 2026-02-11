# Copyright 2025 The dht11_env Authors
#
# Use of this source code is governed by an MIT-style
# license that can be found in the LICENSE file or at
# https://opensource.org/licenses/MIT.
"""Launch file for dht11_env package."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """Generate a launch description for the DHT11 environmental sensor node."""
    pkg_dir = get_package_share_directory('dht11_env')
    default_params = os.path.join(pkg_dir, 'config', 'dht11_params.yaml')

    return LaunchDescription([
        DeclareLaunchArgument(
            'params_file',
            default_value=default_params,
            description='Full path to the parameter YAML file',
        ),

        Node(
            package='dht11_env',
            executable='dht11_node.py',
            name='dht11_env_node',
            output='screen',
            parameters=[LaunchConfiguration('params_file')],
        ),
    ])
