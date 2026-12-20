"""Integration test: train on the maze and verify the learned policy."""

import json

from qlearning.train import run_greedy_episode
from qlearning.agent import QLearningAgent
from qlearning.env import GridWorld
from qlearning.train import train


def test_training_converges_to_optimal_path(tmp_path):
    metrics = train(
        episodes=300,
        max_steps=100,
        seed=123,
        out_dir=tmp_path,
        make_gif=False,
    )
    assert metrics["greedy_eval"]["success"] is True
    assert metrics["greedy_eval"]["steps"] == metrics["shortest_path_length"] == 14
    assert metrics["first_success_episode"] is not None
    assert metrics["success_rate_last_100"] >= 0.95

    for name in (
        "metrics.json", "q_table.npy", "history.csv", "policy.csv",
        "learning_curve.png", "policy_grid.png", "learned_path.png",
    ):
        assert (tmp_path / name).exists(), name

    saved = json.loads((tmp_path / "metrics.json").read_text())
    assert saved["algorithm"] == "Tabular Q-Learning"
