"""Unit tests for the GridWorld environment."""

from qlearning.env import ACTIONS, GridWorld


def test_environment_dimensions_and_endpoints():
    env = GridWorld()
    assert (env.rows, env.cols) == (8, 8)
    assert env.n_states == 64
    assert env.n_actions == 4
    assert env.start == env.to_index((0, 0))
    assert env.goal == env.to_index((7, 7))
    assert env.to_cell(env.goal) == (7, 7)
    assert len(env.walls) > 0


def test_reset_returns_start():
    env = GridWorld()
    state = env.reset()
    assert state == env.start


def test_hitting_wall_stays_and_gives_penalty():
    env = GridWorld()
    env.reset()
    # (0, 0) action 0 = up -> keluar grid
    next_state, reward, terminated, truncated, info = env.step(0)
    assert next_state == env.start
    assert reward == env.wall_penalty
    assert info["hit_wall"] is True
    assert not terminated and not truncated


def test_valid_move_changes_state():
    env = GridWorld()
    start = env.reset()
    next_state, reward, terminated, truncated, info = env.step(1)  # down
    assert next_state == env.to_index((1, 0))
    assert next_state != start
    assert reward == env.step_reward
    assert info["hit_wall"] is False
    assert not terminated


def test_reaching_goal_terminates_episode():
    env = GridWorld()
    env.reset()
    # Letakkan agen di tetangga kiri goal (7, 6), lalu action 3 = kanan.
    env._state = env.to_index((7, 6))
    next_state, reward, terminated, truncated, _info = env.step(3)
    assert next_state == env.goal
    assert reward == env.goal_reward
    assert terminated is True
    assert truncated is False


def test_truncation_at_max_steps():
    env = GridWorld(max_steps=3)
    env.reset()
    for step in range(3):
        _ns, _r, terminated, truncated, info = env.step(0)  # selalu nabrak
        assert info["steps"] == step + 1
        if step < 2:
            assert not truncated
        else:
            assert truncated is True
            assert terminated is False


def test_shortest_path_is_valid_and_optimal():
    env = GridWorld()
    path = env.shortest_path()
    assert len(path) - 1 == 14
    assert path[0] == env.start
    assert path[-1] == env.goal
    for a, b in zip(path, path[1:]):
        assert b in env.neighbors(a)
        assert b not in env.walls


def test_step_after_done_raises():
    env = GridWorld()
    env.reset()
    env._state = env.to_index((7, 6))
    env.step(3)
    try:
        env.step(0)
    except RuntimeError:
        pass
    else:
        raise AssertionError("step() setelah episode selesai harus error")
