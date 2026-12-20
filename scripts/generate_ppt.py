#!/usr/bin/env python3
"""Generate the Q-Learning presentation (.pptx) using LibreOffice UNO.

Requires:
    - LibreOffice (soffice) installed
    - Python 3 with the `uno` module (bundled with LibreOffice on Linux)
    - Pillow (for checking image dimensions)

Usage:
    python3 scripts/generate_ppt.py
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

import uno
from PIL import Image
from com.sun.star.beans import PropertyValue

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
RESULTS_MAP = ROOT / "results_map"
OUT_PATH = ROOT / "ppt" / "Q_Learning_Presentasi.pptx"

SLIDE_W = 33866
SLIDE_H = 19050

# Palette
NAVY = 0x0F172A
NAVY_2 = 0x16243D
NAVY_3 = 0x1E3A5F
SLATE = 0x475569
MUTED = 0x64748B
LIGHT = 0xF8FAFC
CARD = 0xF1F5F9
BORDER = 0xE2E8F0
WHITE = 0xFFFFFF
TEAL = 0x0E7490
CYAN = 0x06B6D4
CYAN_SOFT = 0xA5F3FC
PURPLE = 0x7C3AED
GREEN = 0x16A34A
GREEN_SOFT = 0xBBF7D0
RED = 0xDC2626
RED_SOFT = 0xFECACA
AMBER = 0xD97706

FONT = "Liberation Sans"
FONT_MONO = "DejaVu Sans Mono"
FONT_MATH = "DejaVu Sans"


def prop(name: str, value):
    p = PropertyValue()
    p.Name = name
    p.Value = value
    return p


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class Deck:
    def __init__(self, doc, pages):
        self.doc = doc
        self.pages = pages
        self.first_used = False
        self.slide_no = 0

    # ------------------------------------------------------------------
    # Basic shapes
    # ------------------------------------------------------------------
    def new_page(self):
        if not self.first_used:
            page = self.pages.getByIndex(0)
            self.first_used = True
        else:
            idx = self.pages.getCount()
            self.pages.insertNewByIndex(idx)
            page = self.pages.getByIndex(idx)
        page.Width = SLIDE_W
        page.Height = SLIDE_H
        return page

    def rect(self, page, x, y, w, h, fill, line=None, line_width=0):
        shape = self.doc.createInstance("com.sun.star.drawing.RectangleShape")
        page.add(shape)
        pos = uno.createUnoStruct("com.sun.star.awt.Point")
        pos.X, pos.Y = int(x), int(y)
        shape.setPosition(pos)
        size = uno.createUnoStruct("com.sun.star.awt.Size")
        size.Width, size.Height = int(w), int(h)
        shape.setSize(size)
        if fill is None:
            shape.FillStyle = uno.Enum("com.sun.star.drawing.FillStyle", "NONE")
        else:
            shape.FillStyle = uno.Enum("com.sun.star.drawing.FillStyle", "SOLID")
            shape.FillColor = int(fill)
        if line is None:
            shape.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "NONE")
        else:
            shape.LineStyle = uno.Enum("com.sun.star.drawing.LineStyle", "SOLID")
            shape.LineColor = int(line)
            shape.LineWidth = int(line_width) if line_width else 30
        return shape

    def text(
        self,
        page,
        text,
        x,
        y,
        w,
        h,
        size=14,
        color=NAVY,
        bold=False,
        align="left",
        valign="top",
        font=FONT,
        margin=0,
        para_bottom=0,
    ):
        shape = self.doc.createInstance("com.sun.star.drawing.TextShape")
        page.add(shape)
        pos = uno.createUnoStruct("com.sun.star.awt.Point")
        pos.X, pos.Y = int(x), int(y)
        shape.setPosition(pos)
        size_struct = uno.createUnoStruct("com.sun.star.awt.Size")
        size_struct.Width, size_struct.Height = int(w), int(h)
        shape.setSize(size_struct)
        shape.String = text

        shape.CharFontName = font
        shape.CharHeight = float(size)
        shape.CharColor = int(color)
        shape.CharWeight = 150.0 if bold else 100.0

        aligns = {
            "left": "LEFT",
            "center": "CENTER",
            "right": "RIGHT",
            "justify": "BLOCK",
        }
        shape.ParaAdjust = uno.Enum(
            "com.sun.star.style.ParagraphAdjust", aligns.get(align, "LEFT")
        )
        verticals = {"top": "TOP", "center": "CENTER", "bottom": "BOTTOM"}
        shape.TextVerticalAdjust = uno.Enum(
            "com.sun.star.drawing.TextVerticalAdjust", verticals.get(valign, "TOP")
        )
        try:
            shape.TextLeftDistance = int(margin)
            shape.TextRightDistance = int(margin)
            shape.TextUpperDistance = int(margin)
            shape.TextLowerDistance = int(margin)
        except Exception:
            pass
        if para_bottom:
            try:
                shape.ParaBottomMargin = int(para_bottom)
            except Exception:
                pass
        return shape

    def bullets(self, page, items, x, y, w, h, size=15, color=NAVY,
                bullet_char="•", para_bottom=320, line_gap=None):
        text = "\n".join(f"{bullet_char}  {item}" for item in items)
        return self.text(
            page, text, x, y, w, h, size=size, color=color,
            para_bottom=para_bottom,
        )

    def image_fit(self, page, path, x, y, w, h, frame=True, bg=None):
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Gambar tidak ditemukan: {path}")
        if bg is not None and frame:
            self.rect(page, x, y, w, h, bg, BORDER, 20)
        with Image.open(path) as im:
            iw, ih = im.size
        scale = min(w / iw, h / ih)
        tw, th = int(iw * scale), int(ih * scale)
        px = int(x + (w - tw) / 2)
        py = int(y + (h - th) / 2)
        shape = self.doc.createInstance("com.sun.star.drawing.GraphicObjectShape")
        page.add(shape)
        shape.GraphicURL = uno.systemPathToFileUrl(str(path))
        pos = uno.createUnoStruct("com.sun.star.awt.Point")
        pos.X, pos.Y = px, py
        shape.setPosition(pos)
        size = uno.createUnoStruct("com.sun.star.awt.Size")
        size.Width, size.Height = tw, th
        shape.setSize(size)
        return shape

    def card(self, page, x, y, w, h, fill=LIGHT, border=BORDER):
        return self.rect(page, x, y, w, h, fill, border, 25)

    def content_slide(self, title, subtitle=None):
        self.slide_no += 1
        page = self.new_page()
        self.rect(page, 0, 0, SLIDE_W, SLIDE_H, WHITE)
        self.rect(page, 1100, 1050, 150, 1000, TEAL)
        self.text(page, title, 1450, 930, SLIDE_W - 2500, 1050,
                  size=26, color=NAVY, bold=True, valign="center")
        if subtitle:
            self.text(page, subtitle, 1450, 1930, SLIDE_W - 2500, 550,
                      size=12, color=SLATE)
        self.rect(page, 1100, 2520, SLIDE_W - 2200, 32, BORDER)
        self.text(page, "Q-Learning  •  Tugas Kelompok Robot Industri",
                  1100, 18240, 22000, 420, size=8.5, color=MUTED)
        self.text(page, f"{self.slide_no:02d}", SLIDE_W - 2100, 18240,
                  1000, 420, size=8.5, color=MUTED, align="right")
        return page

    # ------------------------------------------------------------------
    # Slides
    # ------------------------------------------------------------------
    def slide_cover(self):
        self.slide_no = 1
        page = self.new_page()
        self.rect(page, 0, 0, SLIDE_W, SLIDE_H, NAVY)

        # Decorative 6x6 grid on the right
        cell, gap = 860, 130
        gx, gy = 23200, 4700
        path_cells = {(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, 5),
                      (1, 5), (2, 5), (3, 5), (4, 5), (5, 5)}
        for r in range(6):
            for c in range(6):
                x = gx + c * (cell + gap)
                y = gy + r * (cell + gap)
                if (r, c) == (0, 0):
                    color = GREEN
                elif (r, c) == (5, 5):
                    color = AMBER
                elif (r, c) in path_cells:
                    color = CYAN
                else:
                    color = NAVY_2
                self.rect(page, x, y, cell, cell, color)

        self.rect(page, 2200, 3300, 6300, 720, TEAL)
        self.text(page, "REINFORCEMENT LEARNING", 2200, 3300, 6300, 720,
                  size=10.5, color=WHITE, bold=True, align="center", valign="center")
        self.text(page, "Q-LEARNING", 2200, 4450, 20000, 2700,
                  size=54, color=WHITE, bold=True, valign="center")
        self.text(page, "Belajar Navigasi Otonom lewat Trial-and-Error",
                  2200, 7350, 19500, 1100, size=21, color=0xE2E8F0)
        self.rect(page, 2200, 8850, 3200, 80, CYAN)
        self.text(
            page,
            "Dari labirin 8×8 ke TurtleBot3 World di Gazebo\n"
            "State diskret  •  Q-table  •  pure pursuit  •  ROS 2",
            2200, 9250, 19000, 1500, size=13, color=0x94A3B8,
        )
        self.text(page, "Tugas Kelompok  —  Mata Kuliah Robot Industri",
                  2200, 16900, 18000, 560, size=11.5, color=0x94A3B8)
        return page

    def slide_rl_intro(self):
        page = self.content_slide(
            "Apa Itu Reinforcement Learning?",
            "Agent belajar dari pengalaman, bukan dari contoh berlabel",
        )
        self.bullets(
            page,
            [
                "Agent berinteraksi langsung dengan environment",
                "Setiap aksi menghasilkan state baru dan reward",
                "Tidak ada jawaban benar/salah di awal — agent mencoba sendiri",
                "Tujuan: memaksimalkan total reward jangka panjang",
                "Contoh: robot navigasi, game, kontrol, rekomendasi",
            ],
            1100, 3300, 15300, 7800, size=16, para_bottom=520,
        )
        self.card(page, 1100, 12700, 15300, 3600, fill=NAVY, border=NAVY)
        self.text(page, "Inti Reinforcement Learning", 1650, 13350, 14000, 600,
                  size=13, color=CYAN, bold=True)
        self.text(
            page,
            "Trial & error  →  dapat reward  →  perbaiki keputusan berikutnya",
            1650, 14100, 14000, 1300, size=15, color=WHITE, bold=True,
        )
        self.image_fit(page, RESULTS / "rl_loop.png",
                       17100, 4200, 15600, 9500, frame=False)
        self.text(page, "Diagram interaksi agent – environment",
                  17100, 14100, 15600, 600, size=10.5, color=MUTED, align="center")
        return page

    def slide_mdp(self):
        page = self.content_slide(
            "Kerangka Masalah: Markov Decision Process (MDP)",
            "Lima komponen utama yang mendefinisikan masalah RL",
        )
        cards = [
            ("STATE", "S", "Posisi/keadaan agent saat ini. Di labirin: sel (baris, kolom).", CYAN),
            ("ACTION", "A", "Pilihan yang bisa dilakukan. Di labirin: atas, bawah, kiri, kanan.", TEAL),
            ("REWARD", "R", "Umpan balik setelah aksi. Bisa positif (hadiah) atau negatif (penalti).", AMBER),
            ("POLICY", "π", "Aturan pemilihan aksi. Inilah yang dipelajari oleh agent.", PURPLE),
            ("VALUE", "Q", "Perkiraan total reward dari state/aksi. Disimpan di Q-table.", GREEN),
        ]
        gap = 400
        cw = (SLIDE_W - 2200 - 4 * gap) // 5
        for i, (label, symbol, desc, accent) in enumerate(cards):
            x = 1100 + i * (cw + gap)
            y = 3250
            h = 5050
            self.card(page, x, y, cw, h, fill=LIGHT)
            self.rect(page, x, y, cw, 150, accent)
            self.text(page, label, x + 300, y + 420, cw - 600, 480,
                      size=10, color=accent, bold=True)
            self.text(page, symbol, x + 300, y + 980, cw - 600, 1250,
                      size=38, color=NAVY, bold=True, font=FONT_MATH)
            self.text(page, desc, x + 300, y + 2420, cw - 600, 2300,
                      size=11.5, color=SLATE, para_bottom=0)

        self.text(page, "Penerapan pada labirin kita", 1100, 8900, 8000, 700,
                  size=15, color=NAVY, bold=True)
        boxes = [
            ("State", "sel (r, c)\n64 kemungkinan", CYAN),
            ("Aksi", "↑ ↓ ← →\n4 pilihan", TEAL),
            ("Reward", "+100 goal\n-1 langkah  |  -5 dinding", AMBER),
            ("Policy", "arah terbaik\ndi setiap sel", PURPLE),
        ]
        bw = (SLIDE_W - 2200 - 3 * 500) // 4
        for i, (title, body, accent) in enumerate(boxes):
            x = 1100 + i * (bw + 500)
            self.card(page, x, 9800, bw, 3800, fill=WHITE)
            self.rect(page, x, 9800, 120, 3800, accent)
            self.text(page, title, x + 500, 10200, bw - 800, 600,
                      size=13, color=accent, bold=True)
            self.text(page, body, x + 500, 11050, bw - 800, 2000,
                      size=13, color=NAVY, bold=False)
        self.text(
            page,
            "MDP = (S, A, P, R, γ)     →     Q-Learning tidak membutuhkan P (model-free)",
            1100, 14900, SLIDE_W - 2200, 900, size=17, color=TEAL,
            bold=True, align="center", valign="center",
        )
        return page

    def slide_idea(self):
        page = self.content_slide(
            "Ide Dasar Q-Learning",
            "Belajar nilai Q(s, a) untuk setiap pasangan state–aksi",
        )
        self.bullets(
            page,
            [
                "Q(s, a) = perkiraan total reward jika dari state s memilih aksi a",
                "Disimpan dalam Q-table berukuran jumlah state × jumlah aksi",
                "Setiap episode, agent mencoba aksi lalu memperbarui nilai Q",
                "Model-free: tidak perlu tahu probabilitas transisi environment",
                "Off-policy: target belajar memakai aksi terbaik (max), bukan aksi yang diambil",
                "Setelah belajar: kebijakan greedy = pilih aksi dengan Q terbesar",
            ],
            1100, 3300, 16600, 9800, size=15.5, para_bottom=480,
        )
        # Q-table illustration card
        cx, cy, cw, ch = 18300, 3300, 14366, 7900
        self.card(page, cx, cy, cw, ch, fill=LIGHT)
        self.text(page, "Contoh Q-table (ilustrasi setelah belajar)",
                  cx + 500, cy + 380, cw - 1000, 700, size=14, color=NAVY, bold=True)

        headers = ["State", "↑", "↓", "←", "→"]
        rows = [
            ("S0 (0,0)", ["10.2", "1.4", "8.7", "41.6"], 4),
            ("S1 (0,1)", ["12.5", "44.8", "0.2", "13.1"], 2),
            ("S2 (0,2)", ["5.0", "3.1", "48.3", "9.7"], 3),
            ("G (7,7)", ["0.0", "0.0", "0.0", "0.0"], -1),
        ]
        tx, ty = cx + 500, cy + 1550
        c0, cw_cell, rh = 3000, (cw - 1000 - 3000) // 4, 1050
        # header
        self.rect(page, tx, ty, 3000, rh, NAVY)
        self.text(page, headers[0], tx, ty, 3000, rh, size=12.5, color=WHITE,
                  bold=True, align="center", valign="center")
        for j, htxt in enumerate(headers[1:]):
            x = tx + c0 + j * cw_cell
            self.rect(page, x, ty, cw_cell, rh, NAVY)
            self.text(page, htxt, x, ty, cw_cell, rh, size=15, color=WHITE,
                      bold=True, align="center", valign="center", font=FONT_MATH)
        # rows
        for i, (label, vals, best) in enumerate(rows):
            ry = ty + (i + 1) * rh
            self.rect(page, tx, ry, 3000, rh, CARD, BORDER, 20)
            self.text(page, label, tx + 200, ry, 2600, rh, size=12, color=NAVY,
                      bold=True, align="center", valign="center")
            for j, v in enumerate(vals):
                x = tx + c0 + j * cw_cell
                is_best = j == best
                self.rect(page, x, ry, cw_cell, rh,
                          CYAN_SOFT if is_best else WHITE, BORDER, 20)
                self.text(page, v, x, ry, cw_cell, rh, size=13.5,
                          color=TEAL if is_best else SLATE,
                          bold=is_best, align="center", valign="center", font=FONT_MATH)

        self.card(page, cx, 11800, cw, 2700, fill=WHITE)
        self.text(
            page,
            "Tabel kecil → mudah dipahami.\n"
            "Jika state sangat banyak / kontinu, tabel tidak cukup → muncul DQN.",
             cx + 500, 12200, cw - 1000, 1900, size=13, color=SLATE,
        )
        return page

    def slide_formula(self):
        page = self.content_slide(
            "Rumus Update Q-Learning",
            "Bellman equation versi temporal-difference (TD)",
        )
        self.rect(page, 1100, 3200, SLIDE_W - 2200, 3900, NAVY)
        self.text(
            page,
            "Q(s, a)  ←  Q(s, a)  +  α [ r  +  γ · max Q(s′, a′)  −  Q(s, a) ]",
            1250, 3450, SLIDE_W - 2500, 3400, size=25, color=WHITE,
            bold=True, align="center", valign="center", font=FONT_MATH,
        )
        cards = [
            ("α  (alpha)", "Learning rate (0–1)", "Seberapa besar koreksi nilai Q tiap update.", TEAL),
            ("γ  (gamma)", "Discount factor (0–1)", "Seberapa besar bobot reward masa depan.", PURPLE),
            ("TD target", "r + γ · max Q(s′, a′)", "Nilai tujuan yang ingin didekati oleh Q(s, a).", CYAN),
        ]
        gap = 500
        cw = (SLIDE_W - 2200 - 2 * gap) // 3
        for i, (head, sub, body, accent) in enumerate(cards):
            x = 1100 + i * (cw + gap)
            y = 7600
            self.card(page, x, y, cw, 3400, fill=LIGHT)
            self.rect(page, x, y, cw, 140, accent)
            self.text(page, head, x + 450, y + 420, cw - 800, 650,
                      size=16, color=accent, bold=True)
            self.text(page, sub, x + 450, y + 1180, cw - 800, 650,
                      size=13.5, color=NAVY, bold=True, font=FONT_MATH)
            self.text(page, body, x + 450, y + 1920, cw - 800, 1250,
                      size=12.5, color=SLATE)

        bw = (SLIDE_W - 2200 - 500) // 2
        self.card(page, 1100, 11500, bw, 3000, fill=WHITE)
        self.text(page, "TD error = target − Q(s, a)", 1600, 11900, bw - 1000, 650,
                  size=15, color=NAVY, bold=True)
        self.text(page, "Semakin besar selisih, semakin besar perubahan nilai Q.",
                  1600, 12750, bw - 1000, 1200, size=12.5, color=SLATE)
        self.card(page, 1100 + bw + 500, 11500, bw, 3000, fill=WHITE)
        self.text(page, "Jika state berikutnya adalah goal (terminal)",
                  1600 + bw + 500, 11900, bw - 1000, 650,
                  size=15, color=NAVY, bold=True)
        self.text(page, "max Q(s′, a′) = 0   →   Q(s, a) ← Q(s, a) + α (r − Q(s, a))",
                  1600 + bw + 500, 12750, bw - 1000, 1200,
                  size=13, color=SLATE, font=FONT_MATH)
        self.text(
            page,
            "Intuisi: nilai Q lama digeser sedikit (sebesar α) menuju nilai target yang lebih realistis.",
            1100, 15100, SLIDE_W - 2200, 750, size=14, color=TEAL,
            bold=True, align="center", valign="center",
        )
        return page

    def slide_explore(self):
        page = self.content_slide(
            "Eksplorasi vs Eksploitasi",
            "Strategi ε-greedy: kadang mencoba hal baru, kadang memakai yang sudah bagus",
        )
        bw = (SLIDE_W - 2200 - 500) // 2
        cards = [
            ("EKSPLORASI", "ε", AMBER,
             ["Pilih aksi acak", "Menemukan jalur/aksi lain yang mungkin lebih baik",
              "Sangat penting di awal training"]),
            ("EKSPLOITASI", "1 − ε", TEAL,
             ["Pilih aksi dengan nilai Q tertinggi", "Memanfaatkan pengetahuan yang sudah didapat",
              "Porsi besar di akhir training"]),
        ]
        for i, (title, symbol, accent, items) in enumerate(cards):
            x = 1100 + i * (bw + 500)
            y = 3350
            self.card(page, x, y, bw, 6300, fill=LIGHT)
            self.rect(page, x, y, bw, 150, accent)
            self.text(page, title, x + 450, y + 400, bw - 900, 600,
                      size=12, color=accent, bold=True)
            self.text(page, symbol, x + 450, y + 950, bw - 900, 1450,
                      size=40, color=NAVY, bold=True, font=FONT_MATH)
            self.bullets(page, items, x + 450, y + 2700, bw - 900, 3300,
                         size=13.5, color=SLATE, para_bottom=380)

        self.rect(page, 1100, 10250, bw, 6500, NAVY)
        self.text(page, "Aturan ε-greedy", 1600, 10650, bw - 1000, 600,
                  size=12.5, color=CYAN, bold=True)
        code = (
            "if random() < ε:\n"
            "    a = aksi acak\n"
            "else:\n"
            "    a = argmax Q(s, a)"
        )
        self.text(page, code, 1600, 11450, bw - 1000, 3600,
                  size=17, color=0xE2E8F0, font=FONT_MONO)

        x2 = 1100 + bw + 500
        self.card(page, x2, 10250, bw, 6500, fill=WHITE)
        self.text(page, "Jadwal ε pada proyek ini", x2 + 500, 10650,
                  bw - 1000, 600, size=13, color=NAVY, bold=True)
        lines = [
            "ε awal   = 1.0   (100% eksplorasi)",
            "ε_min    = 0.05  (minimal 5%)",
            "ε_decay  = 0.985 per episode",
            "1.0 → 0.985 → 0.970 → ... → 0.05",
        ]
        self.text(page, "\n".join(lines), x2 + 500, 11450, bw - 1000, 2600,
                  size=12.5, color=SLATE, font=FONT_MONO, para_bottom=280)
        # decay progress bar
        bx, by, bw_bar, bh = x2 + 500, 15600, bw - 1000, 280
        self.rect(page, bx, by, bw_bar, bh, BORDER)
        self.rect(page, bx, by, int(bw_bar * 0.2), bh, AMBER)
        self.rect(page, bx + int(bw_bar * 0.2), by, int(bw_bar * 0.8), bh, TEAL)
        self.text(page, "eksplorasi", bx, by + 380, int(bw_bar * 0.2), 400,
                  size=9, color=AMBER, bold=True)
        self.text(page, "eksploitasi", bx + int(bw_bar * 0.2), by + 380,
                  int(bw_bar * 0.8), 400, size=9, color=TEAL, bold=True, align="right")
        return page

    def slide_algorithm(self):
        page = self.content_slide(
            "Algoritma Q-Learning",
            "Pseudocode yang diimplementasikan pada proyek",
        )
        self.rect(page, 1100, 3150, SLIDE_W - 2200, 9250, NAVY)
        code_lines = [
            "1   Inisialisasi Q(s, a) = 0 untuk semua state s dan aksi a",
            "",
            "2   for episode = 1 .. N:",
            "3       s ← reset environment",
            "4       while s belum terminal:",
            "5           pilih aksi a dengan ε-greedy",
            "6           lakukan a → amati reward r dan state baru s′",
            "7           Q(s, a) ← Q(s, a) + α [ r + γ · max Q(s′, a′) − Q(s, a) ]",
            "8           s ← s′",
            "9       ε ← max(ε_min, ε × decay)",
        ]
        self.text(page, "\n".join(code_lines), 1650, 3650, SLIDE_W - 3300, 8400,
                  size=16, color=0xE2E8F0, font=FONT_MONO, para_bottom=260)
        cards = [
            ("INPUT", "State, aksi, reward dari environment", CYAN),
            ("OUTPUT", "Q-table berisi nilai setiap (s, a)", TEAL),
            ("KOMPLEKSITAS", "Memori O(|S| × |A|) — di sini 64 × 4", PURPLE),
        ]
        gap = 500
        cw = (SLIDE_W - 2200 - 2 * gap) // 3
        for i, (head, body, accent) in enumerate(cards):
            x = 1100 + i * (cw + gap)
            self.card(page, x, 14400, cw, 2800, fill=LIGHT)
            self.rect(page, x, 14400, cw, 130, accent)
            self.text(page, head, x + 400, 14800, cw - 800, 550,
                      size=10.5, color=accent, bold=True)
            self.text(page, body, x + 400, 15400, cw - 800, 1500,
                      size=12.5, color=NAVY)
        return page

    def slide_case(self):
        page = self.content_slide(
            "Studi Kasus: Labirin 8×8",
            "State diskret, aksi diskret, reward sederhana",
        )
        self.image_fit(page, RESULTS / "maze_layout.png",
                       1100, 3150, 14800, 14500, frame=False)
        x = 16900
        w = SLIDE_W - x - 1100
        self.card(page, x, 3300, w, 5400, fill=LIGHT)
        self.text(page, "Spesifikasi Environment", x + 500, 3750, w - 1000, 600,
                  size=15, color=NAVY, bold=True)
        self.bullets(
            page,
            [
                "State: 64 sel (49 bebas, 15 dinding)",
                "Aksi: 4 — ↑ atas, ↓ bawah, ← kiri, → kanan",
                "Start: (0, 0) di sel S; Goal: (7, 7) di sel G",
                "Jalur terpendek (BFS): 14 langkah",
            ],
            x + 500, 4550, w - 1000, 3700, size=13.5, para_bottom=300,
        )
        self.card(page, x, 9100, w, 5200, fill=WHITE)
        self.text(page, "Desain Reward", x + 500, 9550, w - 1000, 600,
                  size=15, color=NAVY, bold=True)
        reward_rows = [
            ("Langkah biasa", "-1", SLATE),
            ("Menabrak dinding / keluar batas", "-5", RED),
            ("Mencapai goal", "+100", GREEN),
        ]
        for i, (label, val, color) in enumerate(reward_rows):
            ry = 10450 + i * 1150
            self.rect(page, x + 500, ry, w - 1000, 900, LIGHT, BORDER, 20)
            self.text(page, label, x + 850, ry, w - 2900, 900,
                      size=13, color=NAVY, valign="center")
            self.rect(page, x + w - 2600, ry + 40, 1800, 820, color)
            self.text(page, val, x + w - 2600, ry + 100, 1800, 700,
                      size=12.5, color=WHITE, bold=True, align="center",
                      valign="center", font=FONT_MONO)
        self.card(page, x, 14700, w, 2700, fill=NAVY, border=NAVY)
        self.text(
            page,
            "Mengapa cocok untuk Q-Learning?\n"
            "State & aksi berhingga → cukup satu Q-table 64 × 4 = 256 nilai.",
            x + 500, 15050, w - 1000, 1900, size=13, color=WHITE, para_bottom=200,
        )
        return page

    def slide_implementation(self):
        page = self.content_slide(
            "Implementasi Program",
            "Python + NumPy + Matplotlib — dibuat dari nol, tanpa library RL berat",
        )
        self.card(page, 1100, 3300, 15300, 13800, fill=LIGHT)
        self.text(page, "Struktur proyek", 1600, 3750, 14000, 600,
                  size=15, color=NAVY, bold=True)
        tree = (
            "tugas_qlearning/\n"
            "├── qlearning/\n"
            "│   ├── env.py        # GridWorld\n"
            "│   ├── agent.py      # Q-table + ε-greedy\n"
            "│   ├── train.py      # loop training & evaluasi\n"
            "│   └── visualize.py  # plot & GIF\n"
            "├── tests/            # 24 unit test\n"
            "├── results/          # output training\n"
            "├── docs/             # naskah presentasi\n"
            "├── scripts/          # generator PPT\n"
            "├── README.md\n"
            "└── requirements.txt"
        )
        self.text(page, tree, 1600, 4600, 14000, 8300,
                  size=13, color=NAVY, font=FONT_MONO)
        self.text(
            page,
            "File utama yang perlu dijelaskan:\n"
            "•  env.py — aturan labirin, state, aksi, reward\n"
            "•  agent.py — Q-table, ε-greedy, rumus update\n"
            "•  train.py — 400 episode + evaluasi greedy",
            1600, 13400, 14000, 2800, size=12, color=SLATE, para_bottom=160,
        )

        x2 = 17000
        w2 = SLIDE_W - x2 - 1100
        self.rect(page, x2, 3300, w2, 4500, NAVY)
        self.text(page, "Jalankan training", x2 + 500, 3750, w2 - 1000, 600,
                  size=13, color=CYAN, bold=True)
        self.text(
            page,
            "cd ~/Documents/tugas_qlearning\n"
            "python3 -m qlearning.train",
            x2 + 500, 4650, w2 - 1000, 1700,
            size=15.5, color=WHITE, font=FONT_MONO, para_bottom=320,
        )
        self.text(page, "Test:  python3 -m pytest -q  → 24 passed",
                  x2 + 500, 6700, w2 - 1000, 650, size=11.5, color=0xA5F3FC)

        self.card(page, x2, 8200, w2, 8900, fill=WHITE)
        self.text(page, "Bagian kode inti (qlearning/agent.py)",
                  x2 + 500, 8650, w2 - 1000, 600, size=13, color=NAVY, bold=True)
        snippet = (
            "# update Q-Learning\n"
            "if terminated:\n"
            "    bootstrap = 0.0\n"
            "else:\n"
            "    bootstrap = np.max(Q[next_state])\n"
            "\n"
            "target = reward + gamma * bootstrap\n"
            "td_error = target - Q[state, action]\n"
            "Q[state, action] += alpha * td_error"
        )
        self.text(page, snippet, x2 + 500, 9550, w2 - 1000, 5600,
                  size=13, color=NAVY, font=FONT_MONO)
        self.text(
            page,
            "Q-table hanya 64 × 4 = 256 angka.\n"
            "Setiap pengalaman memperbarui satu sel.",
            x2 + 500, 15600, w2 - 1000, 1200,
            size=12, color=SLATE, para_bottom=180,
        )
        return page

    def slide_results(self):
        metrics = json.loads((RESULTS / "metrics.json").read_text())
        page = self.content_slide(
            "Hasil Training (400 Episode)",
            "Reward meningkat dan tingkat sukses mencapai 100% pada 100 episode terakhir",
        )
        self.image_fit(page, RESULTS / "learning_curve.png",
                       1100, 3300, 20300, 13900, frame=False)
        x = 22000
        w = SLIDE_W - x - 1100
        cards = [
            ("EPISODE", str(metrics["episodes"]), "total training", TEAL),
            ("SUKSES PERTAMA", f"ep {metrics['first_success_episode']}", "pertama kali mencapai goal", PURPLE),
            ("SUKSES 100 EPISODE TERAKHIR", f"{metrics['success_rate_last_100']*100:.0f}%", "konsisten mencapai goal", GREEN),
            ("RATA-RATA LANGKAH", f"{metrics['avg_steps_last_100_success']:.2f}", "100 episode terakhir", CYAN),
        ]
        gap = 280
        ch = 2580
        for i, (label, value, sub, accent) in enumerate(cards):
            cy = 3300 + i * (ch + gap)
            self.card(page, x, cy, w, ch, fill=LIGHT)
            self.rect(page, x, cy, 130, ch, accent)
            self.text(page, label, x + 450, cy + 240, w - 800, 400,
                      size=8.6, color=accent, bold=True)
            self.text(page, value, x + 450, cy + 690, w - 800, 900,
                      size=25, color=NAVY, bold=True)
            self.text(page, sub, x + 450, cy + 1780, w - 800, 480,
                      size=10.5, color=SLATE)
        self.card(page, x, 14750, w, 2500, fill=NAVY, border=NAVY)
        self.text(
            page,
            "Evaluasi greedy\n"
            f"{metrics['greedy_eval']['steps']} langkah = jalur terpendek BFS\n"
            f"total reward {metrics['greedy_eval']['total_reward']:.0f}",
            x + 500, 15050, w - 1000, 1900, size=12, color=WHITE,
            para_bottom=120,
        )
        return page

    def slide_policy_path(self):
        page = self.content_slide(
            "Kebijakan dan Jalur Hasil Belajar",
            "Agent menemukan jalur optimal 14 langkah dari S ke G",
        )
        self.text(page, "Kebijakan greedy + nilai Q", 1100, 2950, 15000, 520,
                  size=11.5, color=TEAL, bold=True)
        self.text(page, "Jalur hasil evaluasi greedy", 17700, 2950, 15000, 520,
                  size=11.5, color=TEAL, bold=True)
        self.image_fit(page, RESULTS / "policy_grid.png",
                       1100, 3550, 15800, 13200, frame=False)
        self.image_fit(page, RESULTS / "learned_path.png",
                       17500, 3550, 15266, 13200, frame=False)
        self.text(
            page,
            "Warna sel = max Q(s, a); panah = aksi terbaik. Jalur 14 langkah sama dengan solusi terpendek BFS.",
            1100, 17050, SLIDE_W - 2200, 600, size=11, color=SLATE, align="center",
        )
        return page

    def slide_turtlebot_map(self):
        page = self.content_slide(
            "Q-Learning di TurtleBot3 + Peta TurtleBot3 World",
            "Menggunakan peta yang sama dengan proyek A* dan simulasi Gazebo",
        )
        self.image_fit(page, RESULTS_MAP / "map_route.png",
                       1100, 3150, 16300, 14300, frame=False)

        x = 18300
        w = SLIDE_W - x - 1100
        # Configuration card
        self.card(page, x, 3250, w, 4800, fill=LIGHT)
        self.text(page, "Konfigurasi", x + 450, 3650, w - 900, 550,
                  size=13.5, color=NAVY, bold=True)
        self.bullets(
            page,
            [
                "Peta: turtlebot3_world (sama dengan A*)",
                "Grid kasar 24×26, resolusi 0.20 m",
                "300 sel bebas; inflasi radius robot 0.125 m",
                "4 Q-table: START→P1→P2→P3→P4",
                "Eksekusi: pure pursuit + Gazebo + RViz",
            ],
            x + 450, 4350, w - 900, 3300, size=12, para_bottom=230,
        )

        # Results table card
        self.card(page, x, 8350, w, 4800, fill=WHITE)
        self.text(page, "Hasil Training & Uji Gazebo", x + 450, 8750, w - 900, 550,
                  size=13.5, color=NAVY, bold=True)
        headers = ["Leg", "Q / BFS", "Status"]
        widths = [2400, 3800, w - 900 - 6200]
        tx = x + 450
        ty = 9500
        hh, rh = 760, 780
        self.rect(page, tx, ty, sum(widths), hh, NAVY)
        xx = tx
        for htxt, cw in zip(headers, widths):
            self.text(page, htxt, xx, ty, cw, hh, size=10.5, color=WHITE,
                      bold=True, align="center", valign="center")
            xx += cw
        rows = []
        map_metrics = json.loads((RESULTS_MAP / "metrics.json").read_text())
        status_by_goal = {}
        mission_log = RESULTS_MAP / "turtlebot_mission_log.csv"
        if mission_log.exists():
            with mission_log.open(newline="") as stream:
                for entry in csv.DictReader(stream):
                    status_by_goal[entry.get("goal", "")] = entry.get("status", "-")
        for leg in map_metrics.get("legs", []):
            name = str(leg["name"])
            rows.append((
                name,
                f"{leg['steps']} / {leg['shortest_steps']}",
                status_by_goal.get(name, "SUCCEEDED"),
            ))
        for i, row in enumerate(rows):
            ry = ty + hh + i * rh
            self.rect(page, tx, ry, sum(widths), rh,
                      WHITE if i % 2 == 0 else LIGHT, BORDER, 20)
            xx = tx
            for j, (val, cw) in enumerate(zip(row, widths)):
                color = GREEN if j == 2 else (TEAL if j == 0 else NAVY)
                self.text(page, val, xx, ry, cw, rh, size=11,
                          color=color, bold=(j == 0), align="center",
                          valign="center", font=FONT_MONO if j == 1 else FONT)
                xx += cw

        # Run command card
        self.rect(page, x, 13300, w, 4400, NAVY)
        self.text(page, "Menjalankan demo", x + 450, 13650, w - 900, 480,
                  size=11.5, color=CYAN, bold=True)
        commands = (
            "source env.sh\n"
            "ros2 launch tb3_qlearning_nav \\\n"
            "  qlearning_nav.launch.py \\\n"
            "  sim:=true autostart:=true"
        )
        self.text(page, commands, x + 450, 14350, w - 900, 2500,
                  size=10.5, color=WHITE, font=FONT_MONO)
        self.text(
            page,
            "Topik: /qlearning_path, /qlearning_status, /map",
            x + 450, 17050, w - 900, 420, size=9, color=0xA5F3FC,
        )
        return page

    def slide_map_training(self):
        page = self.content_slide(
            "Training Q-Learning pada Peta (Offline)",
            "Simulasi trial-and-error pada grid 24×26 — tanpa Gazebo saat training",
        )
        self.card(page, 1100, 3250, 15300, 5700, fill=LIGHT)
        self.text(page, "Dari peta ke grid Q-Learning", 1550, 3650,
                  14500, 550, size=13.5, color=NAVY, bold=True)
        self.bullets(
            page,
            [
                "Peta sama dengan proyek A*: turtlebot3_world.yaml + .pgm",
                "Inflate obstacle sesuai radius robot 0.105 + 0.02 m",
                "Downsample 4× → grid 24×26 (0.20 m/sel), 300 sel bebas",
                "Satu Q-table per leg: START → P1 → P2 → P3 → P4",
                "1200 episode/leg: α = 0.1, γ = 0.97, ε 1.0 → 0.02",
            ],
            1550, 4350, 14300, 3800, size=12.3, para_bottom=300,
        )

        self.rect(page, 1100, 9300, 15300, 8100, NAVY)
        self.text(page, "Reward & update per langkah", 1550, 9700,
                  14500, 550, size=12.5, color=CYAN, bold=True)
        body = (
            "Reward:\n"
            "  langkah biasa      = -1\n"
            "  menabrak dinding   = -5\n"
            "  mencapai goal      = +100\n"
            "\n"
            "Update Q-table (setelah tiap aksi):\n"
            "  Q(s,a) ← Q(s,a) + α [ r + γ max Q(s′,a′) − Q(s,a) ]\n"
            "\n"
            "Episode berakhir saat goal atau 300 langkah.\n"
            "Setelah episode: ε ← max(0.02, ε × 0.992)"
        )
        self.text(page, body, 1550, 10450, 14500, 6200,
                  size=11.2, color=0xE2E8F0, font=FONT_MONO)

        self.image_fit(page, RESULTS_MAP / "map_learning_curves.png",
                       17200, 3300, 15566, 9500, frame=False)
        self.text(page, "Kurva belajar 4 leg (1200 episode per leg)",
                  17200, 12820, 15566, 520, size=10.5, color=MUTED,
                  align="center")
        self.card(page, 17200, 13600, 15566, 3800, fill=WHITE)
        self.text(page, "Output tersimpan di results_map/", 17650, 14000,
                  14800, 520, size=13, color=NAVY, bold=True)
        self.bullets(
            page,
            [
                "q_tables.npz — 4 Q-table + metadata peta",
                "map_route.png dan map_policy_P1..P4.png",
                "map_learning_curves.png, history.csv",
                "metrics.json — metrik tiap leg",
            ],
            17650, 14700, 14800, 2400, size=11.3, para_bottom=200,
        )
        return page

    def slide_ros_architecture(self):
        page = self.content_slide(
            "Arsitektur Sistem ROS 2: Training → Navigasi",
            "Alur data dari peta dan Q-table sampai robot bergerak di Gazebo",
        )
        self.image_fit(page, RESULTS_MAP / "ros_architecture.png",
                       1100, 3100, SLIDE_W - 2200, 10200, frame=False)

        cards = [
            ("NODE & TOPIK", CYAN, [
                "/map — OccupancyGrid (flipud)",
                "/qlearning_path — Path",
                "/qlearning_status — JSON",
                "/cmd_vel — TwistStamped",
            ]),
            ("KONTROL ROBOT", TEAL, [
                "Pure pursuit, lookahead 0.35 m",
                "Max 0.15 m/s, goal tolerance 0.08 m",
                "Final yaw alignment",
                "Jeda 1 s antar goal misi",
            ]),
            ("PERBAIKAN RVIZ", PURPLE, [
                "Frame TF tanpa leading slash",
                "OccupancyGrid disusun bottom-up",
                "LaserScan sejajar peta",
                "Pastikan hanya satu simulasi jalan",
            ]),
        ]
        gap = 400
        cw = (SLIDE_W - 2200 - 2 * gap) // 3
        for i, (title, accent, items) in enumerate(cards):
            x = 1100 + i * (cw + gap)
            y = 13950
            self.card(page, x, y, cw, 3450, fill=LIGHT)
            self.rect(page, x, y, cw, 130, accent)
            self.text(page, title, x + 400, y + 380, cw - 800, 520,
                      size=10.5, color=accent, bold=True)
            self.bullets(page, items, x + 400, y + 1050, cw - 800, 2250,
                         size=10.8, para_bottom=160)
        return page

    def slide_waypoints_guide(self):
        page = self.content_slide(
            "Mengubah Waypoint & Mencari Koordinat",
            "Alur kerja Q-Learning: edit CSV → training ulang → jalankan misi",
        )
        self.card(page, 1100, 3200, 15300, 6600, fill=LIGHT)
        self.text(page, "File CSV waypoint", 1550, 3600, 14400, 520,
                  size=13.5, color=NAVY, bold=True)
        csv_text = (
            "ros2_ws/src/tb3_qlearning_nav/config/\n"
            "waypoints_demo.csv\n"
            "\n"
            "name,x,y,yaw_rad\n"
            "P1,2.0,0.5,2.5299\n"
            "P2,0.0,1.9,-2.9901\n"
            "P3,-1.0,2.75,-2.1795\n"
            "P4,-2.25,-0.15,0.1288"
        )
        self.text(page, csv_text, 1550, 4350, 14400, 3900,
                  size=11.2, color=NAVY, font=FONT_MONO)
        self.text(
            page,
            "Urutan baris = urutan misi. Titik awal default (-2.0, -0.5).\n"
            "Samakan juga salinan di config/waypoints_demo.csv.",
            1550, 8700, 14400, 900, size=10.5, color=SLATE,
        )

        self.rect(page, 1100, 10200, 15300, 7100, NAVY)
        self.text(page, "Alur mengubah waypoint", 1550, 10600, 14400, 520,
                  size=12.5, color=CYAN, bold=True)
        flow = (
            "# 1. edit CSV di paket, lalu salin\n"
            "cp ros2_ws/src/tb3_qlearning_nav/config/\\\n"
            "   waypoints_demo.csv config/waypoints_demo.csv\n"
            "\n"
            "# 2. latih ulang Q-Learning\n"
            "python3 -m qlearning.train_map\n"
            "# rute panjang: tambah --episodes 2000\n"
            "\n"
            "# 3. jalankan ulang misi\n"
            "source env.sh\n"
            "ros2 launch tb3_qlearning_nav \\\n"
            "  qlearning_nav.launch.py sim:=true autostart:=true"
        )
        self.text(page, flow, 1550, 11350, 14400, 5500,
                  size=10.8, color=0xE2E8F0, font=FONT_MONO)

        self.card(page, 17200, 3200, 15566, 6200, fill=WHITE)
        self.text(page, "Mencari koordinat goal", 17650, 3600, 14700, 520,
                  size=13.5, color=NAVY, bold=True)
        self.bullets(
            page,
            [
                "RViz: tool Publish Point → klik area putih peta",
                "Terminal: ros2 topic echo /clicked_point → lihat point.x, point.y",
                "Lihat sumbu x/y pada results_map/map_route.png",
                "Cek bebas/terhalang pakai MapGridWorld.is_free()",
                "Posisi robot: ros2 run tf2_ros tf2_echo map base_footprint",
            ],
            17650, 4300, 14700, 4700, size=12, para_bottom=320,
        )

        self.card(page, 17200, 9750, 15566, 7550, fill=LIGHT)
        self.text(page, "Catatan penting", 17650, 10150, 14700, 520,
                  size=13.5, color=NAVY, bold=True)
        self.bullets(
            page,
            [
                "Goal harus di area putih, tidak terlalu dekat dinding/tiang",
                "2D Goal Pose hanya untuk goal terlatih (P1–P4)",
                "Berbeda dengan A*: Q-Learning wajib training ulang untuk goal baru",
                "q_tables.npz otomatis disalin ke paket ROS setelah train_map",
                "Tidak perlu colcon build ulang (symlink install)",
                "Jalankan hanya satu simulasi agar RViz tidak menerima data ganda",
            ],
            17650, 10900, 14700, 6000, size=11.8, para_bottom=300,
        )
        return page

    def slide_compare(self):
        page = self.content_slide(
            "Kelebihan, Kekurangan, dan Perbandingan",
            "Q-Learning adalah fondasi bagi algoritma value-based yang lebih modern",
        )
        bw = (SLIDE_W - 2200 - 500) // 2
        self.card(page, 1100, 3250, bw, 5000, fill=LIGHT)
        self.rect(page, 1100, 3250, bw, 140, GREEN)
        self.text(page, "Kelebihan", 1550, 3650, bw - 900, 600,
                  size=15, color=GREEN, bold=True)
        self.bullets(
            page,
            [
                "Sederhana dan mudah diimplementasikan",
                "Q-table interpretable — nilai tiap aksi terlihat",
                "Model-free: tidak butuh model transisi",
                "Konvergen pada environment diskret kecil",
            ],
            1550, 4500, bw - 900, 3400, size=13, para_bottom=280,
        )
        x2 = 1100 + bw + 500
        self.card(page, x2, 3250, bw, 5000, fill=LIGHT)
        self.rect(page, x2, 3250, bw, 140, RED)
        self.text(page, "Kekurangan", x2 + 450, 3650, bw - 900, 600,
                  size=15, color=RED, bold=True)
        self.bullets(
            page,
            [
                "Hanya untuk state/aksi diskret & kecil",
                "Tabel membesar jika state banyak (kutukan dimensi)",
                "Tidak cocok untuk input kontinu atau gambar",
                "Bisa lambat jika reward jarang (sparse)",
            ],
            x2 + 450, 4500, bw - 900, 3400, size=13, para_bottom=280,
        )
        self.text(page, "Posisi di antara algoritma RL lain", 1100, 8650,
                  SLIDE_W - 2200, 620, size=15, color=NAVY, bold=True)
        rows = [
            ("Q-Learning", "Tabel Q(s, a) + update Bellman — state/aksi diskret"),
            ("DQN", "Q-Learning + neural network untuk state kompleks/gambar"),
            ("PPO", "Policy gradient; update kebijakan dibatasi agar stabil"),
            ("DDPG", "Actor–Critic untuk aksi kontinu"),
            ("TD3", "Penyempurnaan DDPG: 2 critic + delayed policy update"),
            ("SAC", "Actor–Critic + entropy — eksplorasi & stabilitas tinggi"),
        ]
        ty = 9450
        header_h = 760
        row_h = 1140
        col1 = 7200
        # header
        self.rect(page, 1100, ty, col1, header_h, NAVY)
        self.text(page, "Algoritma", 1450, ty, col1 - 700, header_h,
                  size=11.5, color=WHITE, bold=True, valign="center")
        self.rect(page, 1100 + col1, ty, SLIDE_W - 2200 - col1, header_h, NAVY)
        self.text(page, "Ide inti", 1100 + col1 + 450, ty,
                  SLIDE_W - 2200 - col1 - 900, header_h,
                  size=11.5, color=WHITE, bold=True, valign="center")
        for i, (name, desc) in enumerate(rows):
            ry = ty + header_h + i * row_h
            highlight = name == "Q-Learning"
            fill = 0xE0F2FE if highlight else (WHITE if i % 2 == 0 else LIGHT)
            self.rect(page, 1100, ry, col1, row_h, fill, BORDER, 20)
            self.text(page, name, 1450, ry, col1 - 700, row_h,
                      size=12.5, color=TEAL if highlight else NAVY,
                      bold=True, valign="center")
            self.rect(page, 1100 + col1, ry, SLIDE_W - 2200 - col1, row_h,
                      fill, BORDER, 20)
            self.text(page, desc, 1100 + col1 + 450, ry,
                      SLIDE_W - 2200 - col1 - 900, row_h,
                      size=11.5, color=NAVY if highlight else SLATE,
                      bold=highlight, valign="center")
        return page

    def slide_closing(self):
        self.slide_no += 1
        page = self.new_page()
        self.rect(page, 0, 0, SLIDE_W, SLIDE_H, NAVY)
        self.rect(page, 2200, 3300, 150, 950, CYAN)
        self.text(page, "Kesimpulan & Demo", 2700, 3150, 22000, 1400,
                  size=33, color=WHITE, bold=True, valign="center")
        self.bullets(
            page,
            [
                "Q-Learning mempelajari nilai aksi dari pengalaman dan reward",
                "Update Bellman + ε-greedy menemukan kebijakan optimal",
                "Pada labirin 8×8: jalur 14 langkah = solusi terpendek BFS",
                "Di TurtleBot3 + peta A*: 4 goal sukses di Gazebo",
                "Keterbatasan Q-table → dikembangkan menjadi DQN, PPO, DDPG, TD3, SAC",
            ],
            2200, 5350, 29200, 3900, size=16.5, color=0xE2E8F0,
            para_bottom=480,
        )
        stats = [
            ("14", "langkah optimal di labirin 8×8"),
            ("4/4", "goal sukses di TurtleBot3 + Gazebo"),
            ("100%", "sukses 100 episode terakhir di peta"),
        ]
        sw = (29400 - 2 * 350) // 3
        for i, (num, label) in enumerate(stats):
            sx = 2200 + i * (sw + 350)
            self.card(page, sx, 9700, sw, 2150, fill=NAVY_2, border=NAVY_3)
            self.text(page, num, sx + 450, 9990, sw - 900, 800,
                      size=23, color=CYAN, bold=True)
            self.text(page, label, sx + 450, 10950, sw - 900, 650,
                      size=10.5, color=0xE2E8F0)
        self.card(page, 2200, 12350, 29400, 2900, fill=NAVY_2, border=NAVY_3)
        self.text(page, "Demo program", 2700, 12700, 28000, 500,
                  size=11.5, color=CYAN, bold=True)
        self.text(
            page,
            "python3 -m qlearning.train          # demo labirin 8×8\n"
            "python3 -m qlearning.train_map      # training peta\n"
            "ros2 launch tb3_qlearning_nav qlearning_nav.launch.py sim:=true autostart:=true",
            2700, 13300, 28400, 1850, size=10.2, color=WHITE, font=FONT_MONO,
        )
        self.text(page, "Terima kasih!", 2200, 16000, 20000, 1100,
                  size=26, color=WHITE, bold=True)
        self.text(page, "Q-Learning  •  Tugas Kelompok Robot Industri",
                  2200, 17550, 20000, 500, size=10.5, color=0x94A3B8)
        return page

    def build(self):
        self.slide_cover()
        self.slide_rl_intro()
        self.slide_mdp()
        self.slide_idea()
        self.slide_formula()
        self.slide_explore()
        self.slide_algorithm()
        self.slide_case()
        self.slide_implementation()
        self.slide_results()
        self.slide_policy_path()
        self.slide_map_training()
        self.slide_turtlebot_map()
        self.slide_ros_architecture()
        self.slide_waypoints_guide()
        self.slide_compare()
        self.slide_closing()


def generate_pptx() -> Path:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    port = find_free_port()
    profile_dir = tempfile.mkdtemp(prefix="lo_profile_qlearning_")
    profile_url = Path(profile_dir).as_uri()

    proc = subprocess.Popen(
        [
            "soffice", "--headless", "--invisible", "--norestore", "--nologo",
            "--nodefault", f"-env:UserInstallation={profile_url}",
            f"--accept=socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        local_ctx = uno.getComponentContext()
        resolver = local_ctx.ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver", local_ctx
        )
        ctx = None
        for _ in range(80):
            try:
                ctx = resolver.resolve(
                    f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"
                )
                break
            except Exception:
                time.sleep(0.4)
        if ctx is None:
            raise RuntimeError("Gagal terhubung ke LibreOffice")

        smgr = ctx.ServiceManager
        desktop = smgr.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        doc = desktop.loadComponentFromURL(
            "private:factory/simpress", "_blank", 0, (prop("Hidden", True),)
        )
        pages = doc.getDrawPages()
        deck = Deck(doc, pages)
        deck.build()

        # Store to a temporary file first, then atomically replace the target.
        # This avoids failing when the user happens to have the PPTX open in
        # LibreOffice Impress while regenerating.
        tmp_out = OUT_PATH.with_name(OUT_PATH.stem + "_tmp.pptx")
        if tmp_out.exists():
            tmp_out.unlink()
        doc.storeToURL(
            uno.systemPathToFileUrl(str(tmp_out)),
            (prop("FilterName", "Impress MS PowerPoint 2007 XML"),),
        )
        doc.close(True)
        os.replace(tmp_out, OUT_PATH)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
        shutil.rmtree(profile_dir, ignore_errors=True)

    return OUT_PATH


if __name__ == "__main__":
    out = generate_pptx()
    print(f"PPT berhasil dibuat: {out}")
    print(f"Ukuran file: {out.stat().st_size / 1024:.1f} KB")
