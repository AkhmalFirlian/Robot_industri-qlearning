"""Unit tests for the tabular Q-Learning agent."""

import numpy as np
import pytest

from qlearning.agent import QLearningAgent


def test_update_terminal_uses_reward_only():
    agent = QLearningAgent(n_states=3, n_actions=2, alpha=0.5, gamma=0.9)
    td = agent.update(state=0, action=1, reward=10.0, next_state=1, terminated=True)
    assert np.isclose(agent.q_table[0, 1], 5.0)
    assert np.isclose(td, 10.0)


def test_update_nonterminal_bootstraps_max_q():
    agent = QLearningAgent(n_states=3, n_actions=2, alpha=0.5, gamma=0.9)
    agent.q_table[1] = [2.0, 8.0]
    agent.update(state=0, action=0, reward=-1.0, next_state=1, terminated=False)
    target = -1.0 + 0.9 * 8.0
    assert np.isclose(agent.q_table[0, 0], 0.5 * target)


def test_greedy_action_selects_max_value():
    agent = QLearningAgent(n_states=2, n_actions=3, seed=0)
    agent.q_table[0] = [1.0, 5.0, 2.0]
    assert agent.greedy_action(0) == 1


def test_epsilon_exploration_and_decay():
    agent = QLearningAgent(
        n_states=2, n_actions=2, epsilon=1.0, epsilon_min=0.05,
        epsilon_decay=0.5, seed=1,
    )
    agent.q_table[0] = [0.0, 100.0]
    actions = {agent.select_action(0) for _ in range(50)}
    assert actions == {0, 1}  # masih eksplorasi
    assert agent.decay_epsilon() == 0.5
    assert agent.decay_epsilon() == 0.25
    assert agent.decay_epsilon() == 0.125
    assert agent.decay_epsilon() == 0.0625
    assert agent.decay_epsilon() == 0.05


def test_policy_returns_argmax_per_state():
    agent = QLearningAgent(n_states=2, n_actions=3)
    agent.q_table = np.array([[0.1, 0.9, 0.2], [5.0, 1.0, 4.0]])
    assert agent.policy().tolist() == [1, 0]


def test_save_and_load(tmp_path):
    agent = QLearningAgent(n_states=4, n_actions=2, seed=5)
    agent.q_table = np.arange(8, dtype=float).reshape(4, 2)
    path = tmp_path / "q.npy"
    agent.save(path)
    loaded = QLearningAgent.load(path)
    assert loaded.q_table.shape == (4, 2)
    assert np.allclose(loaded.q_table, agent.q_table)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"alpha": 0.0},
        {"gamma": 1.5},
        {"epsilon": -0.1},
    ],
)
def test_invalid_hyperparameters(kwargs):
    with pytest.raises(ValueError):
        QLearningAgent(n_states=2, n_actions=2, **kwargs)
