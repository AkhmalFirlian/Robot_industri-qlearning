"""Train a tabular Q-Learning agent on the gridworld maze.

Usage:
    python3 -m qlearning.train
    python3 -m qlearning.train --episodes 800 --alpha 0.1 --gamma 0.95
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Dict, List

import numpy as np

from .agent import QLearningAgent
from .env import GridWorld
from .visualize import (
    make_demo_gif,
    make_rl_loop_diagram,
    plot_learning_curve,
    plot_maze,
    plot_path,
    plot_policy,
)


def run_greedy_episode(env: GridWorld, agent: QLearningAgent, max_steps: int = 500) -> Dict[str, object]:
    """Evaluate the learned greedy policy from the start state."""
    state = env.reset()
    path: List[int] = [state]
    total_reward = 0.0
    for _ in range(max_steps):
        action = agent.greedy_action(state)
        next_state, reward, terminated, truncated, _info = env.step(action)
        total_reward += reward
        path.append(next_state)
        state = next_state
        if terminated or truncated:
            break
    success = bool(path[-1] == env.goal)
    return {
        "success": success,
        "steps": len(path) - 1,
        "total_reward": float(total_reward),
        "path": path,
    }


def train(
    episodes: int = 400,
    alpha: float = 0.1,
    gamma: float = 0.95,
    epsilon: float = 1.0,
    epsilon_min: float = 0.05,
    epsilon_decay: float = 0.985,
    max_steps: int = 100,
    seed: int = 123,
    out_dir: str | Path = "results",
    make_gif: bool = True,
) -> Dict[str, object]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    env = GridWorld(max_steps=max_steps)
    agent = QLearningAgent(
        n_states=env.n_states,
        n_actions=env.n_actions,
        alpha=alpha,
        gamma=gamma,
        epsilon=epsilon,
        epsilon_min=epsilon_min,
        epsilon_decay=epsilon_decay,
        seed=seed,
    )

    history: Dict[str, List[float]] = {
        "reward": [],
        "steps": [],
        "success": [],
        "epsilon": [],
        "td_error": [],
    }
    first_success_episode = None

    for episode in range(1, episodes + 1):
        state = env.reset()
        total_reward = 0.0
        steps = 0
        td_errors: List[float] = []
        reached = False

        while True:
            action = agent.select_action(state)
            next_state, reward, terminated, truncated, _info = env.step(action)
            td_error = agent.update(state, action, reward, next_state, terminated)
            total_reward += reward
            steps += 1
            td_errors.append(td_error)
            state = next_state
            if terminated:
                reached = True
            if terminated or truncated:
                break

        agent.decay_epsilon()
        history["reward"].append(float(total_reward))
        history["steps"].append(int(steps))
        history["success"].append(1.0 if reached else 0.0)
        history["epsilon"].append(float(agent.epsilon))
        history["td_error"].append(float(np.mean(td_errors)) if td_errors else 0.0)

        if reached and first_success_episode is None:
            first_success_episode = episode

    eval_result = run_greedy_episode(env, agent)
    shortest = env.shortest_path()

    last = min(100, episodes)
    success_rate_last = float(np.mean(history["success"][-last:]))
    steps_last_success = [
        s for s, ok in zip(history["steps"][-last:], history["success"][-last:]) if ok
    ]
    avg_steps_last = float(np.mean(steps_last_success)) if steps_last_success else None

    metrics: Dict[str, object] = {
        "algorithm": "Tabular Q-Learning",
        "episodes": episodes,
        "hyperparameters": {
            "alpha": alpha,
            "gamma": gamma,
            "epsilon_start": epsilon,
            "epsilon_min": epsilon_min,
            "epsilon_decay": epsilon_decay,
            "max_steps": max_steps,
            "seed": seed,
        },
        "environment": {
            "rows": env.rows,
            "cols": env.cols,
            "n_states": env.n_states,
            "n_actions": env.n_actions,
            "start": list(env.to_cell(int(env.start))),
            "goal": list(env.to_cell(int(env.goal))),
            "step_reward": env.step_reward,
            "wall_penalty": env.wall_penalty,
            "goal_reward": env.goal_reward,
        },
        "first_success_episode": first_success_episode,
        "success_rate_last_100": success_rate_last,
        "avg_steps_last_100_success": avg_steps_last,
        "greedy_eval": {
            "success": bool(eval_result["success"]),
            "steps": int(eval_result["steps"]),
            "total_reward": float(eval_result["total_reward"]),
            "path_cells": [list(env.to_cell(int(s))) for s in eval_result["path"]],
        },
        "shortest_path_length": max(0, len(shortest) - 1),
    }

    # Save Q-table and logs
    agent.save(out_dir / "q_table.npy")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    with (out_dir / "history.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["episode", "reward", "steps", "success", "epsilon", "mean_td_error"])
        for i in range(episodes):
            writer.writerow([
                i + 1,
                history["reward"][i],
                history["steps"][i],
                int(history["success"][i]),
                round(history["epsilon"][i], 6),
                round(history["td_error"][i], 6),
            ])
    with (out_dir / "policy.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["row", "col", "is_wall", "best_action", "action_name", "max_q"])
        for idx in range(env.n_states):
            r, c = env.to_cell(idx)
            if idx in env.walls:
                writer.writerow([r, c, 1, "", "", ""])
            else:
                action = int(np.argmax(agent.q_table[idx]))
                writer.writerow([
                    r, c, 0, action, env_action_name(action),
                    round(float(np.max(agent.q_table[idx])), 4),
                ])

    # Figures
    plot_learning_curve(history, out_dir / "learning_curve.png")
    plot_maze(env, out_dir / "maze_layout.png")
    plot_policy(env, agent.q_table, out_dir / "policy_grid.png")
    plot_path(env, eval_result["path"], out_dir / "learned_path.png")
    make_rl_loop_diagram(out_dir / "rl_loop.png")
    if make_gif:
        make_demo_gif(env, eval_result["path"], out_dir / "demo_agent.gif")

    print(f"Training selesai: {episodes} episode")
    print(f"Sukses pertama       : episode {first_success_episode}")
    print(f"Sukses 100 episode terakhir: {success_rate_last * 100:.1f}%")
    print(f"Evaluasi greedy      : sukses={eval_result['success']} "
          f"langkah={eval_result['steps']} (terpendek={metrics['shortest_path_length']}) "
          f"reward={eval_result['total_reward']:.2f}")
    print(f"Output               : {out_dir.resolve()}")
    return metrics


def env_action_name(action: int) -> str:
    from .env import ACTION_NAMES

    return ACTION_NAMES[int(action)]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Latih agent Q-Learning di labirin gridworld")
    parser.add_argument("--episodes", type=int, default=400)
    parser.add_argument("--alpha", type=float, default=0.1)
    parser.add_argument("--gamma", type=float, default=0.95)
    parser.add_argument("--epsilon", type=float, default=1.0)
    parser.add_argument("--epsilon-min", type=float, default=0.05)
    parser.add_argument("--epsilon-decay", type=float, default=0.985)
    parser.add_argument("--max-steps", type=int, default=100)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--out-dir", default="results")
    parser.add_argument("--no-gif", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    train(
        episodes=args.episodes,
        alpha=args.alpha,
        gamma=args.gamma,
        epsilon=args.epsilon,
        epsilon_min=args.epsilon_min,
        epsilon_decay=args.epsilon_decay,
        max_steps=args.max_steps,
        seed=args.seed,
        out_dir=args.out_dir,
        make_gif=not args.no_gif,
    )


if __name__ == "__main__":
    main()
