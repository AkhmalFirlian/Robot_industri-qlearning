"""Train tabular Q-Learning on the TurtleBot3 occupancy map.

Each leg of the multi-goal mission (START -> P1 -> P2 -> P3 -> P4) gets its
own Q-table, trained on the coarse grid built from the same map used by the
A* project (``maps/turtlebot3_world.yaml``).
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path
from typing import Dict, List

import numpy as np

from .agent import QLearningAgent
from .env import ACTION_NAMES
from .map_env import MapGridWorld
from .visualize_map import (
    make_ros_architecture_diagram,
    plot_map_learning_curves,
    plot_map_policy,
    plot_map_route,
)


def load_waypoints(path: str | Path) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    with Path(path).expanduser().open(newline="") as stream:
        for row in csv.DictReader(stream):
            rows.append({
                "name": (row.get("name") or f"P{len(rows) + 1}").strip(),
                "x": float(row["x"]),
                "y": float(row["y"]),
                "yaw_rad": float(row.get("yaw_rad", 0.0) or 0.0),
            })
    if not rows:
        raise ValueError(f"Waypoint file kosong: {path}")
    return rows


def rollout_greedy(env: MapGridWorld, agent: QLearningAgent,
                   start_state: int, goal_state: int,
                   max_steps: int = 1000) -> Dict[str, object]:
    """Run greedy Q-policy from ``start_state`` to ``goal_state``."""
    env.start = int(start_state)
    env.goal = int(goal_state)
    state = env.reset(start=start_state)
    path: List[int] = [state]
    total_reward = 0.0
    success = state == goal_state
    for _ in range(max_steps):
        if success:
            break
        action = agent.greedy_action(state)
        next_state, reward, terminated, truncated, _info = env.step(action)
        total_reward += reward
        path.append(int(next_state))
        state = int(next_state)
        if terminated:
            success = True
            break
        if truncated:
            break
    return {
        "success": bool(success),
        "steps": max(0, len(path) - 1),
        "total_reward": float(total_reward),
        "path_cells": path,
    }


def train_leg(
    env: MapGridWorld,
    leg_name: str,
    start_xy: tuple[float, float],
    goal_xy: tuple[float, float],
    episodes: int,
    alpha: float,
    gamma: float,
    epsilon: float,
    epsilon_min: float,
    epsilon_decay: float,
    seed: int,
) -> tuple[QLearningAgent, Dict[str, object], Dict[str, List[float]]]:
    start_state = env.set_start_xy(*start_xy)
    goal_state = env.set_goal_xy(*goal_xy)
    env.start = start_state
    env.goal = goal_state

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
    first_success = None
    for episode in range(1, episodes + 1):
        state = env.reset(start=start_state)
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
            state = int(next_state)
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
        if reached and first_success is None:
            first_success = episode

    eval_result = rollout_greedy(env, agent, start_state, goal_state)
    shortest = env.shortest_path(start_state, goal_state)
    shortest_steps = max(0, len(shortest) - 1)
    last = min(100, episodes)
    success_rate_last = float(np.mean(history["success"][-last:]))
    steps_last = [
        s for s, ok in zip(history["steps"][-last:], history["success"][-last:]) if ok
    ]
    avg_steps_last = float(np.mean(steps_last)) if steps_last else None

    # World coordinates for the learned path (cell centres, exact start/goal ends).
    path_world = [[*env.state_to_world(s)] for s in eval_result["path_cells"]]
    if path_world:
        path_world[0] = [float(start_xy[0]), float(start_xy[1])]
        path_world[-1] = [float(goal_xy[0]), float(goal_xy[1])]

    metrics: Dict[str, object] = {
        "name": leg_name,
        "start": [float(start_xy[0]), float(start_xy[1])],
        "goal": [float(goal_xy[0]), float(goal_xy[1])],
        "start_cell": list(env.state_to_cell(start_state)),
        "goal_cell": list(env.state_to_cell(goal_state)),
        "start_state": int(start_state),
        "goal_state": int(goal_state),
        "episodes": episodes,
        "first_success_episode": first_success,
        "success_rate_last_100": success_rate_last,
        "avg_steps_last_100_success": avg_steps_last,
        "greedy_eval": {
            "success": bool(eval_result["success"]),
            "steps": int(eval_result["steps"]),
            "total_reward": float(eval_result["total_reward"]),
            "path_cells": eval_result["path_cells"],
            "path_world": path_world,
        },
        "shortest_steps": shortest_steps,
    }
    return agent, metrics, history


def train_map(
    map_yaml: str | Path = "maps/turtlebot3_world.yaml",
    waypoints_file: str | Path = "config/waypoints_demo.csv",
    start_xy: tuple[float, float] = (-2.0, -0.5),
    episodes: int = 1200,
    alpha: float = 0.1,
    gamma: float = 0.97,
    epsilon: float = 1.0,
    epsilon_min: float = 0.02,
    epsilon_decay: float = 0.992,
    max_steps: int = 300,
    seed: int = 42,
    downsample: int = 4,
    out_dir: str | Path = "results_map",
    package_data: str | Path | None = "ros2_ws/src/tb3_qlearning_nav/data/q_tables.npz",
) -> Dict[str, object]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    env = MapGridWorld(
        map_yaml,
        downsample=downsample,
        start_xy=start_xy,
        goal_xy=start_xy,
        max_steps=max_steps,
    )
    waypoints = load_waypoints(waypoints_file)

    legs: List[Dict[str, object]] = []
    histories: Dict[str, Dict[str, List[float]]] = {}
    q_tables: Dict[str, np.ndarray] = {}
    q_save: Dict[str, np.ndarray] = {}

    prev_xy = (float(start_xy[0]), float(start_xy[1]))
    for idx, wp in enumerate(waypoints, start=1):
        name = str(wp["name"])
        goal_xy = (float(wp["x"]), float(wp["y"]))
        agent, metrics, history = train_leg(
            env, name, prev_xy, goal_xy,
            episodes=episodes, alpha=alpha, gamma=gamma,
            epsilon=epsilon, epsilon_min=epsilon_min,
            epsilon_decay=epsilon_decay, seed=seed + idx,
        )
        q_tables[name] = agent.q_table
        q_save[f"q_{name}"] = agent.q_table.astype(np.float64)
        histories[name] = history
        legs.append({
            "name": name,
            "start": [prev_xy[0], prev_xy[1], 0.0],
            "goal": [goal_xy[0], goal_xy[1], float(wp.get("yaw_rad", 0.0))],
            "start_cell": metrics["start_cell"],
            "goal_cell": metrics["goal_cell"],
            "start_state": metrics["start_state"],
            "goal_state": metrics["goal_state"],
            "steps": metrics["greedy_eval"]["steps"],
            "shortest_steps": metrics["shortest_steps"],
            "path_world": metrics["greedy_eval"]["path_world"],
        })
        print(
            f"[{name}] sukses={metrics['greedy_eval']['success']} "
            f"langkah={metrics['greedy_eval']['steps']} "
            f"(BFS {metrics['shortest_steps']}) "
            f"sukses100={metrics['success_rate_last_100']*100:.0f}% "
            f"pertama=ep{metrics['first_success_episode']}"
        )
        prev_xy = goal_xy

    # Save Q-tables + map metadata for the ROS 2 navigator
    header = np.array([leg["name"] for leg in legs])
    npz_payload = {
        "rows": np.array(env.rows),
        "cols": np.array(env.cols),
        "n_states": np.array(env.n_states),
        "n_actions": np.array(env.n_actions),
        "free_mask": env.free_mask,
        "cell_x": env.cell_x,
        "cell_y": env.cell_y,
        "occupancy": env.occupancy_full.astype(np.int8),
        "map_resolution": np.array(env.map_resolution),
        "coarse_resolution": np.array(env.coarse_resolution),
        "origin": np.array(env.origin),
        "map_height": np.array(env.map_height),
        "map_width": np.array(env.map_width),
        "downsample": np.array(env.downsample),
        "row0": np.array(env.row0),
        "col0": np.array(env.col0),
        "leg_names": header,
        "leg_starts": np.array([leg["start"][:2] for leg in legs], dtype=float),
        "leg_goals": np.array([leg["goal"][:2] for leg in legs], dtype=float),
        "leg_yaws": np.array([leg["goal"][2] for leg in legs], dtype=float),
        "leg_start_states": np.array([leg["start_state"] for leg in legs], dtype=int),
        "leg_goal_states": np.array([leg["goal_state"] for leg in legs], dtype=int),
        **q_save,
    }
    npz_path = out_dir / "q_tables.npz"
    np.savez_compressed(npz_path, **npz_payload)

    metrics_doc: Dict[str, object] = {
        "algorithm": "Tabular Q-Learning (TurtleBot3 World map)",
        "map": env.metadata(),
        "hyperparameters": {
            "episodes_per_leg": episodes,
            "alpha": alpha,
            "gamma": gamma,
            "epsilon_start": epsilon,
            "epsilon_min": epsilon_min,
            "epsilon_decay": epsilon_decay,
            "max_steps": max_steps,
            "seed_base": seed,
        },
        "waypoints_file": str(waypoints_file),
        "legs": legs,
        "leg_metrics": [
            {
                "name": leg["name"],
                "start": leg["start"],
                "goal": leg["goal"],
                "steps": leg["steps"],
                "shortest_steps": leg["shortest_steps"],
                "start_cell": leg["start_cell"],
                "goal_cell": leg["goal_cell"],
            }
            for leg in legs
        ],
    }
    (out_dir / "metrics.json").write_text(json.dumps(metrics_doc, indent=2), encoding="utf-8")

    # Per-episode log
    with (out_dir / "history.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["leg", "episode", "reward", "steps", "success", "epsilon", "mean_td_error"])
        for name, h in histories.items():
            for i in range(len(h["reward"])):
                writer.writerow([
                    name, i + 1, h["reward"][i], h["steps"][i],
                    int(h["success"][i]), round(h["epsilon"][i], 6),
                    round(h["td_error"][i], 6),
                ])

    # Figures
    plot_map_route(env, legs, out_dir / "map_route.png")
    plot_map_learning_curves(histories, out_dir / "map_learning_curves.png")
    make_ros_architecture_diagram(out_dir / "ros_architecture.png")
    for leg in legs:
        name = str(leg["name"])
        plot_map_policy(
            env, q_tables[name], name,
            int(leg["start_state"]), int(leg["goal_state"]),
            out_dir / f"map_policy_{name}.png",
        )
    if legs:
        shutil.copy2(out_dir / f"map_policy_{legs[0]['name']}.png",
                     out_dir / "map_policy.png")

    if package_data:
        package_data = Path(package_data)
        package_data.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(npz_path, package_data)
        print(f"Data Q-table untuk ROS disalin ke: {package_data}")

    print(f"Peta: {env.rows}×{env.cols} coarse grid "
          f"({len(env.free_cells)} sel bebas, resolusi {env.coarse_resolution:.2f} m)")
    print(f"Output: {out_dir.resolve()}")
    return metrics_doc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Latih Q-Learning pada peta turtlebot3_world yang dipakai proyek A*")
    parser.add_argument("--map", default="maps/turtlebot3_world.yaml")
    parser.add_argument("--waypoints", default="config/waypoints_demo.csv")
    parser.add_argument("--start-x", type=float, default=-2.0)
    parser.add_argument("--start-y", type=float, default=-0.5)
    parser.add_argument("--episodes", type=int, default=1200)
    parser.add_argument("--alpha", type=float, default=0.1)
    parser.add_argument("--gamma", type=float, default=0.97)
    parser.add_argument("--epsilon", type=float, default=1.0)
    parser.add_argument("--epsilon-min", type=float, default=0.02)
    parser.add_argument("--epsilon-decay", type=float, default=0.992)
    parser.add_argument("--max-steps", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--downsample", type=int, default=4)
    parser.add_argument("--out-dir", default="results_map")
    parser.add_argument(
        "--package-data",
        default="ros2_ws/src/tb3_qlearning_nav/data/q_tables.npz",
    )
    parser.add_argument("--no-package-copy", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    train_map(
        map_yaml=args.map,
        waypoints_file=args.waypoints,
        start_xy=(args.start_x, args.start_y),
        episodes=args.episodes,
        alpha=args.alpha,
        gamma=args.gamma,
        epsilon=args.epsilon,
        epsilon_min=args.epsilon_min,
        epsilon_decay=args.epsilon_decay,
        max_steps=args.max_steps,
        seed=args.seed,
        downsample=args.downsample,
        out_dir=args.out_dir,
        package_data=None if args.no_package_copy else args.package_data,
    )


if __name__ == "__main__":
    main()
