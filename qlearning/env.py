"""Simple deterministic gridworld environment for tabular Q-Learning.

Grid symbols:
    'S' : start
    'G' : goal
    '#' : wall / obstacle
    '.' : free cell
"""

from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

Cell = Tuple[int, int]

# Action space: 0=up, 1=down, 2=left, 3=right
ACTIONS: Tuple[Cell, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
ACTION_NAMES: Tuple[str, ...] = ("atas", "bawah", "kiri", "kanan")
ACTION_SYMBOLS: Tuple[str, ...] = ("↑", "↓", "←", "→")

DEFAULT_LAYOUT: Tuple[str, ...] = (
    "S.......",
    ".##.##..",
    ".....#..",
    ".##.#.#.",
    ".#....#.",
    ".#.##...",
    "...#....",
    ".......G",
)


class GridWorld:
    """A small maze that an agent must solve by trial and error."""

    def __init__(
        self,
        layout: Sequence[str] = DEFAULT_LAYOUT,
        step_reward: float = -1.0,
        wall_penalty: float = -5.0,
        goal_reward: float = 100.0,
        max_steps: int = 200,
    ) -> None:
        if not layout:
            raise ValueError("Layout tidak boleh kosong")
        widths = {len(row) for row in layout}
        if len(widths) != 1:
            raise ValueError("Semua baris layout harus punya panjang sama")

        self.layout: Tuple[str, ...] = tuple(layout)
        self.rows = len(self.layout)
        self.cols = len(self.layout[0])
        self.n_states = self.rows * self.cols
        self.n_actions = len(ACTIONS)

        self.step_reward = float(step_reward)
        self.wall_penalty = float(wall_penalty)
        self.goal_reward = float(goal_reward)
        self.max_steps = int(max_steps)

        self.walls: set[int] = set()
        self.free_cells: List[int] = []
        self.start: Optional[int] = None
        self.goal: Optional[int] = None

        for r, row in enumerate(self.layout):
            for c, ch in enumerate(row):
                idx = self.to_index((r, c))
                if ch == "#":
                    self.walls.add(idx)
                else:
                    self.free_cells.append(idx)
                    if ch == "S":
                        self.start = idx
                    elif ch == "G":
                        self.goal = idx

        if self.start is None or self.goal is None:
            raise ValueError("Layout harus memiliki tepat satu 'S' dan satu 'G'")

        self._state = self.start
        self._steps = 0
        self._done = False

    # ------------------------------------------------------------------
    # Coordinate helpers
    # ------------------------------------------------------------------
    def to_index(self, cell: Cell) -> int:
        r, c = cell
        return r * self.cols + c

    def to_cell(self, index: int) -> Cell:
        return divmod(int(index), self.cols)

    def is_wall(self, index: int) -> bool:
        return int(index) in self.walls

    # ------------------------------------------------------------------
    # Environment API
    # ------------------------------------------------------------------
    @property
    def state(self) -> int:
        return self._state

    def reset(self) -> int:
        """Start a new episode and return the initial state index."""
        self._state = int(self.start)
        self._steps = 0
        self._done = False
        return self._state

    def step(self, action: int) -> Tuple[int, float, bool, bool, Dict[str, object]]:
        """Apply an action.

        Returns
        -------
        next_state, reward, terminated, truncated, info
        """
        if self._done:
            raise RuntimeError("Episode sudah selesai; panggil reset() dulu")
        if action not in range(self.n_actions):
            raise ValueError(f"Aksi tidak valid: {action}")

        r, c = self.to_cell(self._state)
        dr, dc = ACTIONS[action]
        nr, nc = r + dr, c + dc
        info: Dict[str, object] = {"action": action, "hit_wall": False}

        if not (0 <= nr < self.rows and 0 <= nc < self.cols):
            next_state = self._state
            reward = self.wall_penalty
            info["hit_wall"] = True
        else:
            candidate = self.to_index((nr, nc))
            if candidate in self.walls:
                next_state = self._state
                reward = self.wall_penalty
                info["hit_wall"] = True
            else:
                next_state = candidate
                if next_state == self.goal:
                    reward = self.goal_reward
                else:
                    reward = self.step_reward

        self._state = next_state
        self._steps += 1
        terminated = next_state == self.goal
        truncated = (not terminated) and self._steps >= self.max_steps
        self._done = terminated or truncated
        info["steps"] = self._steps
        return next_state, float(reward), terminated, truncated, info

    # ------------------------------------------------------------------
    # Utilities used by tests, metrics and visualization
    # ------------------------------------------------------------------
    def neighbors(self, index: int) -> List[int]:
        """Return valid free non-wall neighbours (used by BFS)."""
        r, c = self.to_cell(index)
        result: List[int] = []
        for dr, dc in ACTIONS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                nxt = self.to_index((nr, nc))
                if nxt not in self.walls:
                    result.append(nxt)
        return result

    def shortest_path(self) -> List[int]:
        """BFS shortest path from start to goal (list of state indices)."""
        assert self.start is not None and self.goal is not None
        queue: deque[int] = deque([self.start])
        parent: Dict[int, Optional[int]] = {self.start: None}
        while queue:
            cur = queue.popleft()
            if cur == self.goal:
                break
            for nxt in self.neighbors(cur):
                if nxt not in parent:
                    parent[nxt] = cur
                    queue.append(nxt)
        if self.goal not in parent:
            return []
        path: List[int] = []
        cur: Optional[int] = self.goal
        while cur is not None:
            path.append(cur)
            cur = parent[cur]
        return list(reversed(path))

    def render_ascii(self, agent_state: Optional[int] = None) -> str:
        """Return a text picture of the grid."""
        lines: List[str] = []
        for r, row in enumerate(self.layout):
            chars: List[str] = []
            for c, ch in enumerate(row):
                idx = self.to_index((r, c))
                if idx == agent_state:
                    chars.append("A")
                else:
                    chars.append(ch)
            lines.append("".join(chars))
        return "\n".join(lines)
