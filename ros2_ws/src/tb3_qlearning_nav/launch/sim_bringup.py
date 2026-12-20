"""Shared Gazebo/TurtleBot3 bring-up reused from the A* project setup."""

from __future__ import annotations

import os

from ament_index_python.packages import get_package_share_directory
from launch.actions import (AppendEnvironmentVariable, IncludeLaunchDescription,
                            SetEnvironmentVariable, TimerAction)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def simulation_actions(sim, gui, model, spawn_x, spawn_y, use_sim_time):
    tb3_gazebo = get_package_share_directory('turtlebot3_gazebo')
    ros_gz_sim = get_package_share_directory('ros_gz_sim')

    world = os.path.join(tb3_gazebo, 'worlds', 'turtlebot3_world.world')
    model_sdf = PathJoinSubstitution(
        [tb3_gazebo, 'models', ['turtlebot3_', model], 'model.sdf'])
    bridge_config = PathJoinSubstitution(
        [tb3_gazebo, 'params', ['turtlebot3_', model, '_bridge.yaml']])

    gz_server = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim, 'launch', 'gz_sim.launch.py')),
        condition=IfCondition(sim),
        launch_arguments={
            'gz_args': ['-r -s -v2 ', world],
            'on_exit_shutdown': 'true',
        }.items(),
    )
    gz_client = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim, 'launch', 'gz_sim.launch.py')),
        condition=IfCondition(gui),
        launch_arguments={
            'gz_args': '-g -v2 ',
            'on_exit_shutdown': 'false',
        }.items(),
    )
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        name='spawn_turtlebot3',
        output='screen',
        arguments=[
            '-name', model,
            '-file', model_sdf,
            '-x', spawn_x, '-y', spawn_y, '-z', '0.01',
        ],
        condition=IfCondition(sim),
    )
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='gz_bridge',
        output='log',
        arguments=['--ros-args', '-p', ['config_file:=', bridge_config]],
        condition=IfCondition(sim),
    )
    # TurtleBot3's stock robot_state_publisher.launch.py sets
    # ``frame_prefix='/'`` when its argument is empty, producing TF frames
    # like ``/base_link`` and ``/base_scan`` with a leading slash.  LaserScan
    # publishes ``base_scan`` without the slash, so RViz cannot align the scan
    # with the map.  Launch robot_state_publisher directly without frame_prefix.
    urdf_path = PathJoinSubstitution(
        [tb3_gazebo, 'urdf', ['turtlebot3_', model, '.urdf']])
    robot_description = ParameterValue(
        Command(['cat ', urdf_path]), value_type=str)
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'robot_description': robot_description,
        }],
        condition=IfCondition(sim),
    )

    return [
        SetEnvironmentVariable('TURTLEBOT3_MODEL', model),
        AppendEnvironmentVariable(
            'GZ_SIM_RESOURCE_PATH', os.path.join(tb3_gazebo, 'models')),
        gz_server,
        gz_client,
        TimerAction(period=3.0, actions=[spawn_robot]),
        bridge,
        robot_state_publisher,
    ]
