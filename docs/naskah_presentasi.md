# Naskah Presentasi — Q-Learning

Dokumen ini berisi poin bicara untuk setiap slide di
`ppt/Q_Learning_Presentasi.pptx`.

## Slide 1 — Cover
- Perkenalkan judul: **Q-Learning — dari labirin 8×8 ke TurtleBot3 World di Gazebo**.
- Tugas kelompok mata kuliah Robot Industri.
- Sampaikan bahwa demo dibuat dengan tabular Q-Learning dari nol (Python + ROS 2).

## Slide 2 — Apa Itu Reinforcement Learning?
- RL adalah cabang AI di mana agent belajar dari **interaksi** dengan environment.
- Berbeda dengan supervised learning, tidak ada label jawaban benar; agent hanya
  menerima **reward**.
- Tujuan akhirnya bukan sekadar reward sesaat, tetapi **total reward jangka panjang**.
- Alur: agent memilih aksi → environment memberi state baru dan reward → agent
  memperbaiki keputusan berikutnya.

## Slide 3 — Kerangka Masalah: MDP
- Masalah RL diformalkan sebagai **Markov Decision Process**.
- Komponennya: state, action, reward, policy, dan value.
- Di labirin kita: state = sel (baris, kolom), aksi = 4 arah, reward = +100/-1/-5.
- Policy adalah aturan memilih aksi; Q-Learning mencari policy terbaik lewat nilai Q.

## Slide 4 — Ide Dasar Q-Learning
- Q(s, a) adalah perkiraan total reward jika berada di state `s` lalu memilih aksi `a`.
- Semua nilai disimpan dalam **Q-table** berukuran jumlah state × jumlah aksi.
- Q-Learning bersifat **model-free** (tidak perlu model transisi) dan **off-policy**
  (target memakai aksi terbaik `max Q`, bukan aksi yang benar-benar diambil).
- Setelah belajar, kita memilih aksi dengan nilai Q tertinggi (kebijakan greedy).

## Slide 5 — Rumus Update Q-Learning
- Tuliskan rumus:
  `Q(s,a) ← Q(s,a) + α [r + γ max Q(s′,a′) − Q(s,a)]`.
- Jelaskan tiap simbol: α learning rate, γ discount factor, r reward, `max Q(s′,a′)`
  perkiraan reward masa depan, dan selisihnya disebut **TD error**.
- Intuisi: nilai Q lama dikoreksi sedikit (sebesar α) ke arah nilai target yang lebih
  realistis.
- Jika state berikutnya adalah goal (terminal), maka `max Q(s′,a′) = 0`.

## Slide 6 — Eksplorasi vs Eksploitasi
- **Eksplorasi (ε)**: pilih aksi acak untuk mencoba hal baru.
- **Eksploitasi (1−ε)**: pilih aksi dengan Q tertinggi.
- Strategi **ε-greedy**: dengan peluang ε eksplorasi, selain itu eksploitasi.
- Pada labirin 8×8: ε turun dari 1.0 ke 0.05 (decay 0.985 per episode).
- Pada peta TurtleBot3: ε turun dari 1.0 ke 0.02 (decay 0.992 per episode).
- Tujuannya: banyak eksplorasi di awal, lalu fokus memanfaatkan pengetahuan di akhir.

## Slide 7 — Algoritma Q-Learning
- Jelaskan pseudocode baris demi baris.
- Inisialisasi Q-table dengan nol.
- Untuk setiap episode: reset state, pilih aksi ε-greedy, amati reward dan state baru,
  perbarui satu sel Q, ulangi sampai terminal.
- Setelah episode selesai, turunkan ε.

## Slide 8 — Studi Kasus: Labirin 8×8
- Tunjukkan peta labirin: S di kiri atas, G di kanan bawah.
- 64 state (49 sel bebas + 15 dinding) dan 4 aksi.
- Reward: -1 langkah biasa, -5 menabrak dinding, +100 mencapai goal.
- Jalur terpendek hasil BFS adalah 14 langkah — ini menjadi pembanding hasil belajar.
- Karena state dan aksi berhingga, Q-table hanya 64 × 4 = 256 nilai.

## Slide 9 — Implementasi Program
- Proyek dibuat dengan Python + NumPy + Matplotlib, tanpa library RL berat.
- File utama: `env.py` (lingkungan), `agent.py` (Q-table & update), `train.py`
  (loop training), `visualize.py` (plot & GIF).
- Tunjukkan perintah menjalankan:
  `python3 -m qlearning.train`.
- Ada 24 unit test (`python3 -m pytest -q`) untuk memastikan environment dan
  rumus update benar.

## Slide 10 — Hasil Training
- Tunjukkan kurva belajar: reward meningkat dari negatif ke sekitar +85.
- Sukses pertama terjadi pada episode 14.
- Pada 100 episode terakhir, tingkat sukses 100% dengan rata-rata 14.84 langkah.
- Evaluasi greedy menghasilkan 14 langkah dan total reward 87 = 100 − 13,
  sama dengan jalur terpendek BFS.

## Slide 11 — Kebijakan dan Jalur Hasil Belajar
- Gambar kiri: heatmap `max Q(s,a)` dan panah aksi terbaik di setiap sel.
- Gambar kanan: jalur yang dihasilkan kebijakan greedy, 14 langkah dari S ke G.
- Tekankan bahwa agent menemukan jalur optimal tanpa diberi tahu peta jalur;
  ia hanya belajar dari reward.

## Slide 12 — Training Q-Learning pada Peta (Offline)
- Peta yang sama dengan proyek A*: `turtlebot3_world.yaml` + `.pgm`.
- Occupancy grid di-inflate sesuai radius robot `0.105 + 0.02 m`, lalu
  di-downsample 4× menjadi grid 24×26 (0.20 m/sel, 300 sel bebas).
- Satu Q-table per leg: START→P1→P2→P3→P4.
- Training offline di Python: 1200 episode per leg, α = 0.1, γ = 0.97,
  ε 1.0 → 0.02 (decay 0.992).
- Reward: -1 langkah, -5 dinding, +100 goal. Update Bellman per aksi.
- Output: `q_tables.npz`, `map_route.png`, `map_policy_*.png`,
  `map_learning_curves.png`, `history.csv`, `metrics.json`.
- Tekankan: training tidak memakai Gazebo; Q-table dibekukan saat misi.

## Slide 13 — Q-Learning di TurtleBot3 + Peta TurtleBot3 World
- Tunjukkan peta `turtlebot3_world` yang sama dengan proyek A*.
- Empat leg dilatih masing-masing: START→P1 (25 langkah), P1→P2 (17),
  P2→P3 (5), P3→P4 (15) — semuanya sama dengan jalur terpendek BFS.
- Eksekusi di Gazebo memakai node `tb3_qlearning_nav` dengan pure pursuit.
- Tunjukkan perintah: `ros2 launch tb3_qlearning_nav qlearning_nav.launch.py
  sim:=true autostart:=true`.
- Hasil uji: keempat goal SUCCEEDED; log di
  `results_map/turtlebot_mission_log.csv`.

## Slide 14 — Arsitektur Sistem ROS 2: Training → Navigasi
- Jelaskan alur diagram: peta → training offline → `q_tables.npz` →
  `qlearning_navigator` → `/cmd_vel` → Gazebo → `/scan`, `/tf` → RViz.
- Topik utama: `/map`, `/qlearning_path`, `/qlearning_status`, `/cmd_vel`.
- Kontrol: pure pursuit lookahead 0.35 m, max 0.15 m/s, toleransi goal 0.08 m,
  final yaw alignment, jeda 1 s antar goal.
- Perbaikan RViz: frame TF tanpa leading slash (`base_scan`) dan OccupancyGrid
  disusun bottom-up (`flipud`) agar peta sejajar LaserScan.
- Hanya boleh ada satu simulasi berjalan agar tidak ada dua sumber `/tf` dan `/scan`.

## Slide 15 — Mengubah Waypoint & Mencari Koordinat
- File CSV: `ros2_ws/src/tb3_qlearning_nav/config/waypoints_demo.csv`
  (salinan training di `config/waypoints_demo.csv`).
- Format `name,x,y,yaw_rad`; urutan baris = urutan misi.
- Mencari koordinat:
  - RViz tool **Publish Point** → `ros2 topic echo /clicked_point`.
  - Lihat sumbu x/y di `results_map/map_route.png`.
  - Cek titik bebas dengan `MapGridWorld.is_free()`.
  - Posisi robot: `ros2 run tf2_ros tf2_echo map base_footprint`.
- Alur: edit CSV → `python3 -m qlearning.train_map` (opsional `--episodes 2000`)
  → `q_tables.npz` otomatis tersalin → jalankan ulang launch.
- Catatan: goal harus di area putih; 2D Goal Pose hanya untuk goal terlatih;
  berbeda dengan A*, Q-Learning wajib training ulang untuk goal baru.

## Slide 16 — Kelebihan, Kekurangan, dan Perbandingan
- Kelebihan: sederhana, interpretable, model-free, cukup untuk masalah diskret kecil.
- Kekurangan: hanya untuk state/aksi diskret, tabel membesar jika state banyak,
  kurang cocok untuk input kontinu/gambar.
- Perbandingan singkat:
  - DQN = Q-Learning + neural network.
  - PPO = policy gradient yang stabil.
  - DDPG/TD3/SAC = actor-critic untuk aksi kontinu.
- Q-Learning adalah fondasi konseptual bagi banyak algoritma value-based.

## Slide 17 — Kesimpulan & Demo
- Q-Learning belajar dari pengalaman dan reward melalui update Bellman.
- Pada labirin 8×8, agent berhasil menemukan jalur optimal 14 langkah.
- Pada TurtleBot3 + peta A*, keempat goal berhasil dieksekusi di Gazebo.
- Waypoint dapat diubah lewat CSV lalu training ulang.
- Keterbatasan Q-table membuka jalan ke DQN, PPO, DDPG, TD3, dan SAC.
- Demo: `python3 -m qlearning.train`, `python3 -m qlearning.train_map`,
  atau `ros2 launch tb3_qlearning_nav qlearning_nav.launch.py sim:=true autostart:=true`.
- Tutup dengan terima kasih dan sesi tanya jawab.

## Pertanyaan yang mungkin ditanya

**Kenapa α = 0.1, γ = 0.95 (labirin) dan γ = 0.97 (peta)?**
α 0.1 memberi update stabil. γ 0.95 membuat reward goal tetap cukup besar untuk
jalur 14 langkah (0.95^14 ≈ 0.49), sedangkan γ 0.97 dipakai di peta karena jalur
antargoal bisa sampai 25 langkah (0.97^25 ≈ 0.47).

**Apa bedanya Q-Learning dengan DQN?**
DQN mengganti Q-table dengan neural network sehingga bisa menangani state
kontinu/gambar, tetapi prinsip update target Bellman-nya sama.

**Mengapa epsilon diturunkan?**
Agar agent tidak terus-menerus mencoba aksi acak setelah pengetahuannya cukup;
eksplorasi besar di awal, eksploitasi besar di akhir.

**Apakah Q-Learning bisa untuk robot nyata?**
Untuk robot dengan state diskret bisa. Untuk kontrol kontinu seperti kecepatan
roda, perlu diskretisasi atau beralih ke DDPG/TD3/SAC.
