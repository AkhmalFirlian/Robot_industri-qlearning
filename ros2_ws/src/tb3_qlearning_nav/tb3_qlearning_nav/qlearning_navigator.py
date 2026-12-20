#!/usr/bin/env python3
"""Q-Learning navigation node for TurtleBot3.

The global planner is a tabular Q-Learning policy trained offline on the same
``turtlebot3_world`` occupancy map used by the A* project.  The node loads the
saved Q-tables (``q_tables.npz``), rolls out the greedy policy for each mission
leg, and follows the resulting path with the same pure-pursuit controller
approach as the A* project.

Goals can come from:
  * a waypoint CSV (``waypoints_demo.csv`` — P1..P4)
  * RViz "2D Goal Pose" for one of the trained goals (P1..P4)
"""

from __future__ import annotations

import csv
import json
import math
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped, Twist, TwistStamped
from nav_msgs.msg import OccupancyGrid, Path as PathMsg
from rclpy.node import Node
from rclpy.qos import (DurabilityPolicy, QoSProfile, ReliabilityPolicy)
from rclpy.time import Time
from std_msgs.msg import String
from tf2_ros import Buffer, TransformException, TransformListener

# Must match qlearning.env.ACTIONS: up, down, left, right
ACTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


@dataclass
class Goal:
    name: str
    x: float
    y: float
    yaw: Optional[float] = None
    leg: str = ''


def _wrap(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _yaw_from_quaternion(q) -> float:
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                      1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def _quaternion_from_yaw(yaw: float) -> Tuple[float, float, float, float]:
    return 0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0)


def _distance(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _path_length(points: List[Tuple[float, float]]) -> float:
    return sum(_distance(p, q) for p, q in zip(points, points[1:]))


class QLearningNavigator(Node):
    """Q-Learning policy rollout + pure-pursuit controller."""

    IDLE = 'IDLE'
    WAIT_POSE = 'WAIT_POSE'
    FOLLOWING = 'FOLLOWING'
    ALIGNING = 'ALIGNING'
    PAUSED = 'PAUSED'
    DONE = 'DONE'

    def __init__(self) -> None:
        super().__init__('qlearning_navigator')

        # ---------------------------------------------------------- parameters
        self.declare_parameter('map_data', '')
        self.declare_parameter('frame_id', 'map')
        self.declare_parameter('base_frame', 'base_footprint')
        self.declare_parameter('max_linear_speed', 0.15)
        self.declare_parameter('max_angular_speed', 1.2)
        self.declare_parameter('lookahead', 0.35)
        self.declare_parameter('goal_tolerance', 0.08)
        self.declare_parameter('yaw_tolerance', 0.12)
        self.declare_parameter('slow_radius', 0.60)
        self.declare_parameter('rotate_in_place_angle', 0.90)
        self.declare_parameter('goal_timeout', 180.0)
        self.declare_parameter('progress_timeout', 15.0)
        self.declare_parameter('control_rate', 20.0)
        self.declare_parameter('waypoints_file', '')
        self.declare_parameter('autostart', False)
        self.declare_parameter('loop', False)
        self.declare_parameter('enforce_goal_yaw', True)
        self.declare_parameter('pause_between_goals', 1.0)
        self.declare_parameter('publish_cmd_vel_stamped', True)
        self.declare_parameter('accept_goals', True)
        self.declare_parameter('log_dir', '')
        self.declare_parameter('goal_match_tolerance', 0.35)

        self.map_data_path = str(self.get_parameter('map_data').value)
        self.frame_id = str(self.get_parameter('frame_id').value)
        self.base_frame = str(self.get_parameter('base_frame').value)
        self.goal_tolerance = float(self.get_parameter('goal_tolerance').value)
        self.yaw_tolerance = float(self.get_parameter('yaw_tolerance').value)
        self.max_v = float(self.get_parameter('max_linear_speed').value)
        self.max_w = float(self.get_parameter('max_angular_speed').value)
        self.lookahead = float(self.get_parameter('lookahead').value)
        self.slow_radius = float(self.get_parameter('slow_radius').value)
        self.rotate_angle = float(
            self.get_parameter('rotate_in_place_angle').value)
        self.goal_timeout = float(self.get_parameter('goal_timeout').value)
        self.progress_timeout = float(
            self.get_parameter('progress_timeout').value)
        self.enforce_goal_yaw = bool(
            self.get_parameter('enforce_goal_yaw').value)
        self.accept_goals = bool(self.get_parameter('accept_goals').value)
        self.pause_between = float(
            self.get_parameter('pause_between_goals').value)
        self.goal_match_tolerance = float(
            self.get_parameter('goal_match_tolerance').value)

        # ------------------------------------------------------ Q-learning data
        if not self.map_data_path or not Path(self.map_data_path).is_file():
            raise FileNotFoundError(
                f'Data Q-Learning tidak ditemukan: {self.map_data_path}')
        data = np.load(self.map_data_path, allow_pickle=False)
        self.rows = int(data['rows'])
        self.cols = int(data['cols'])
        self.free_mask = data['free_mask'].astype(bool)
        self.cell_x = data['cell_x'].astype(float)
        self.cell_y = data['cell_y'].astype(float)
        self.map_resolution = float(data['map_resolution'])
        self.coarse_resolution = float(data['coarse_resolution'])
        self.origin = tuple(float(v) for v in data['origin'])
        self.map_height = int(data['map_height'])
        self.map_width = int(data['map_width'])
        self.downsample = int(data['downsample'])
        self.row0 = int(data['row0'])
        self.col0 = int(data['col0'])
        self.occupancy = data['occupancy'].astype(np.int8)
        self.leg_names = [str(v) for v in data['leg_names'].tolist()]
        self.leg_starts = data['leg_starts'].astype(float)
        self.leg_goals = data['leg_goals'].astype(float)
        self.leg_yaws = data['leg_yaws'].astype(float)
        self.leg_start_states = data['leg_start_states'].astype(int)
        self.leg_goal_states = data['leg_goal_states'].astype(int)
        self.q_tables: Dict[str, np.ndarray] = {
            name: data[f'q_{name}'].astype(float) for name in self.leg_names
        }
        self.get_logger().info(
            f'Loaded Q-tables for {self.leg_names} from {self.map_data_path}')

        # ---------------------------------------------------------------- state
        self.state = self.IDLE
        self.queue: deque[Goal] = deque()
        self.current_goal: Optional[Goal] = None
        self.path: List[Tuple[float, float]] = []
        self.path_index = 0
        self.results: List[List[object]] = []
        self.goal_start_time = 0.0
        self.pause_until = 0.0
        self.align_start_time = 0.0
        self.best_remaining = math.inf
        self.last_progress_time = 0.0
        self._last_status_time = 0.0
        self._mission_source = ''
        self.loop = bool(self.get_parameter('loop').value)
        self._deferred_start = math.inf
        self._deferred_goals: List[Goal] = []

        # ------------------------------------------------------------ ROS I/O
        map_qos = QoSProfile(
            depth=1,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            reliability=ReliabilityPolicy.RELIABLE,
        )
        self.map_pub = self.create_publisher(OccupancyGrid, 'map', map_qos)
        self.path_pub = self.create_publisher(
            PathMsg, 'qlearning_path', map_qos)
        self.status_pub = self.create_publisher(
            String, 'qlearning_status', 10)
        self.stamped_cmd = bool(
            self.get_parameter('publish_cmd_vel_stamped').value)
        cmd_type = TwistStamped if self.stamped_cmd else Twist
        self.cmd_pub = self.create_publisher(cmd_type, 'cmd_vel', 10)

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.create_subscription(
            PoseStamped, 'goal_pose', self._on_goal_pose, 10)
        self.create_subscription(
            PoseStamped, 'move_base_simple/goal', self._on_goal_pose, 10)

        # Publish the original occupancy map for RViz.
        self._publish_map()

        # Start-up mission loading.
        waypoints_file = str(self.get_parameter('waypoints_file').value).strip()
        autostart = bool(self.get_parameter('autostart').value)
        if waypoints_file:
            self._mission_source = waypoints_file
            if autostart:
                self._deferred_start = self._now() + 3.0
                self._deferred_goals = self._load_waypoints(waypoints_file)
            else:
                self.get_logger().info(
                    f'Waypoints ready in {waypoints_file}; send RViz goal '
                    '(trained P1..P4) or set autostart:=true')
        self.get_logger().info(
            'Q-Learning navigator ready. Trained goals: '
            + ', '.join(
                f'{n} ({xy[0]:.2f}, {xy[1]:.2f})'
                for n, xy in zip(self.leg_names, self.leg_goals)
            ))

        rate = float(self.get_parameter('control_rate').value)
        self.create_timer(1.0 / max(rate, 1.0), self._on_timer)

    # ---------------------------------------------------------------- helpers
    def _now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def _publish_map(self) -> None:
        msg = OccupancyGrid()
        msg.header.frame_id = self.frame_id
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.info.resolution = float(self.map_resolution)
        msg.info.width = int(self.map_width)
        msg.info.height = int(self.map_height)
        msg.info.origin.position.x = float(self.origin[0])
        msg.info.origin.position.y = float(self.origin[1])
        qx, qy, qz, qw = _quaternion_from_yaw(float(self.origin[2]))
        msg.info.origin.orientation.x = qx
        msg.info.origin.orientation.y = qy
        msg.info.origin.orientation.z = qz
        msg.info.origin.orientation.w = qw
        # OccupancyGrid data is row-major starting from the bottom-left corner
        # (y = 0 at origin.y), while the map image is stored top-down.  Flip
        # vertically so RViz shows the map in the same orientation as TF,
        # LaserScan and the Q-Learning path.
        map_cells = np.flipud(self.occupancy).astype(np.int8).flatten()
        msg.data = map_cells.tolist()
        self.map_pub.publish(msg)

    def _world_to_cell(self, x: float, y: float) -> Tuple[int, int]:
        dx, dy = x - self.origin[0], y - self.origin[1]
        yaw = self.origin[2]
        cos_a, sin_a = math.cos(yaw), math.sin(yaw)
        mx = cos_a * dx + sin_a * dy
        my = -sin_a * dx + cos_a * dy
        col_px = mx / self.map_resolution - 0.5
        row_px = self.map_height - 1 - (my / self.map_resolution - 0.5)
        col = int(math.floor((col_px - self.col0) / self.downsample))
        row = int(math.floor((row_px - self.row0) / self.downsample))
        return row, col

    def _wirefree(self, x: float, y: float) -> bool:
        r, c = self._world_to_cell(x, y)
        return (0 <= r < self.rows and 0 <= c < self.cols
                and bool(self.free_mask[r, c]))

    def _state_world(self, state: int) -> Tuple[float, float]:
        r, c = divmod(int(state), self.cols)
        return float(self.cell_x[r, c]), float(self.cell_y[r, c])

    def _line_of_sight(self, p0: Tuple[float, float],
                       p1: Tuple[float, float], step: float = 0.04) -> bool:
        dist = _distance(p0, p1)
        samples = max(2, int(dist / step))
        for i in range(samples + 1):
            ratio = i / samples
            x = p0[0] + (p1[0] - p0[0]) * ratio
            y = p0[1] + (p1[1] - p0[1]) * ratio
            if not self._wirefree(x, y):
                return False
        return True

    def _smooth_path(self, points: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        if len(points) < 3:
            return list(points)
        result = [points[0]]
        anchor = 0
        while anchor < len(points) - 1:
            best = anchor + 1
            for candidate in range(len(points) - 1, anchor, -1):
                if self._line_of_sight(points[anchor], points[candidate]):
                    best = candidate
                    break
            result.append(points[best])
            anchor = best
        return result

    @staticmethod
    def _resample(points: List[Tuple[float, float]],
                  spacing: float = 0.05) -> List[Tuple[float, float]]:
        if len(points) < 2:
            return list(points)
        result = [points[0]]
        for start, end in zip(points, points[1:]):
            segment = _distance(start, end)
            steps = max(1, int(math.ceil(segment / spacing)))
            for i in range(1, steps + 1):
                ratio = i / steps
                result.append((
                    start[0] + (end[0] - start[0]) * ratio,
                    start[1] + (end[1] - start[1]) * ratio,
                ))
        result[-1] = points[-1]
        return result

    def _leg_index(self, leg_name: str) -> int:
        try:
            return self.leg_names.index(leg_name)
        except ValueError as exc:
            raise ValueError(f'Leg tidak dikenal: {leg_name}') from exc

    def _rollout_q_policy(self, leg_name: str) -> List[int]:
        """Greedy roll-out of the trained Q-table for one leg."""
        idx = self._leg_index(leg_name)
        q = self.q_tables[leg_name]
        start_state = int(self.leg_start_states[idx])
        goal_state = int(self.leg_goal_states[idx])
        states = [start_state]
        state = start_state
        limit = self.rows * self.cols * 2
        for _ in range(limit):
            if state == goal_state:
                break
            action = int(np.argmax(q[state]))
            r, c = divmod(state, self.cols)
            dr, dc = ACTIONS[action]
            nr, nc = r + dr, c + dc
            if not (0 <= nr < self.rows and 0 <= nc < self.cols
                    and self.free_mask[nr, nc]):
                raise RuntimeError(
                    f'Kebijakan Q ({leg_name}) memilih aksi ke dinding di sel ({r}, {c})')
            next_state = nr * self.cols + nc
            if next_state == state:
                break
            states.append(next_state)
            state = next_state
        if states[-1] != goal_state:
            raise RuntimeError(
                f'Rollout kebijakan Q untuk {leg_name} tidak mencapai goal')
        return states

    def _plan_q_path(self, goal: Goal, pose: Tuple[float, float, float]
                     ) -> Optional[List[Tuple[float, float]]]:
        leg_name = goal.leg or goal.name
        idx = self._leg_index(leg_name)
        expected_start = (float(self.leg_starts[idx, 0]),
                          float(self.leg_starts[idx, 1]))
        if _distance((pose[0], pose[1]), expected_start) > 0.50:
            self.get_logger().warning(
                f'{leg_name}: robot di ({pose[0]:.2f}, {pose[1]:.2f}) jauh dari '
                f'start latih ({expected_start[0]:.2f}, {expected_start[1]:.2f}); '
                'kebijakan Q mungkin tidak optimal')

        try:
            states = self._rollout_q_policy(leg_name)
        except RuntimeError as exc:
            self.get_logger().error(str(exc))
            return None

        points = [self._state_world(s) for s in states]
        points[0] = (float(pose[0]), float(pose[1]))
        points[-1] = (float(goal.x), float(goal.y))
        smoothed = self._smooth_path(points)
        path = self._resample(smoothed, spacing=0.05)
        path[0] = (float(pose[0]), float(pose[1]))
        path[-1] = (float(goal.x), float(goal.y))
        return path

    def _load_waypoints(self, path: str) -> List[Goal]:
        goals: List[Goal] = []
        try:
            with Path(path).expanduser().open(newline='') as stream:
                for row in csv.DictReader(stream):
                    name = (row.get('name') or f'P{len(goals) + 1}').strip()
                    x = float(row['x'])
                    y = float(row['y'])
                    yaw = float(row.get('yaw_rad') or 0.0)
                    leg = name if name in self.leg_names else self._nearest_leg(x, y)
                    if leg is None:
                        self.get_logger().warning(
                            f'Waypoint {name} ({x:.2f}, {y:.2f}) bukan goal Q-Learning terlatih; dilewati')
                        continue
                    goals.append(Goal(name=name, x=x, y=y, yaw=yaw, leg=leg))
        except OSError as exc:
            self.get_logger().error(f'Cannot read waypoints file: {exc}')
            return []
        return goals

    def _nearest_leg(self, x: float, y: float) -> Optional[str]:
        best = None
        best_dist = math.inf
        for i, name in enumerate(self.leg_names):
            d = _distance((x, y), (float(self.leg_goals[i, 0]),
                                   float(self.leg_goals[i, 1])))
            if d < best_dist:
                best_dist = d
                best = name
        if best_dist <= self.goal_match_tolerance:
            return best
        return None

    # ---------------------------------------------------------------- goals
    def _on_goal_pose(self, msg: PoseStamped) -> None:
        if not self.accept_goals:
            self.get_logger().info('Goal ignored (accept_goals:=false)')
            return
        x = float(msg.pose.position.x)
        y = float(msg.pose.position.y)
        leg = self._nearest_leg(x, y)
        if leg is None:
            self.get_logger().warning(
                f'RViz goal ({x:.2f}, {y:.2f}) bukan salah satu goal terlatih: '
                + ', '.join(f'{n} ({xy[0]:.2f}, {xy[1]:.2f})'
                            for n, xy in zip(self.leg_names, self.leg_goals)))
            return
        yaw = _yaw_from_quaternion(msg.pose.orientation)
        goal = Goal(name=leg, x=x, y=y, yaw=yaw, leg=leg)
        self.get_logger().info(
            f'New RViz goal: {leg} ({x:.2f}, {y:.2f})')
        self._abort_mission('replaced by a new RViz goal')
        self.start_mission([goal], source='goal_pose')

    def start_mission(self, goals: List[Goal], source: str = '') -> None:
        if not goals:
            self.get_logger().warning('Mission ignored: no goals')
            return
        self.queue = deque(goals)
        self.results = []
        self._mission_source = source
        self.get_logger().info(
            f'Mission started ({len(goals)} goal(s), source={source})')
        self._begin_next_goal()

    def _begin_next_goal(self) -> None:
        if not self.queue:
            self._end_mission()
            return
        self.current_goal = self.queue.popleft()
        self.best_remaining = math.inf
        self.state = self.WAIT_POSE
        self._publish_status('waiting for TF')

    def _end_mission(self, aborted: str = '') -> None:
        self._stop()
        self.state = self.DONE
        self._publish_status('mission finished ' + aborted)
        self._write_log()
        success = bool(self.results) and all(
            row[4] == 'SUCCEEDED' for row in self.results)
        if (self.loop and success
                and Path(self._mission_source).is_file()):
            goals = self._load_waypoints(self._mission_source)
            if goals:
                self.start_mission(goals, source=self._mission_source)
                return
        self.get_logger().info('Mission finished')
        self.current_goal = None
        self.path = []
        self.state = self.IDLE

    def _abort_mission(self, reason: str) -> None:
        if self.state in (self.IDLE, self.DONE) and not self.results:
            self._stop()
            return
        self.get_logger().warning(f'Aborting mission: {reason}')
        self._end_mission(aborted=f'({reason})')

    def _finish_goal(self, status: str, message: str = '') -> None:
        self._stop()
        if self.current_goal is None:
            return
        duration = max(0.0, self._now() - self.goal_start_time)
        straight = _distance(
            (self.path[0][0], self.path[0][1]),
            (self.current_goal.x, self.current_goal.y)) if self.path else 0.0
        self.results.append([
            self.current_goal.name, self.current_goal.x, self.current_goal.y,
            self.current_goal.yaw if self.current_goal.yaw is not None else 0.0,
            status, round(duration, 2), round(_path_length(self.path), 2),
            round(straight, 2), message,
        ])
        self.get_logger().info(
            f'{self.current_goal.name}: {status} in {duration:.1f} s ({message})')
        self._publish_status(message)
        if status == 'SUCCEEDED' and self.queue:
            self.current_goal = None
            self.path = []
            self.state = self.PAUSED
            self.pause_until = self._now() + self.pause_between
            return
        if status != 'SUCCEEDED':
            self.get_logger().warning(
                'Mission stopped at first failed goal (module 3 rule)')
        self.current_goal = None
        self.path = []
        self._end_mission()

    # ------------------------------------------------------------- planning
    def _begin_following(self, path: List[Tuple[float, float]]) -> None:
        self.path = path
        self.path_index = 0
        self.state = self.FOLLOWING
        self.goal_start_time = self._now()
        self.best_remaining = math.inf
        self.last_progress_time = self.goal_start_time
        self._publish_path()
        self._publish_status('following Q-Learning path')
        self.get_logger().info(
            f'Q-policy path for {self.current_goal.name}: {len(path)} points, '
            f'{_path_length(path):.2f} m' if self.current_goal else 'path ready')

    def _publish_path(self) -> None:
        msg = PathMsg()
        msg.header.frame_id = self.frame_id
        msg.header.stamp = self.get_clock().now().to_msg()
        for x, y in self.path:
            pose = PoseStamped()
            pose.header = msg.header
            pose.pose.position.x = x
            pose.pose.position.y = y
            pose.pose.orientation.w = 1.0
            msg.poses.append(pose)
        self.path_pub.publish(msg)

    def _publish_status(self, detail: str = '') -> None:
        remaining = math.inf
        if self.current_goal is not None and self.path:
            pose = self._lookup_pose()
            if pose is not None:
                remaining = _distance(
                    (pose[0], pose[1]),
                    (self.current_goal.x, self.current_goal.y))
        message = {
            'state': self.state,
            'goal': self.current_goal.name if self.current_goal else '',
            'x': self.current_goal.x if self.current_goal else None,
            'y': self.current_goal.y if self.current_goal else None,
            'remaining_m': None if math.isinf(remaining) else round(remaining, 3),
            'queue': len(self.queue),
            'path_points': len(self.path),
            'detail': detail,
        }
        self.status_pub.publish(String(data=json.dumps(message)))

    def _lookup_pose(self) -> Optional[Tuple[float, float, float]]:
        try:
            transform = self.tf_buffer.lookup_transform(
                self.frame_id, self.base_frame, Time())
        except TransformException:
            return None
        t = transform.transform.translation
        yaw = _yaw_from_quaternion(transform.transform.rotation)
        return float(t.x), float(t.y), yaw

    # ------------------------------------------------------------- control
    def _send_velocity(self, linear: float, angular: float) -> None:
        if self.stamped_cmd:
            message = TwistStamped()
            message.header.stamp = self.get_clock().now().to_msg()
            message.header.frame_id = self.base_frame
            message.twist.linear.x = linear
            message.twist.angular.z = angular
        else:
            message = Twist()
            message.linear.x = linear
            message.angular.z = angular
        self.cmd_pub.publish(message)

    def _stop(self) -> None:
        self._send_velocity(0.0, 0.0)

    def _nearest_index(self, x: float, y: float) -> int:
        best_index = self.path_index
        best_distance = math.inf
        last = min(len(self.path), self.path_index + 80)
        for index in range(self.path_index, last):
            dist = _distance(self.path[index], (x, y))
            if dist < best_distance:
                best_distance, best_index = dist, index
        if best_distance > 1.0:
            for index in range(len(self.path)):
                dist = _distance(self.path[index], (x, y))
                if dist < best_distance:
                    best_distance, best_index = dist, index
        return best_index

    def _lookahead_point(self, start: int) -> Tuple[float, float]:
        accumulated = 0.0
        point = self.path[start]
        for index in range(start + 1, len(self.path)):
            segment = _distance(self.path[index], point)
            accumulated += segment
            point = self.path[index]
            if accumulated >= self.lookahead:
                break
        return point

    def _follow(self, x: float, y: float, yaw: float) -> None:
        if self.current_goal is None or not self.path:
            return
        goal = self.current_goal
        dist_goal = math.hypot(goal.x - x, goal.y - y)

        if self._now() - self.goal_start_time > self.goal_timeout:
            self._finish_goal('TIMEOUT', f'exceeded {self.goal_timeout:.0f} s')
            return

        if dist_goal < self.best_remaining - 0.05:
            self.best_remaining = dist_goal
            self.last_progress_time = self._now()
        elif self._now() - self.last_progress_time > self.progress_timeout:
            self._finish_goal(
                'STUCK', f'no progress for {self.progress_timeout:.0f} s')
            return

        if dist_goal <= self.goal_tolerance:
            self._arrive(dist_goal)
            return

        index = self._nearest_index(x, y)
        self.path_index = index
        target = self._lookahead_point(index)
        dx, dy = target[0] - x, target[1] - y
        cos_yaw, sin_yaw = math.cos(yaw), math.sin(yaw)
        local_x = cos_yaw * dx + sin_yaw * dy
        local_y = -sin_yaw * dx + cos_yaw * dy
        distance_lookahead = max(math.hypot(local_x, local_y), 1e-6)
        alpha = math.atan2(local_y, local_x)

        if abs(alpha) > self.rotate_angle and dist_goal > 0.30:
            linear = 0.0
            angular = _clamp(1.8 * alpha, -self.max_w, self.max_w)
        else:
            linear = self.max_v * max(0.20, 1.0 - abs(alpha) / 1.2)
            if dist_goal < self.slow_radius:
                linear *= max(0.25, dist_goal / self.slow_radius)
            angular = 2.0 * linear * math.sin(alpha) / distance_lookahead
            linear = _clamp(linear, 0.0, self.max_v)
            angular = _clamp(angular, -self.max_w, self.max_w)
        self._send_velocity(linear, angular)

    def _arrive(self, dist_goal: float) -> None:
        self._stop()
        if (self.enforce_goal_yaw and self.current_goal is not None
                and self.current_goal.yaw is not None):
            self.state = self.ALIGNING
            self.align_start_time = self._now()
            self._publish_status('final yaw alignment')
            return
        self._finish_goal('SUCCEEDED', f'reached ({dist_goal * 100:.1f} cm)')

    def _align(self, yaw: float) -> None:
        if self.current_goal is None or self.current_goal.yaw is None:
            self._finish_goal('SUCCEEDED', 'reached')
            return
        error = _wrap(self.current_goal.yaw - yaw)
        if abs(error) < self.yaw_tolerance:
            self._stop()
            self._finish_goal('SUCCEEDED', 'reached with final yaw')
            return
        if self._now() - self.align_start_time > 12.0:
            self._stop()
            self._finish_goal('SUCCEEDED', 'reached, yaw alignment timed out')
            return
        self._send_velocity(0.0, _clamp(1.6 * error, -self.max_w, self.max_w))

    def _on_timer(self) -> None:
        if self.state == self.IDLE:
            if self._now() >= self._deferred_start and self._deferred_goals:
                self._deferred_start = math.inf
                goals = self._deferred_goals
                self._deferred_goals = []
                self.start_mission(goals, source=self._mission_source)
            return

        if self.state == self.DONE:
            return

        if self._now() - self._last_status_time >= 1.0:
            self._last_status_time = self._now()
            self._publish_status()

        if self.state == self.PAUSED:
            if self._now() >= self.pause_until:
                self._begin_next_goal()
            return

        pose = self._lookup_pose()
        if pose is None:
            self.state = self.WAIT_POSE
            self._publish_status('waiting for TF map->' + self.base_frame)
            return

        if self.state == self.WAIT_POSE:
            if self.current_goal is None:
                return
            path = self._plan_q_path(self.current_goal, pose)
            if path is None:
                self._finish_goal('NO_PATH', 'Q-Learning path failed')
                return
            self._begin_following(path)
            return

        if self.state == self.FOLLOWING:
            self._follow(*pose)
        elif self.state == self.ALIGNING:
            self._align(pose[2])

    # ------------------------------------------------------------------ log
    def _write_log(self) -> None:
        if not self.results:
            return
        log_dir = str(self.get_parameter('log_dir').value).strip()
        if log_dir:
            directory = Path(log_dir).expanduser()
        else:
            base = Path(self._mission_source).expanduser()
            directory = base.parent if base.name else Path.cwd()
        if not directory.exists():
            directory = Path.cwd()
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        log_path = directory / f'qlearning_mission_log_{stamp}.csv'
        try:
            with log_path.open('w', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow([
                    'goal', 'x', 'y', 'yaw_rad', 'status', 'duration_s',
                    'path_length_m', 'straight_distance_m', 'message'])
                writer.writerows(self.results)
            self.get_logger().info(f'Mission log written to {log_path}')
        except OSError as exc:
            self.get_logger().error(f'Cannot write mission log: {exc}')


def main(args=None) -> None:
    rclpy.init(args=args)
    node = QLearningNavigator()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node._stop()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
