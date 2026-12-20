"""Visualization helpers for the Q-Learning gridworld demo."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont

from .env import ACTIONS, ACTION_SYMBOLS, GridWorld

NAVY = "#0F172A"
SLATE = "#475569"
TEAL = "#0E7490"
CYAN = "#06B6D4"
LIGHT = "#F1F5F9"
WHITE = "#FFFFFF"
GREEN = "#22C55E"
RED = "#EF4444"
YELLOW = "#FACC15"


def _styled_axes(ax: plt.Axes, env: GridWorld) -> None:
    ax.set_xlim(-0.5, env.cols - 0.5)
    ax.set_ylim(env.rows - 0.5, -0.5)
    ax.set_xticks(range(env.cols))
    ax.set_yticks(range(env.rows))
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.set_xticks(np.arange(-0.5, env.cols, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, env.rows, 1), minor=True)
    ax.grid(which="minor", color="#CBD5E1", linewidth=0.8)
    ax.tick_params(which="both", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)


def plot_learning_curve(history: Dict[str, List[float]], out_path: str | Path) -> None:
    """Plot reward and success rate during training."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rewards = np.asarray(history["reward"], dtype=float)
    success = np.asarray(history["success"], dtype=float)
    episodes = np.arange(1, len(rewards) + 1)

    window = max(1, min(25, len(rewards) // 10 or 1))
    mov_reward = np.convolve(rewards, np.ones(window) / window, mode="valid")
    win_succ = max(1, min(50, len(success) // 4 or 1))
    mov_success = np.convolve(success, np.ones(win_succ) / win_succ, mode="valid") * 100.0

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(9.5, 6.0), sharex=True, gridspec_kw={"height_ratios": [1.35, 1]}
    )
    fig.patch.set_facecolor(WHITE)

    ax1.plot(episodes, rewards, color="#94A3B8", alpha=0.35, linewidth=0.8,
             label="Reward per episode")
    ax1.plot(episodes[window - 1:], mov_reward, color=TEAL, linewidth=2.4,
             label=f"Rata-rata bergerak ({window} episode)")
    ax1.set_ylabel("Total reward", color=NAVY)
    ax1.set_title("Kurva Belajar Q-Learning", color=NAVY, fontsize=15, fontweight="bold",
                  loc="left", pad=10)
    ax1.legend(loc="lower right", frameon=False, fontsize=9)
    ax1.grid(alpha=0.25)

    ax2.plot(episodes[win_succ - 1:], mov_success, color=CYAN, linewidth=2.4,
             label=f"Tingkat sukses ({win_succ} episode, %)")
    ax2.fill_between(episodes[win_succ - 1:], 0, mov_success, color=CYAN, alpha=0.12)
    ax2.set_ylim(-5, 105)
    ax2.set_xlabel("Episode", color=NAVY)
    ax2.set_ylabel("Sukses (%)", color=NAVY)
    ax2.legend(loc="lower right", frameon=False, fontsize=9)
    ax2.grid(alpha=0.25)

    for ax in (ax1, ax2):
        ax.set_facecolor("#F8FAFC")
        ax.tick_params(colors=SLATE)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)

    fig.tight_layout()
    fig.savefig(out_path, dpi=160, facecolor=WHITE)
    plt.close(fig)


def plot_maze(env: GridWorld, out_path: str | Path) -> None:
    """Draw the maze layout with S and G labels."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # 0=free, 1=wall, 2=start, 3=goal
    grid = np.zeros((env.rows, env.cols), dtype=int)
    for idx in env.walls:
        r, c = env.to_cell(idx)
        grid[r, c] = 1
    if env.start is not None:
        r, c = env.to_cell(env.start)
        grid[r, c] = 2
    if env.goal is not None:
        r, c = env.to_cell(env.goal)
        grid[r, c] = 3

    cmap = ListedColormap(["#E2E8F0", NAVY, GREEN, RED])
    fig, ax = plt.subplots(figsize=(6.4, 6.0), dpi=160)
    fig.patch.set_facecolor(WHITE)
    ax.imshow(grid, cmap=cmap, vmin=0, vmax=3)
    _styled_axes(ax, env)

    s_r, s_c = env.to_cell(int(env.start))
    g_r, g_c = env.to_cell(int(env.goal))
    ax.text(s_c, s_r, "S", ha="center", va="center", color=WHITE, fontsize=16,
            fontweight="bold")
    ax.text(g_c, g_r, "G", ha="center", va="center", color=WHITE, fontsize=16,
            fontweight="bold")
    ax.set_title("Labirin 8×8: state = sel, aksi = atas/bawah/kiri/kanan",
                 color=NAVY, fontsize=12, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(out_path, dpi=160, facecolor=WHITE)
    plt.close(fig)


def plot_policy(env: GridWorld, q_table: np.ndarray, out_path: str | Path) -> None:
    """Heatmap of max Q(s, a) with the greedy action arrow in each cell."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    q = np.asarray(q_table, dtype=float)
    values = np.full((env.rows, env.cols), np.nan)
    for idx in env.free_cells:
        r, c = env.to_cell(idx)
        values[r, c] = np.max(q[idx])
    masked = np.ma.masked_invalid(values)

    fig, ax = plt.subplots(figsize=(7.0, 6.6), dpi=160)
    fig.patch.set_facecolor(WHITE)
    cmap = plt.get_cmap("YlGnBu").copy()
    cmap.set_bad(NAVY)
    im = ax.imshow(masked, cmap=cmap)
    _styled_axes(ax, env)

    for idx in env.free_cells:
        if idx == env.goal:
            continue
        r, c = env.to_cell(idx)
        action = int(np.argmax(q[idx]))
        dr, dc = ACTIONS[action]
        ax.arrow(c, r, dc * 0.30, dr * 0.30, head_width=0.13,
                 head_length=0.13, length_includes_head=True,
                 color=NAVY, linewidth=1.2, alpha=0.85)

    s_r, s_c = env.to_cell(int(env.start))
    g_r, g_c = env.to_cell(int(env.goal))
    ax.text(s_c, s_r, "S", ha="center", va="center", color=WHITE, fontsize=14,
            fontweight="bold")
    ax.text(g_c, g_r, "G", ha="center", va="center", color=WHITE, fontsize=14,
            fontweight="bold")
    ax.set_title("Kebijakan hasil belajar (panah = aksi terbaik, warna = nilai Q)",
                 color=NAVY, fontsize=11, fontweight="bold", pad=12)
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cbar.set_label("max Q(s, a)", color=SLATE)
    fig.tight_layout()
    fig.savefig(out_path, dpi=160, facecolor=WHITE)
    plt.close(fig)


def plot_path(env: GridWorld, path: Sequence[int], out_path: str | Path) -> None:
    """Draw the maze and the path followed by the greedy policy."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    grid = np.zeros((env.rows, env.cols), dtype=int)
    for idx in env.walls:
        r, c = env.to_cell(idx)
        grid[r, c] = 1
    path_cells = [env.to_cell(idx) for idx in path]
    for r, c in path_cells:
        grid[r, c] = 2
    if env.start is not None:
        r, c = env.to_cell(env.start)
        grid[r, c] = 3
    if env.goal is not None:
        r, c = env.to_cell(env.goal)
        grid[r, c] = 4

    cmap = ListedColormap(["#E2E8F0", NAVY, "#A5F3FC", GREEN, RED])
    fig, ax = plt.subplots(figsize=(6.8, 6.4), dpi=160)
    fig.patch.set_facecolor(WHITE)
    ax.imshow(grid, cmap=cmap, vmin=0, vmax=4)
    _styled_axes(ax, env)

    if len(path_cells) >= 1:
        ys = [p[0] for p in path_cells]
        xs = [p[1] for p in path_cells]
        ax.plot(xs, ys, color=TEAL, linewidth=3.0, alpha=0.9)
        ax.scatter(xs, ys, color=WHITE, edgecolor=TEAL, s=55, zorder=4)
        for step, (r, c) in enumerate(path_cells):
            if len(path_cells) <= 22 or step % 2 == 0:
                ax.text(c, r, str(step), ha="center", va="center",
                        color=NAVY, fontsize=6.5, fontweight="bold", zorder=5)

    s_r, s_c = env.to_cell(int(env.start))
    g_r, g_c = env.to_cell(int(env.goal))
    ax.text(s_c, s_r, "S", ha="center", va="center", color=WHITE, fontsize=12,
            fontweight="bold", zorder=6)
    ax.text(g_c, g_r, "G", ha="center", va="center", color=WHITE, fontsize=12,
            fontweight="bold", zorder=6)
    ax.set_title(f"Jalur terbaik yang dipelajari ({max(0, len(path) - 1)} langkah)",
                 color=NAVY, fontsize=12, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(out_path, dpi=160, facecolor=WHITE)
    plt.close(fig)


def make_demo_gif(env: GridWorld, path: Sequence[int], out_path: str | Path) -> None:
    """Animate the agent following its learned path."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cell = 64
    margin = 24
    header = 52
    width = env.cols * cell + 2 * margin
    height = env.rows * cell + 2 * margin + header

    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except Exception:
        font_big = ImageFont.load_default()
        font_small = ImageFont.load_default()

    def base_frame(step: int) -> Image.Image:
        img = Image.new("RGB", (width, height), "#F8FAFC")
        draw = ImageDraw.Draw(img)
        draw.text((margin, 14), "Q-Learning: agen mengikuti jalur hasil belajar",
                  fill=NAVY, font=font_big)
        draw.text((margin, header - 6), f"Langkah {step}/{max(0, len(path) - 1)}",
                  fill=SLATE, font=font_small)
        for r in range(env.rows):
            for c in range(env.cols):
                idx = env.to_index((r, c))
                x0 = margin + c * cell
                y0 = header + margin + r * cell
                if idx in env.walls:
                    fill = NAVY
                elif idx == env.start:
                    fill = "#BBF7D0"
                elif idx == env.goal:
                    fill = "#FECACA"
                else:
                    fill = "#E2E8F0"
                draw.rectangle([x0, y0, x0 + cell, y0 + cell], fill=fill, outline="#CBD5E1")
        s_r, s_c = env.to_cell(int(env.start))
        g_r, g_c = env.to_cell(int(env.goal))
        draw.text((margin + s_c * cell + cell // 2, header + margin + s_r * cell + cell // 2),
                  "S", fill="#166534", font=font_big, anchor="mm")
        draw.text((margin + g_c * cell + cell // 2, header + margin + g_r * cell + cell // 2),
                  "G", fill="#991B1B", font=font_big, anchor="mm")
        return img

    frames: List[Image.Image] = []
    trail: List[tuple[int, int]] = []
    for step, idx in enumerate(path):
        r, c = env.to_cell(idx)
        trail.append((r, c))
        img = base_frame(step)
        draw = ImageDraw.Draw(img)
        if len(trail) > 1:
            pts = [
                (margin + tc * cell + cell // 2, header + margin + tr * cell + cell // 2)
                for tr, tc in trail
            ]
            draw.line(pts, fill=TEAL, width=5, joint="curve")
        for tr, tc in trail[:-1]:
            x = margin + tc * cell + cell // 2
            y = header + margin + tr * cell + cell // 2
            draw.ellipse([x - 5, y - 5, x + 5, y + 5], fill=TEAL)
        # current agent
        x = margin + c * cell + cell // 2
        y = header + margin + r * cell + cell // 2
        draw.ellipse([x - 15, y - 15, x + 15, y + 15], fill=CYAN, outline=WHITE, width=3)
        frames.append(img)
        if step == len(path) - 1:
            frames.extend([img.copy() for _ in range(8)])
        elif step == 0:
            frames.extend([img.copy() for _ in range(3)])

    if not frames:
        frames = [base_frame(0)]
    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=420, loop=0, optimize=False)


def make_rl_loop_diagram(out_path: str | Path) -> None:
    """Agent-environment interaction diagram for the presentation."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(10, 4.0), dpi=160)
    fig.patch.set_facecolor(WHITE)
    ax.set_xlim(0, 10)
    ax.set_ylim(0.5, 4.8)
    ax.axis("off")

    agent = FancyBboxPatch((0.9, 2.5), 2.7, 1.3,
                           boxstyle="round,pad=0.12,rounding_size=0.15",
                           linewidth=0, facecolor=NAVY)
    envbox = FancyBboxPatch((6.4, 2.5), 2.7, 1.3,
                            boxstyle="round,pad=0.12,rounding_size=0.15",
                            linewidth=0, facecolor="#0E7490")
    ax.add_patch(agent)
    ax.add_patch(envbox)
    ax.text(2.25, 3.15, "AGENT", ha="center", va="center", color=WHITE,
            fontsize=17, fontweight="bold")
    ax.text(7.75, 3.15, "ENVIRONMENT", ha="center", va="center", color=WHITE,
            fontsize=13.5, fontweight="bold")

    # action arrow (top)
    ax.add_patch(FancyArrowPatch((3.75, 3.45), (6.25, 3.45),
                                 arrowstyle="-|>", mutation_scale=22,
                                 linewidth=2.5, color=TEAL))
    ax.text(5.0, 3.82, "aksi  $a_t$", ha="center", va="center", color=TEAL,
            fontsize=15, fontweight="bold")

    # state + reward arrow (bottom)
    ax.add_patch(FancyArrowPatch((6.25, 2.85), (3.75, 2.85),
                                 arrowstyle="-|>", mutation_scale=22,
                                 linewidth=2.5, color="#7C3AED"))
    ax.text(5.0, 2.18, "state baru  $s_{t+1}$  +  reward  $r_{t+1}$",
            ha="center", va="center", color="#5B21B6", fontsize=14, fontweight="bold")

    ax.text(5.0, 1.25,
            "Agent belajar dari pengalaman: memperbaiki nilai Q(s, a) setiap langkah",
            ha="center", va="center", color=SLATE, fontsize=13)

    fig.tight_layout(pad=0.2)
    fig.savefig(out_path, dpi=160, facecolor=WHITE)
    plt.close(fig)
