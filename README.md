# Tugas Q-Learning — Reinforcement Learning

Proyek terpisah untuk tugas kelompok **Reinforcement Learning: Q-Learning**.
Proyek A\* lama di `~/Documents/tugas robot` **tidak diubah**.

Isi proyek ini:

- Implementasi **tabular Q-Learning** dari nol (Python + NumPy).
- Lingkungan **labirin 8×8** (state diskret, 4 aksi).
- Training, evaluasi, dan visualisasi hasil.
- **Presentasi PPT** 13 slide (versi sederhana): `ppt/Q_Learning_Presentasi.pptx` (naskah: `docs/naskah_presentasi.md`).
- Naskah presentasi: `docs/naskah_presentasi.md`.
- Unit test: 24 test.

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
├── maps/                 # salinan peta turtlebot3_world dari proyek A*
│   ├── turtlebot3_world.yaml
│   └── turtlebot3_world.pgm
├── config/
│   └── waypoints_demo.csv
├── results/              # Hasil training gridworld 8x8
├── results_map/          # Hasil Q-Learning pada peta TurtleBot3 World
├── docs/
│   └── naskah_presentasi.md
├── ppt/
│   └── Q_Learning_Presentasi.pptx
├── scripts/
│   └── generate_ppt.py   # Generator PPT via LibreOffice UNO
├── ros2_ws/              # Paket ROS 2 tb3_qlearning_nav (Gazebo + RViz)
├── env.sh                # source ROS 2 Jazzy + TurtleBot3 + paket Q-Learning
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

## Menjalankan di TurtleBot3 + peta TurtleBot3 World

Q-Learning juga diterapkan pada **peta yang sama dengan proyek A***:
`maps/turtlebot3_world.yaml` + `maps/turtlebot3_world.pgm` (salinan identik dari
peta proyek A* / paket `turtlebot3_navigation2`).

### Cara kerja

1. Peta occupancy grid di-inflate sesuai radius TurtleBot3 Burger
   (`0.105 m + 0.02 m`).
2. Peta di-downsample 4× menjadi grid kasar **24×26** dengan resolusi **0.20 m**
   (300 sel bebas).
3. Setiap leg misi dilatih Q-table-nya sendiri:
   `START → P1 → P2 → P3 → P4` (waypoint demo yang sama dengan proyek A*).
4. ROS 2 node `tb3_qlearning_nav` me-rollout kebijakan greedy Q-table menjadi
   path dunia, menghaluskan path, lalu TurtleBot3 mengikutinya dengan
   pure-pursuit di Gazebo. RViz menampilkan `/map` dan `/qlearning_path`.

### Training Q-Learning pada peta

```bash
cd ~/Documents/tugas_qlearning
python3 -m qlearning.train_map
```

Perintah ini menghasilkan `results_map/` dan menyalin Q-table ke
`ros2_ws/src/tb3_qlearning_nav/data/q_tables.npz`.

Hasil training peta (`results_map/metrics.json`):

| Leg | Rute | Langkah Q-Learning | Langkah terpendek (BFS) | Sukses 100 episode terakhir |
|---|---|---:|---:|---:|
| P1 | START → (2.00, 0.50) | 25 | 25 | 100% |
| P2 | P1 → (0.00, 1.90) | 17 | 17 | 100% |
| P3 | P2 → (-1.00, 1.75) | 5 | 5 | 100% |
| P4 | P3 → (-2.25, -0.05) | 15 | 15 | 100% |

File hasil: `results_map/map_route.png` (rute 4 goal di peta),
`results_map/map_policy.png` (kebijakan Q-Learning),
`results_map/map_learning_curves.png` (kurva belajar),
`results_map/ros_architecture.png` (diagram alur ROS 2), dan
`results_map/turtlebot_mission_log.csv` (log uji Gazebo: semua goal SUCCEEDED).

### Build ROS 2 workspace (sekali)

```bash
cd ~/Documents/tugas_qlearning
source /opt/ros/jazzy/setup.bash
source ~/turtlebot3_ws/install/setup.bash
cd ros2_ws
colcon build --symlink-install
```

### Menjalankan demo TurtleBot3 di Gazebo

```bash
cd ~/Documents/tugas_qlearning
source env.sh

# Demo langsung: START → P1 → P2 → P3 → P4 (tanpa klik)
ros2 launch tb3_qlearning_nav qlearning_nav.launch.py \
  sim:=true autostart:=true
```

Tambahkan `gui:=true` untuk melihat Gazebo 3D, atau `rviz:=false` jika hanya
ingin menjalankan simulasi headless.

Untuk satu goal lewat RViz, jalankan tanpa `autostart` lalu pilih **2D Goal
Pose** di dekat salah satu goal terlatih (P1–P4):

```bash
ros2 launch tb3_qlearning_nav qlearning_nav.launch.py sim:=true
```

Catatan:
- Untuk `autostart:=true`, misi dimulai dari pose awal `(-2.0, -0.5)`.
- Topik penting: `/qlearning_path` (path Q-Learning), `/qlearning_status`
  (JSON status), `/map`, `/cmd_vel`.
- Log misi: `qlearning_mission_log_<timestamp>.csv` (bisa diatur via `log_dir:=...`).
- Gazebo dapat memakai `gui:=true`; RViz menampilkan peta, robot, dan path.

### Hasil uji Gazebo

Uji headless dengan `autostart:=true` berhasil untuk keempat goal:
`P1 SUCCEEDED (25 langkah, 4.52 m)`, `P2 SUCCEEDED (17 langkah, 2.69 m)`,
`P3 SUCCEEDED (5 langkah, 1.09 m)`, `P4 SUCCEEDED (15 langkah, 2.30 m)`.
Log lengkap ada di `results_map/turtlebot_mission_log.csv`.

### Mengubah atau membuat waypoint sendiri

Koordinat goal ada di file CSV:

```text
ros2_ws/src/tb3_qlearning_nav/config/waypoints_demo.csv
```

Format:

```csv
name,x,y,yaw_rad
P1,2.0,0.5,2.5299
P2,0.0,1.9,-2.9901
P3,-1.0,1.75,-2.1795
P4,-2.25,-0.05,0.1288
```

- `x`, `y` = koordinat di frame `map` (meter).
- `yaw_rad` = arah hadap akhir (opsional; boleh 0).
- Urutan baris = urutan misi. Titik awal default `(-2.0, -0.5)`.
- Pilih titik di area putih peta, tidak terlalu dekat dinding/tiang.
- Ada salinan kedua di `config/waypoints_demo.csv` yang dipakai training default;
  samakan isinya:

```bash
cd ~/Documents/tugas_qlearning
nano ros2_ws/src/tb3_qlearning_nav/config/waypoints_demo.csv
cp ros2_ws/src/tb3_qlearning_nav/config/waypoints_demo.csv config/waypoints_demo.csv
```

Setelah mengubah CSV, **wajib training ulang** karena Q-table terikat pada
pasangan start–goal lama:

```bash
python3 -m qlearning.train_map
# jika rute baru panjang dan belum optimal:
# python3 -m qlearning.train_map --episodes 2000
```

Perintah ini otomatis menyalin `q_tables.npz` ke paket ROS, jadi tidak perlu
`colcon build` ulang. Hentikan simulasi lama, lalu jalankan lagi:

```bash
source env.sh
ros2 launch tb3_qlearning_nav qlearning_nav.launch.py \
  sim:=true autostart:=true
```

Kalau ingin memakai nama file lain:

```bash
python3 -m qlearning.train_map --waypoints config/waypoints_custom.csv
ros2 launch tb3_qlearning_nav qlearning_nav.launch.py \
  sim:=true autostart:=true \
  waypoints_file:=$PWD/config/waypoints_custom.csv
```

Batas kemampuan saat ini:
- `2D Goal Pose` di RViz hanya bekerja untuk goal yang sudah dilatih (`P1`–`P4`).
- Q-Learning tidak seperti A*: tidak bisa merencanakan goal baru tanpa training
  ulang karena menggunakan Q-table tabular.

### Mencari koordinat goal

1. **Klik di RViz** dengan tool **Publish Point**, lalu lihat hasilnya:
   ```bash
   source env.sh
   ros2 topic echo /clicked_point
   ```
   Nilai `point.x` dan `point.y` adalah koordinat di frame `map`.
2. **Lihat `results_map/map_route.png`** — gambar punya sumbu `x (m)` dan `y (m)`.
3. **Cek titik bebas atau terhalang** sebelum training:
   ```bash
   cd ~/Documents/tugas_qlearning
   python3 - <<'EOF'
   from qlearning.map_env import MapGridWorld

   env = MapGridWorld("maps/turtlebot3_world.yaml")
   for x, y in [(2.0, 0.5), (0.0, 1.9), (-1.0, 2.0)]:
       state = env.world_to_state(x, y)
       r, c = env.state_to_cell(state)
       status = "BEBAS" if env.is_free(state) else "DINDING/TERHALANG"
       cx, cy = env.state_to_world(state)
       print(f"({x:.2f}, {y:.2f}) -> sel ({r},{c}) {status}, pusat ({cx:.2f}, {cy:.2f})")
   EOF
   ```
4. **Lihat posisi robot saat ini**:
   ```bash
   ros2 run tf2_ros tf2_echo map base_footprint
   ```

### Apa yang terjadi saat training

Training Q-Learning di proyek ini berjalan **offline di Python**, bukan di
Gazebo. Untuk setiap leg:

- Q-table `624 × 4` diinisialisasi nol.
- 1200 episode trial-and-error di grid kasar 24×26; tiap langkah memilih aksi
  ε-greedy, mendapat reward (`-1` langkah, `-5` dinding, `+100` goal), lalu
  update Bellman:
  `Q(s,a) ← Q(s,a) + α [r + γ max Q(s′,a′) − Q(s,a)]`.
- Setelah tiap episode ε diturunkan (`×0.992`, minimum `0.02`).
- Setelah training, kebijakan greedy dievaluasi dan dibandingkan dengan BFS.

Output training hanya muncul sebagai ringkasan di terminal dan file di
`results_map/` (`map_learning_curves.png`, `map_route.png`, `map_policy_*.png`,
`history.csv`, `metrics.json`, `q_tables.npz`). Saat misi ROS berjalan,
Q-table sudah dibekukan (tidak belajar lagi): node hanya me-rollout kebijakan
greedy menjadi jalur lalu robot mengikuti jalur dengan pure-pursuit.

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
