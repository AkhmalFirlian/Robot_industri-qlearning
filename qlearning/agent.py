"""Tabular Q-Learning agent."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np


class QLearningAgent:
    """Off-policy temporal-difference learning with a Q-table.

    Update rule (Watkins, 1989):
        Q(s, a) <- Q(s, a) + alpha * (r + gamma * max_a' Q(s', a') - Q(s, a))
    """

    def __init__(
        self,
        n_states: int,
        n_actions: int,
        alpha: float = 0.1,
        gamma: float = 0.95,
        epsilon: float = 1.0,
        epsilon_min: float = 0.05,
        epsilon_decay: float = 0.985,
        seed: Optional[int] = 123,
    ) -> None:
        if not (0.0 < alpha <= 1.0):
            raise ValueError("alpha harus di rentang (0, 1]")
        if not (0.0 <= gamma <= 1.0):
            raise ValueError("gamma harus di rentang [0, 1]")
        if not (0.0 <= epsilon <= 1.0):
            raise ValueError("epsilon harus di rentang [0, 1]")

        self.n_states = int(n_states)
        self.n_actions = int(n_actions)
        self.alpha = float(alpha)
        self.gamma = float(gamma)
        self.epsilon = float(epsilon)
        self.epsilon_min = float(epsilon_min)
        self.epsilon_decay = float(epsilon_decay)
        self.rng = np.random.default_rng(seed)

        self.q_table = np.zeros((self.n_states, self.n_actions), dtype=float)

    # ------------------------------------------------------------------
    # Action selection
    # ------------------------------------------------------------------
    def greedy_action(self, state: int) -> int:
        """Pick the action with maximum Q-value (random tie-breaking)."""
        values = self.q_table[int(state)]
        best = np.flatnonzero(np.isclose(values, values.max()))
        if len(best) == 1:
            return int(best[0])
        return int(self.rng.choice(best))

    def select_action(self, state: int, explore: bool = True) -> int:
        """Epsilon-greedy action selection."""
        if explore and self.rng.random() < self.epsilon:
            return int(self.rng.integers(self.n_actions))
        return self.greedy_action(state)

    # ------------------------------------------------------------------
    # Learning update
    # ------------------------------------------------------------------
    def update(
        self,
        state: int,
        action: int,
        reward: float,
        next_state: int,
        terminated: bool,
    ) -> float:
        """One Q-Learning update. Returns the absolute TD error."""
        state = int(state)
        action = int(action)
        next_state = int(next_state)

        bootstrap = 0.0 if terminated else float(np.max(self.q_table[next_state]))
        td_target = float(reward) + self.gamma * bootstrap
        td_error = td_target - float(self.q_table[state, action])
        self.q_table[state, action] += self.alpha * td_error
        return abs(td_error)

    def decay_epsilon(self) -> float:
        """Call once per episode."""
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        return self.epsilon

    def policy(self) -> np.ndarray:
        """Greedy policy for every state (argmax with deterministic first tie)."""
        return np.argmax(self.q_table, axis=1).astype(int)

    def max_q(self) -> np.ndarray:
        return np.max(self.q_table, axis=1)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, self.q_table)

    @classmethod
    def load(cls, path: str | Path, **kwargs) -> "QLearningAgent":
        q = np.load(path)
        agent = cls(n_states=q.shape[0], n_actions=q.shape[1], **kwargs)
        agent.q_table = q.astype(float)
        return agent
