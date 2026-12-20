"""Map visualizations for the Q-Learning TurtleBot3 demo."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from .env import ACTIONS, ACTION_SYMBOLS
from .map_env import MapGridWorld, FREE, OCCUPIED, UNKNOWN

NAVY = "#0F172A"
SLATE = "#475569"
WHITE = "#FFFFFF"
CYAN = "#06B6D4"
TEAL = "#0E7490"
PURPLE = "#7C3AED"
AMBER = "#D97706"
GREEN = "#16A34A"
RED = "#DC2626"
PATH_COLORS = [CYAN, TEAL, AMBER, PURPLE, GREEN, RED]


def _occupancy_rgb(occ: np.ndarray) -> np.ndarray:
    rgb = np.empty(occ.shape + (3,), dtype=np.uint8)
    rgb[:] = (0xF1, 0xF5, 0xF9)
    rgb[occ == UNKNOWN] = (0xCB, 0xD5, 0xE1)
    rgb[occ == OCCUPIED] = (0x0F, 0x17, 0x2A)
    rgb[occ == FREE] = (0xF8, 0xFA, 0xFC)
    return rgb


def plot_map_route(
    env: MapGridWorld,
    legs: Sequence[Dict[str, object]],
    out_path: str | Path,
    title: str = "Rute Q-Learning pada peta turtlebot3_world",
) -> None:
    """Plot the occupancy map with all learned multi-goal paths."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    factor = env.downsample
    r_start = max(0, env.row0 - factor * 2)
    r_end = min(env.map_height, env.row0 + env.rows * factor + factor * 2)
    c_start = max(0, env.col0 - factor * 2)
    c_end = min(env.map_width, env.col0 + env.cols * factor + factor * 2)
    occ_crop = env.occupancy_full[r_start:r_end, c_start:c_end]
    rgb = _occupancy_rgb(occ_crop)

    res = env.map_resolution
    yaw = env.origin[2]
    cos_a, sin_a = np.cos(yaw), np.sin(yaw)
    # Extent assumes the map yaw is zero (true for turtlebot3_world).
    left = env.origin[0] + c_start * res
    right = env.origin[0] + c_end * res
    bottom = env.origin[1] + (env.map_height - r_end) * res
    top = env.origin[1] + (env.map_height - r_start) * res

    fig, ax = plt.subplots(figsize=(8.6, 8.2), dpi=160)
    fig.patch.set_facecolor(WHITE)
    ax.imshow(rgb, extent=[left, right, bottom, top], origin="upper",
              interpolation="nearest")
    ax.set_xlim(left, right)
    ax.set_ylim(bottom, top)
    ax.set_aspect("equal")
    ax.set_xlabel("x (m)", color=SLATE)
    ax.set_ylabel("y (m)", color=SLATE)
    ax.tick_params(colors=SLATE, labelsize=9)
    for spine in ax.spines.values():
        spine.set_color("#CBD5E1")

    # Light coarse-grid overlay
    for r in range(env.rows + 1):
        y = bottom + (env.rows - r) * env.coarse_resolution
        ax.axhline(y, color="#CBD5E1", linewidth=0.25, alpha=0.4)
    for c in range(env.cols + 1):
        x = left + (c - (env.col0 - c_start) / factor) * env.coarse_resolution
        ax.axvline(x, color="#CBD5E1", linewidth=0.25, alpha=0.4)

    legend_handles = []
    for i, leg in enumerate(legs):
        color = PATH_COLORS[i % len(PATH_COLORS)]
        points = leg["path_world"]
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        ax.plot(xs, ys, color=color, linewidth=3.2, solid_capstyle="round", zorder=3)
        ax.scatter(xs[::max(1, len(xs) // 8)], ys[::max(1, len(ys) // 8)],
                   color=WHITE, edgecolor=color, s=26, linewidth=1.2, zorder=4)
        gx, gy = leg["goal"][:2]
        ax.scatter([gx], [gy], color=color, edgecolor=WHITE, s=170, marker="o",
                   linewidth=1.8, zorder=5)
        ax.annotate(leg["name"], (gx, gy), xytext=(8, 8), textcoords="offset points",
                    color=color, fontsize=11, fontweight="bold", zorder=6)
        legend_handles.append(
            Patch(color=color, label=f"{leg['name']}: {leg['steps']} langkah "
                                     f"(BFS {leg['shortest_steps']})")
        )

    sx, sy = legs[0]["start"][:2]
    ax.scatter([sx], [sy], color=GREEN, edgecolor=WHITE, s=220, marker="s",
               linewidth=1.8, zorder=5)
    ax.annotate("START", (sx, sy), xytext=(10, -18), textcoords="offset points",
                color=GREEN, fontsize=10, fontweight="bold", zorder=6)
    legend_handles.insert(0, Patch(color=GREEN, label="START"))
    ax.legend(handles=legend_handles, loc="lower left", fontsize=9,
              frameon=True, facecolor=WHITE, edgecolor="#E2E8F0", framealpha=0.95)
    ax.set_title(title, color=NAVY, fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(out_path, dpi=160, facecolor=WHITE)
    plt.close(fig)


def plot_map_policy(
    env: MapGridWorld,
    q_table: np.ndarray,
    leg_name: str,
    start_state: int,
    goal_state: int,
    out_path: str | Path,
) -> None:
    """Heatmap of max Q + greedy action arrows on the coarse map grid."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    q = np.asarray(q_table, dtype=float)
    values = np.full((env.rows, env.cols), np.nan)
    for state in env.free_cells:
        r, c = env.state_to_cell(state)
        values[r, c] = float(np.max(q[state]))
    masked = np.ma.masked_invalid(values)

    fig, ax = plt.subplots(figsize=(8.6, 8.4), dpi=160)
    fig.patch.set_facecolor(WHITE)
    cmap = plt.get_cmap("YlGnBu").copy()
    cmap.set_bad(NAVY)
    im = ax.imshow(masked, cmap=cmap, interpolation="nearest")
    ax.set_xlim(-0.5, env.cols - 0.5)
    ax.set_ylim(env.rows - 0.5, -0.5)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xticks(np.arange(-0.5, env.cols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, env.rows, 1), minor=True)
    ax.grid(which="minor", color="#CBD5E1", linewidth=0.4)
    ax.tick_params(which="both", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)

    for state in env.free_cells:
        if state == goal_state:
            continue
        r, c = env.state_to_cell(state)
        action = int(np.argmax(q[state]))
        dr, dc = ACTIONS[action]
        ax.arrow(c, r, dc * 0.30, dr * 0.30, head_width=0.16,
                 head_length=0.16, length_includes_head=True,
                 color=NAVY, linewidth=1.1, alpha=0.85)

    sr, sc = env.state_to_cell(start_state)
    gr, gc = env.state_to_cell(goal_state)
    ax.text(sc, sr, "S", ha="center", va="center", color=GREEN,
            fontsize=12, fontweight="bold")
    ax.text(gc, gr, "G", ha="center", va="center", color=RED,
            fontsize=12, fontweight="bold")
    ax.set_title(
        f"Kebijakan Q-Learning untuk {leg_name} (panah = aksi terbaik, warna = max Q)",
        color=NAVY, fontsize=11.5, fontweight="bold", pad=12,
    )
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cbar.set_label("max Q(s, a)", color=SLATE)
    fig.tight_layout()
    fig.savefig(out_path, dpi=160, facecolor=WHITE)
    plt.close(fig)


def plot_map_learning_curves(
    histories: Dict[str, Dict[str, Sequence[float]]],
    out_path: str | Path,
) -> None:
    """2x2 learning curves for the four trained legs."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    names = list(histories.keys())
    n = len(names)
    cols = 2
    rows = max(1, (n + cols - 1) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(11.5, 3.4 * rows), dpi=160)
    fig.patch.set_facecolor(WHITE)
    if rows == 1 and cols == 1:
        axes = np.array([[axes]])
    elif rows == 1:
        axes = np.asarray(axes).reshape(1, cols)
    elif cols == 1:
        axes = np.asarray(axes).reshape(rows, 1)

    for idx, name in enumerate(names):
        ax = axes[idx // cols][idx % cols]
        h = histories[name]
        rewards = np.asarray(h["reward"], dtype=float)
        success = np.asarray(h["success"], dtype=float)
        episodes = np.arange(1, len(rewards) + 1)
        window = max(1, min(25, len(rewards) // 10 or 1))
        mov_reward = np.convolve(rewards, np.ones(window) / window, mode="valid")
        win_succ = max(1, min(50, len(success) // 4 or 1))
        mov_succ = np.convolve(success, np.ones(win_succ) / win_succ, mode="valid") * 100.0

        ax.plot(episodes, rewards, color="#94A3B8", alpha=0.28, linewidth=0.7)
        ax.plot(episodes[window - 1:], mov_reward, color=TEAL, linewidth=2.0,
                label="Reward (rata-rata)")
        ax.set_ylim(min(-50, float(np.percentile(rewards, 2)) * 1.1),
                    max(110, float(np.max(rewards)) * 1.05))
        ax.set_ylabel("Reward", color=NAVY, fontsize=9)
        ax.set_xlabel("Episode", color=NAVY, fontsize=9)
        ax.tick_params(colors=SLATE, labelsize=8)
        ax.grid(alpha=0.2)
        ax.set_facecolor("#F8FAFC")
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)

        ax2 = ax.twinx()
        ax2.plot(episodes[win_succ - 1:], mov_succ, color=CYAN, linewidth=1.8,
                 linestyle="--", label="Sukses (%)")
        ax2.set_ylim(-5, 105)
        ax2.set_ylabel("Sukses (%)", color=TEAL, fontsize=9)
        ax2.tick_params(colors=TEAL, labelsize=8)
        for spine in ("top", "left"):
            ax2.spines[spine].set_visible(False)

        ax.set_title(f"Leg {name} — {len(rewards)} episode",
                     color=NAVY, fontsize=11, fontweight="bold", loc="left")

    for idx in range(n, rows * cols):
        axes[idx // cols][idx % cols].axis("off")

    fig.suptitle("Kurva Belajar Q-Learning pada Peta TurtleBot3 World",
                 color=NAVY, fontsize=14, fontweight="bold", x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(out_path, dpi=160, facecolor=WHITE)
    plt.close(fig)
