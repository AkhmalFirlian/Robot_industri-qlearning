"""Tabular Q-Learning environment built from a ROS occupancy-grid map.

The map used here is the same ``turtlebot3_world`` map used by the A* project
(``maps/turtlebot3_world.yaml`` + ``.pgm``).  The full-resolution occupancy
grid is inflated by the TurtleBot3 footprint and downsampled to a coarse grid
so tabular Q-Learning stays small and fast.
"""

from __future__ import annotations

import math
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import yaml
from PIL import Image

from .env import ACTIONS, ACTION_NAMES, ACTION_SYMBOLS

UNKNOWN = -1
FREE = 0
OCCUPIED = 100


def _load_occupancy(yaml_path: str | Path, allow_unknown: bool = False) -> Tuple[np.ndarray, float, Tuple[float, float, float]]:
    """Load ``map.yaml`` + image into an int8 occupancy grid (row-major top-down)."""
    yaml_path = Path(yaml_path).expanduser()
    meta = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    image_path = Path(meta["image"])
    if not image_path.is_absolute():
        image_path = yaml_path.parent / image_path

    pixels = np.asarray(Image.open(image_path).convert("L"), dtype=np.float64)
    resolution = float(meta.get("resolution", 0.05))
    negate = bool(meta.get("negate", 0))
    occupied_thresh = float(meta.get("occupied_thresh", 0.65))
    free_thresh = float(meta.get("free_thresh", 0.196))
    origin = meta.get("origin", [0.0, 0.0, 0.0])

    grey = pixels / 255.0
    prob = grey if negate else 1.0 - grey

    occupancy = np.full(pixels.shape, UNKNOWN, dtype=np.int8)
    occupancy[prob > occupied_thresh] = OCCUPIED
    occupancy[prob < free_thresh] = FREE
    if allow_unknown:
        occupancy[occupancy == UNKNOWN] = FREE

    origin_tuple = (
        float(origin[0]),
        float(origin[1]),
        float(origin[2]) if len(origin) > 2 else 0.0,
    )
    return occupancy, resolution, origin_tuple


def _inflate(blocked: np.ndarray, radius_px: int) -> np.ndarray:
    """Binary dilation with a Euclidean disk of ``radius_px`` pixels."""
    if radius_px <= 0:
        return blocked.copy()
    height, width = blocked.shape
    dilated = np.zeros_like(blocked, dtype=bool)
    offsets = [
        (dr, dc)
        for dr in range(-radius_px, radius_px + 1)
        for dc in range(-radius_px, radius_px + 1)
        if dr * dr + dc * dc <= radius_px * radius_px
    ]
    for dr, dc in offsets:
        r_src0 = max(0, -dr)
        r_src1 = min(height, height - dr)
        c_src0 = max(0, -dc)
        c_src1 = min(width, width - dc)
        r_dst0 = max(0, dr)
        r_dst1 = r_dst0 + (r_src1 - r_src0)
        c_dst0 = max(0, dc)
        c_dst1 = c_dst0 + (c_src1 - c_src0)
        dilated[r_dst0:r_dst1, c_dst0:c_dst1] |= blocked[r_src0:r_src1, c_src0:c_src1]
    return dilated


class MapGridWorld:
    """Discrete maze built from the lecturer/A* occupancy map.

    State : coarse cell ``(row, col)`` represented as ``row * cols + col``
    Action: 0=up, 1=down, 2=left, 3=right (same as the 8x8 demo)
    """

    def __init__(
        self,
        yaml_path: str | Path = "maps/turtlebot3_world.yaml",
        downsample: int = 4,
        robot_radius: float = 0.105,
        safety_margin: float = 0.02,
        step_reward: float = -1.0,
        wall_penalty: float = -5.0,
        goal_reward: float = 100.0,
        max_steps: int = 300,
        start_xy: Tuple[float, float] = (-2.0, -0.5),
        goal_xy: Tuple[float, float] = (2.0, 0.5),
        allow_unknown: bool = False,
    ) -> None:
        yaml_path = Path(yaml_path).expanduser()
        self.yaml_path = yaml_path
        self.downsample = int(downsample)
        self.robot_radius = float(robot_radius)
        self.safety_margin = float(safety_margin)
        self.step_reward = float(step_reward)
        self.wall_penalty = float(wall_penalty)
        self.goal_reward = float(goal_reward)
        self.max_steps = int(max_steps)

        occupancy, map_resolution, origin = _load_occupancy(yaml_path, allow_unknown)
        self.occupancy_full = occupancy
        self.map_resolution = map_resolution
        self.origin = origin
        self.map_height, self.map_width = occupancy.shape

        hard_radius = max(self.robot_radius + self.safety_margin, map_resolution)
        radius_px = int(math.ceil(hard_radius / map_resolution))
        blocked_full = occupancy != FREE
        inflated_blocked = _inflate(blocked_full, radius_px)

        ys, xs = np.where(~inflated_blocked)
        if len(ys) == 0:
            raise ValueError("Peta tidak memiliki area bebas setelah inflasi")
        self.row0 = int(ys.min())
        self.col0 = int(xs.min())
        r1 = int(ys.max()) + 1
        c1 = int(xs.max()) + 1

        factor = self.downsample
        rows = int(math.ceil((r1 - self.row0) / factor))
        cols = int(math.ceil((c1 - self.col0) / factor))
        self.rows = rows
        self.cols = cols
        self.n_states = rows * cols
        self.n_actions = len(ACTIONS)
        self.coarse_resolution = map_resolution * factor

        free_mask = np.zeros((rows, cols), dtype=bool)
        for r in range(rows):
            for c in range(cols):
                pr0 = self.row0 + r * factor
                pc0 = self.col0 + c * factor
                pr1 = min(pr0 + factor, self.map_height)
                pc1 = min(pc0 + factor, self.map_width)
                # A coarse cell is free only if every full-res pixel is safe.
                free_mask[r, c] = not bool(inflated_blocked[pr0:pr1, pc0:pc1].any())

        self.free_mask = free_mask
        self.free_cells = [int(r * cols + c) for r, c in zip(*np.where(free_mask))]
        self.blocked_cells = set(range(self.n_states)) - set(self.free_cells)

        # World coordinates of each coarse cell centre.
        self.cell_x = np.zeros((rows, cols), dtype=float)
        self.cell_y = np.zeros((rows, cols), dtype=float)
        yaw = self.origin[2]
        cos_a, sin_a = math.cos(yaw), math.sin(yaw)
        for r in range(rows):
            for c in range(cols):
                mx = (self.col0 + (c + 0.5) * factor) * map_resolution
                my = (self.map_height - (self.row0 + (r + 0.5) * factor)) * map_resolution
                self.cell_x[r, c] = self.origin[0] + cos_a * mx - sin_a * my
                self.cell_y[r, c] = self.origin[1] + sin_a * mx + cos_a * my

        self.start_xy = tuple(map(float, start_xy))
        self.goal_xy = tuple(map(float, goal_xy))
        self.start = self.world_to_state(*self.start_xy)
        self.goal = self.world_to_state(*self.goal_xy)
        self.start = self._snap_state(self.start)
        self.goal = self._snap_state(self.goal)

        self._state = self.start
        self._steps = 0
        self._done = False

    # ------------------------------------------------------------------
    # Coordinate conversion
    # ------------------------------------------------------------------
    def world_to_cell(self, x: float, y: float) -> Tuple[int, int]:
        dx, dy = x - self.origin[0], y - self.origin[1]
        yaw = self.origin[2]
        cos_a, sin_a = math.cos(yaw), math.sin(yaw)
        mx = cos_a * dx + sin_a * dy
        my = -sin_a * dx + cos_a * dy
        # Continuous image pixel index (pixel centre at k + 0.5).
        col_px = mx / self.map_resolution - 0.5
        row_px = self.map_height - 1 - (my / self.map_resolution - 0.5)
        col = int(math.floor((col_px - self.col0) / self.downsample))
        row = int(math.floor((row_px - self.row0) / self.downsample))
        return row, col

    def world_to_state(self, x: float, y: float) -> int:
        r, c = self.world_to_cell(x, y)
        if 0 <= r < self.rows and 0 <= c < self.cols:
            return r * self.cols + c
        # Outside the cropped grid: clamp into the grid.
        r = min(max(r, 0), self.rows - 1)
        c = min(max(c, 0), self.cols - 1)
        return r * self.cols + c

    def cell_to_world(self, row: int, col: int) -> Tuple[float, float]:
        return float(self.cell_x[row, col]), float(self.cell_y[row, col])

    def state_to_cell(self, state: int) -> Tuple[int, int]:
        return divmod(int(state), self.cols)

    def state_to_world(self, state: int) -> Tuple[float, float]:
        r, c = self.state_to_cell(state)
        return self.cell_to_world(r, c)

    def is_free(self, state: int) -> bool:
        if not (0 <= int(state) < self.n_states):
            return False
        r, c = self.state_to_cell(state)
        return bool(self.free_mask[r, c])

    def _snap_state(self, state: int, max_radius: int = 8) -> int:
        """Return ``state`` if free, else the nearest free cell."""
        if self.is_free(state):
            return int(state)
        r0, c0 = self.state_to_cell(state)
        best = None
        best_d = math.inf
        for dr in range(-max_radius, max_radius + 1):
            for dc in range(-max_radius, max_radius + 1):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < self.rows and 0 <= c < self.cols and self.free_mask[r, c]:
                    d = math.hypot(dr, dc)
                    if d < best_d:
                        best_d = d
                        best = r * self.cols + c
        if best is None:
            raise ValueError(f"Tidak ada sel bebas di dekat state {state}")
        return int(best)

    def snap_world(self, x: float, y: float) -> Tuple[int, Tuple[float, float]]:
        """Map an arbitrary world point to a free coarse state and its centre."""
        raw = self.world_to_state(x, y)
        state = self._snap_state(raw)
        return state, self.state_to_world(state)

    def set_start_xy(self, x: float, y: float) -> int:
        self.start_xy = (float(x), float(y))
        self.start = self._snap_state(self.world_to_state(x, y))
        return self.start

    def set_goal_xy(self, x: float, y: float) -> int:
        self.goal_xy = (float(x), float(y))
        self.goal = self._snap_state(self.world_to_state(x, y))
        return self.goal

    # ------------------------------------------------------------------
    # Environment API (compatible with GridWorld)
    # ------------------------------------------------------------------
    @property
    def state(self) -> int:
        return self._state

    def reset(self, start: Optional[int] = None) -> int:
        self._state = self.start if start is None else int(start)
        self._steps = 0
        self._done = False
        return self._state

    def step(self, action: int) -> Tuple[int, float, bool, bool, Dict[str, object]]:
        if self._done:
            raise RuntimeError("Episode sudah selesai; panggil reset() dulu")
        if action not in range(self.n_actions):
            raise ValueError(f"Aksi tidak valid: {action}")

        r, c = self.state_to_cell(self._state)
        dr, dc = ACTIONS[action]
        nr, nc = r + dr, c + dc
        info: Dict[str, object] = {"action": action, "hit_wall": False}

        if not (0 <= nr < self.rows and 0 <= nc < self.cols) or not self.free_mask[nr, nc]:
            next_state = self._state
            reward = self.wall_penalty
            info["hit_wall"] = True
        else:
            next_state = nr * self.cols + nc
            reward = self.goal_reward if next_state == self.goal else self.step_reward

        self._state = next_state
        self._steps += 1
        terminated = next_state == self.goal
        truncated = (not terminated) and self._steps >= self.max_steps
        self._done = terminated or truncated
        info["steps"] = self._steps
        return next_state, float(reward), terminated, truncated, info

    # ------------------------------------------------------------------
    # Reference path and utilities
    # ------------------------------------------------------------------
    def neighbors(self, state: int) -> List[int]:
        r, c = self.state_to_cell(state)
        out: List[int] = []
        for dr, dc in ACTIONS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.rows and 0 <= nc < self.cols and self.free_mask[nr, nc]:
                out.append(nr * self.cols + nc)
        return out

    def shortest_path(self, start: Optional[int] = None,
                      goal: Optional[int] = None) -> List[int]:
        start = self.start if start is None else int(start)
        goal = self.goal if goal is None else int(goal)
        queue: deque[int] = deque([start])
        parent: Dict[int, Optional[int]] = {start: None}
        while queue:
            cur = queue.popleft()
            if cur == goal:
                break
            for nxt in self.neighbors(cur):
                if nxt not in parent:
                    parent[nxt] = cur
                    queue.append(nxt)
        if goal not in parent:
            return []
        path: List[int] = []
        cur: Optional[int] = goal
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        return list(reversed(path))

    def metadata(self) -> Dict[str, object]:
        return {
            "map_yaml": str(self.yaml_path),
            "downsample": self.downsample,
            "map_resolution": self.map_resolution,
            "coarse_resolution": self.coarse_resolution,
            "origin": list(self.origin),
            "map_height": self.map_height,
            "map_width": self.map_width,
            "row0": self.row0,
            "col0": self.col0,
            "rows": self.rows,
            "cols": self.cols,
            "n_states": self.n_states,
            "n_free_cells": len(self.free_cells),
            "n_actions": self.n_actions,
            "robot_radius": self.robot_radius,
            "safety_margin": self.safety_margin,
            "step_reward": self.step_reward,
            "wall_penalty": self.wall_penalty,
            "goal_reward": self.goal_reward,
            "max_steps": self.max_steps,
        }

    def render_ascii(self, path: Optional[Sequence[int]] = None) -> str:
        path_set = set(int(s) for s in (path or []))
        start = self.start if path is None or not path else int(path[0])
        goal = self.goal if path is None or not path else int(path[-1])
        lines: List[str] = []
        for r in range(self.rows):
            row_chars: List[str] = []
            for c in range(self.cols):
                s = r * self.cols + c
                if not self.free_mask[r, c]:
                    row_chars.append("#")
                elif s == start:
                    row_chars.append("S")
                elif s == goal:
                    row_chars.append("G")
                elif s in path_set:
                    row_chars.append("*")
                else:
                    row_chars.append(".")
            lines.append("".join(row_chars))
        return "\n".join(lines)


__all__ = [
    "MapGridWorld", "ACTIONS", "ACTION_NAMES", "ACTION_SYMBOLS",
    "UNKNOWN", "FREE", "OCCUPIED",
]
