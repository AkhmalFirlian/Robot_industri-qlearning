"""Tests for the occupancy-map Q-Learning environment."""

from pathlib import Path

import numpy as np

from qlearning.map_env import MapGridWorld

MAP_YAML = Path(__file__).resolve().parents[1] / "maps" / "turtlebot3_world.yaml"


def test_map_grid_shape_and_endpoints():
    env = MapGridWorld(MAP_YAML, start_xy=(-2.0, -0.5), goal_xy=(2.0, 0.5))
    assert (env.rows, env.cols) == (24, 26)
    assert env.coarse_resolution == 0.2
    assert len(env.free_cells) == 300
    assert env.start == 14 * env.cols + 3
    assert env.goal == 9 * env.cols + 23
    assert env.is_free(env.start) and env.is_free(env.goal)


def test_world_cell_roundtrip():
    env = MapGridWorld(MAP_YAML)
    x, y = env.state_to_world(env.start)
    assert env.world_to_state(x, y) == env.start
    gx, gy = env.state_to_world(env.goal)
    assert env.world_to_state(gx, gy) == env.goal
    assert abs(x - (-2.0)) < 0.25
    assert abs(y - (-0.5)) < 0.25


def test_map_shortest_path_is_valid_and_25_steps():
    env = MapGridWorld(MAP_YAML)
    path = env.shortest_path()
    assert len(path) - 1 == 25
    assert path[0] == env.start and path[-1] == env.goal
    for a, b in zip(path, path[1:]):
        assert b in env.neighbors(a)
        assert env.is_free(b)
        r, c = env.state_to_cell(a)
        nr, nc = env.state_to_cell(b)
        assert abs(r - nr) + abs(c - nc) == 1


def test_step_into_wall_stays_and_penalizes():
    env = MapGridWorld(MAP_YAML)
    # Find a free state that has a blocked/out-of-bounds neighbour.
    wall_state = None
    wall_action = None
    for state in env.free_cells:
        r, c = env.state_to_cell(state)
        for action, (dr, dc) in enumerate(((-1, 0), (1, 0), (0, -1), (0, 1))):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < env.rows and 0 <= nc < env.cols) or not env.free_mask[nr, nc]:
                wall_state, wall_action = state, action
                break
        if wall_state is not None:
            break
    assert wall_state is not None
    env.reset(start=wall_state)
    next_state, reward, terminated, truncated, info = env.step(wall_action)
    assert next_state == wall_state
    assert reward == env.wall_penalty
    assert info["hit_wall"] is True
    assert not terminated and not truncated


def test_goal_step_terminates():
    env = MapGridWorld(MAP_YAML)
    neighbor = next(s for s in env.neighbors(env.goal))
    r, c = env.state_to_cell(neighbor)
    gr, gc = env.state_to_cell(env.goal)
    action = 0 if gr < r else 1 if gr > r else 2 if gc < c else 3
    env.reset(start=neighbor)
    next_state, reward, terminated, truncated, _ = env.step(action)
    assert next_state == env.goal
    assert reward == env.goal_reward
    assert terminated is True
    assert truncated is False


def test_trained_q_tables_on_map_are_optimal():
    import json

    root = Path(__file__).resolve().parents[1]
    metrics = json.loads((root / "results_map" / "metrics.json").read_text())
    assert len(metrics["legs"]) == 4
    for leg in metrics["legs"]:
        assert leg["steps"] == leg["shortest_steps"]
        assert Path(root / "results_map" / f"map_policy_{leg['name']}.png").exists()
