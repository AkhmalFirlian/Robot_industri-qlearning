# Tugas Q-Learning — Reinforcement Learning

Proyek terpisah untuk tugas kelompok **Reinforcement Learning: Q-Learning**.
Proyek A\* lama di `~/Documents/tugas robot` **tidak diubah**.

Isi proyek ini:

- Implementasi **tabular Q-Learning** dari nol (Python + NumPy).
- Lingkungan **labirin 8×8** (state diskret, 4 aksi).
- Training, evaluasi, dan visualisasi hasil.
- **Presentasi PPT** siap pakai: `ppt/Q_Learning_Presentasi.pptx`.
- Naskah presentasi: `docs/naskah_presentasi.md`.
- Unit test: 18 test.

## Apa itu Q-Learning?

Q-Learning adalah algoritma **Reinforcement Learning** berbasis nilai (value-based)
yang mempelajari tabel **Q(s, a)**: perkiraan total reward yang bisa didapat
jika agent berada di state `s` lalu mengambil aksi `a`.

Agent belajar lewat trial-and-error. Setiap langkah memperbarui satu sel tabel:

```
Q(s,a) ← Q(s,a) + α [ r + γ · max Q(s′,a′) − Q(s,a) ]
```

| Simbol | Arti |
|---|---|
| `α` (alpha) | Learning rate — seberapa cepat nilai Q diperbarui |
| `γ` (gamma) | Discount factor — seberapa penting reward masa depan |
| `r` | Reward yang didapat setelah aksi |
| `s′` | State berikutnya |
| `max Q(s′,a′)` | Perkiraan reward terbaik dari state berikutnya |

Ciri utama Q-Learning:

- **Model-free** — tidak perlu tahu aturan transisi lingkungan.
- **Off-policy** — belajar dari aksi terbaik yang seharusnya dipilih.
- **Berbasis tabel** — cocok untuk state dan aksi yang jumlahnya kecil/diskret.

## Studi kasus: labirin 8×8

```
S.......
.##.##..
.....#..
.##.#.#.
.#....#.
.#.##...
...#....
.......G
```

- **State**: 64 sel (49 sel bebas + 15 dinding).
- **Aksi**: atas, bawah, kiri, kanan.
- **Start**: `(0, 0)`; **Goal**: `(7, 7)`.
- **Reward**:
  - `+100` saat mencapai goal
  - `-1` setiap langkah biasa
  - `-5` jika menabrak dinding / keluar batas
- **Batas episode**: 100 langkah.
- **Jalur terpendek (BFS)**: 14 langkah.

## Struktur folder

```
tugas_qlearning/
├── qlearning/
│   ├── env.py            # GridWorld: state, aksi, reward, step()
│   ├── agent.py          # QLearningAgent: Q-table, epsilon-greedy, update()
│   ├── train.py          # Loop training + evaluasi + simpan hasil
│   └── visualize.py      # Kurva belajar, kebijakan, jalur, GIF demo
├── tests/
│   ├── test_env.py
│   ├── test_agent.py
│   └── test_training.py
├── results/              # Hasil training (gambar, Q-table, log, GIF)
├── docs/
│   └── naskah_presentasi.md
├── ppt/
│   └── Q_Learning_Presentasi.pptx
├── scripts/
│   └── generate_ppt.py   # Generator PPT via LibreOffice UNO
├── README.md
├── requirements.txt
└── .gitignore
```

## Cara menjalankan

Jalankan dari folder proyek:

```bash
cd ~/Documents/tugas_qlearning
python3 -m qlearning.train
```

Perintah tersebut akan:

1. Melatih agent selama **400 episode**.
2. Mengevaluasi kebijakan greedy hasil belajar.
3. Menyimpan hasil ke `results/`.

Kustomisasi hyperparameter:

```bash
python3 -m qlearning.train \
  --episodes 400 --alpha 0.1 --gamma 0.95 \
  --epsilon 1.0 --epsilon-min 0.05 --epsilon-decay 0.985 \
  --max-steps 100 --seed 123 --out-dir results
```

Menjalankan test:

```bash
python3 -m pytest -q
```

Membuat ulang PPT (butuh LibreOffice + modul `uno`):

```bash
python3 scripts/generate_ppt.py
```

## Hyperparameter yang dipakai

| Parameter | Nilai | Keterangan |
|---|---|---|
| `episodes` | 400 | Jumlah episode training |
| `alpha` | 0.1 | Learning rate |
| `gamma` | 0.95 | Discount factor |
| `epsilon` awal | 1.0 | Masih banyak eksplorasi |
| `epsilon_min` | 0.05 | Eksplorasi minimum |
| `epsilon_decay` | 0.985 | Epsilon berkurang tiap episode |
| `max_steps` | 100 | Batas langkah per episode |
| `seed` | 123 | Reproducibility |

## Hasil terakhir (`results/metrics.json`)

| Metrik | Hasil |
|---|---|
| Episode training | 400 |
| Sukses pertama | episode **14** |
| Tingkat sukses 100 episode terakhir | **100%** |
| Rata-rata langkah (100 episode terakhir, sukses) | **14.84** |
| Evaluasi greedy | **sukses**, **14 langkah** |
| Jalur terpendek BFS | **14 langkah** |
| Total reward greedy | **87** (`100 − 13`) |

Kebijakan greedy hasil belajar sudah menemukan jalur **optimal** (14 langkah),
sama dengan jalur terpendek BFS.

## File hasil training

| File | Isi |
|---|---|
| `results/metrics.json` | Ringkasan metrik dan hyperparameter |
| `results/q_table.npy` | Tabel Q hasil belajar (64 × 4) |
| `results/history.csv` | Log per episode (reward, langkah, sukses, epsilon, TD error) |
| `results/policy.csv` | Aksi terbaik dan `max Q` per sel |
| `results/learning_curve.png` | Kurva reward dan tingkat sukses |
| `results/policy_grid.png` | Heatmap nilai Q + panah kebijakan |
| `results/learned_path.png` | Jalur hasil kebijakan greedy |
| `results/maze_layout.png` | Gambar labirin |
| `results/rl_loop.png` | Diagram interaksi agent–environment |
| `results/demo_agent.gif` | Animasi agent menjalani jalur |

## Posisi Q-Learning dibanding algoritma lain

| Algoritma | Ide inti |
|---|---|
| **Q-Learning** | Tabel Q(s,a), update Bellman, untuk state/aksi diskret |
| **DQN** | Q-Learning + neural network untuk state kompleks/gambar |
| **PPO** | Policy gradient; update kebijakan dibatasi agar stabil |
| **DDPG** | Actor-Critic untuk aksi kontinu |
| **TD3** | Penyempurnaan DDPG (2 critic, delayed update) |
| **SAC** | Actor-Critic + entropy untuk eksplorasi dan stabilitas |

Q-Learning adalah fondasi konseptual untuk DQN dan metode value-based lainnya.

## Catatan

- Proyek ini dibuat di folder terpisah dan **tidak menyentuh** proyek A\*
  di `~/Documents/tugas robot`.
- Semua hasil dapat direproduksi dengan `--seed 123`.
