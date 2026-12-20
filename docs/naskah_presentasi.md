# Naskah Presentasi — Q-Learning

Dokumen ini berisi poin bicara untuk setiap slide di
`ppt/Q_Learning_Presentasi.pptx`.

## Slide 1 — Cover
- Perkenalkan judul: **Q-Learning — Reinforcement Learning untuk Menyelesaikan Labirin**.
- Tugas kelompok mata kuliah Robot Industri.
- Sampaikan bahwa demo yang dibuat adalah implementasi tabular Q-Learning dari nol
  pada labirin 8×8.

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
- Pada proyek ini ε dimulai dari 1.0 lalu turun 0.985 tiap episode hingga minimum 0.05.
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

## Slide 12 — Q-Learning di TurtleBot3 + Peta TurtleBot3 World
- Tunjukkan peta `turtlebot3_world` yang sama dengan proyek A*.
- Grid kasar 24×26 (resolusi 0.20 m), 300 sel bebas, inflasi radius robot.
- Empat leg dilatih masing-masing: START→P1 (25 langkah), P1→P2 (17),
  P2→P3 (6), P3→P4 (19) — semuanya sama dengan jalur terpendek BFS.
- Eksekusi di Gazebo memakai node `tb3_qlearning_nav` dengan pure pursuit.
- Tunjukkan perintah: `ros2 launch tb3_qlearning_nav qlearning_nav.launch.py
  sim:=true autostart:=true`.
- Hasil uji: keempat goal SUCCEEDED; log di
  `results_map/turtlebot_mission_log.csv`.

## Slide 13 — Kelebihan, Kekurangan, dan Perbandingan
- Kelebihan: sederhana, interpretable, model-free, cukup untuk masalah diskret kecil.
- Kekurangan: hanya untuk state/aksi diskret, tabel membesar jika state banyak,
  kurang cocok untuk input kontinu/gambar.
- Perbandingan singkat:
  - DQN = Q-Learning + neural network.
  - PPO = policy gradient yang stabil.
  - DDPG/TD3/SAC = actor-critic untuk aksi kontinu.
- Q-Learning adalah fondasi konseptual bagi banyak algoritma value-based.

## Slide 14 — Kesimpulan & Demo
- Q-Learning belajar dari pengalaman dan reward melalui update Bellman.
- Pada labirin 8×8, agent berhasil menemukan jalur optimal 14 langkah.
- Pada TurtleBot3 + peta A*, keempat goal berhasil dieksekusi di Gazebo.
- Keterbatasan Q-table membuka jalan ke DQN, PPO, DDPG, TD3, dan SAC.
- Demo: jalankan `python3 -m qlearning.train`, `python3 -m qlearning.train_map`,
  atau `ros2 launch tb3_qlearning_nav qlearning_nav.launch.py sim:=true autostart:=true`.
- Tutup dengan terima kasih dan sesi tanya jawab.

## Pertanyaan yang mungkin ditanya

**Kenapa α = 0.1 dan γ = 0.95?**
α 0.1 memberi update stabil; γ 0.95 membuat reward goal tetap bernilai cukup besar
meski jalurnya 14 langkah (0.95^14 ≈ 0.49).

**Apa bedanya Q-Learning dengan DQN?**
DQN mengganti Q-table dengan neural network sehingga bisa menangani state
kontinu/gambar, tetapi prinsip update target Bellman-nya sama.

**Mengapa epsilon diturunkan?**
Agar agent tidak terus-menerus mencoba aksi acak setelah pengetahuannya cukup;
eksplorasi besar di awal, eksploitasi besar di akhir.

**Apakah Q-Learning bisa untuk robot nyata?**
Untuk robot dengan state diskret bisa. Untuk kontrol kontinu seperti kecepatan
roda, perlu diskretisasi atau beralih ke DDPG/TD3/SAC.
