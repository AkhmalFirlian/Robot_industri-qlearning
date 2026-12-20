# Naskah Presentasi — Q-Learning

Dokumen ini berisi poin bicara untuk setiap slide di
`ppt/Q_Learning_Presentasi.pptx` (13 slide, versi sederhana).

## Slide 1 — Cover
- Perkenalkan judul: **Q-Learning — belajar navigasi otonom lewat trial-and-error**.
- Tugas kelompok mata kuliah Robot Industri.
- Sampaikan bahwa ada dua demo: labirin 8×8 dan TurtleBot3 di Gazebo.

## Slide 2 — Apa Itu Reinforcement Learning?
- RL adalah cabang AI di mana agent belajar dari **interaksi** dengan environment.
- Tidak ada label jawaban benar; agent hanya menerima **reward**.
- Tujuan: memaksimalkan total reward, bukan sekadar reward sesaat.
- Alur: agent memilih aksi → environment memberi state baru dan reward →
  agent memperbaiki keputusan berikutnya.

## Slide 3 — Konsep Dasar MDP
- Masalah RL diformalkan sebagai **Markov Decision Process**.
- Komponennya: state, action, reward, policy, dan value.
- Di labirin: state = sel, aksi = 4 arah, reward = +100/-1/-5.
- Policy = aturan memilih aksi; nilai Q membantu memilih aksi terbaik.

## Slide 4 — Ide Dasar Q-Learning
- Q(s, a) = perkiraan total reward jika berada di state `s` lalu memilih aksi `a`.
- Semua nilai disimpan dalam **Q-table** (state × aksi).
- Q-Learning bersifat model-free dan off-policy.
- Setelah belajar, pilih aksi dengan nilai Q tertinggi (greedy).

## Slide 5 — Rumus Update Q-Learning
- Tuliskan rumus:
  `Q(s,a) ← Q(s,a) + α [r + γ max Q(s′,a′) − Q(s,a)]`.
- Jelaskan singkat: α = learning rate, γ = discount factor, r = reward.
- Intuisi: nilai Q lama dikoreksi sedikit menuju nilai target yang lebih realistis.
- Jika state berikutnya goal (terminal), nilai masa depan = 0.

## Slide 6 — Eksplorasi vs Eksploitasi
- **Eksplorasi (ε)**: pilih aksi acak untuk mencoba hal baru.
- **Eksploitasi (1−ε)**: pilih aksi dengan Q tertinggi.
- Strategi **ε-greedy**: kadang mencoba, kadang memakai pengalaman.
- Nilai ε diturunkan perlahan tiap episode: awal banyak eksplorasi, akhir banyak
  eksploitasi.

## Slide 7 — Alur Kerja Q-Learning
- Siklus sederhana yang diulang terus:
  1. Agent berada di suatu state.
  2. Pilih aksi (acak atau Q tertinggi).
  3. Dapatkan reward dan state baru.
  4. Perbarui Q-table dengan rumus Bellman.
  5. Ulangi sampai goal.
- Inti: trial & error → reward → perbaiki keputusan berikutnya.
- Setelah ribuan percobaan, agent memilih jalur terbaik.

## Slide 8 — Studi Kasus: Labirin 8×8
- Tunjukkan peta labirin: S di kiri atas, G di kanan bawah.
- 64 state (49 sel bebas + 15 dinding), 4 aksi.
- Reward: -1 langkah, -5 menabrak dinding, +100 goal.
- Jalur terpendek BFS = 14 langkah, sebagai pembanding.

## Slide 9 — Hasil Training Labirin 8×8
- Kurva belajar menunjukkan reward naik dari negatif ke sekitar +85.
- Pada 100 episode terakhir: sukses 100%, rata-rata ±14,8 langkah.
- Evaluasi greedy: 14 langkah = jalur terpendek BFS.
- Q-table hanya 64 × 4 = 256 nilai.

## Slide 10 — Kebijakan dan Jalur Hasil Belajar
- Gambar kiri: warna = nilai Q, panah = aksi terbaik di setiap sel.
- Gambar kanan: jalur greedy 14 langkah dari S ke G.
- Tekankan: agent menemukan jalur optimal tanpa diberi tahu jalurnya,
  hanya belajar dari reward.

## Slide 11 — Q-Learning di TurtleBot3 + Peta
- Peta yang sama dengan proyek A*: `turtlebot3_world`.
- Grid kasar 24×26 (0.20 m/sel), 300 sel bebas.
- Empat rute dilatih terpisah: START→P1→P2→P3→P4.
- Hasil: P1 25, P2 17, P3 5, P4 15 langkah — semuanya sama dengan BFS terpendek
  dan berhasil dijalankan di Gazebo.
- Demo: robot mengikuti jalur hasil Q-table; RViz menampilkan peta, robot, jalur,
  dan LaserScan.

## Slide 12 — Kelebihan, Kekurangan, dan Perbandingan
- Kelebihan: sederhana, mudah dijelaskan, model-free, cukup untuk masalah kecil.
- Kekurangan: hanya untuk state/aksi diskret; tabel membesar jika state banyak;
  tidak cocok untuk input kontinu/gambar.
- Perbandingan singkat: DQN (Q-Learning + neural network), PPO (policy gradient),
  DDPG/TD3/SAC (actor-critic untuk aksi kontinu).

## Slide 13 — Kesimpulan & Demo
- Q-Learning belajar dari pengalaman dan reward melalui update Bellman.
- Labirin 8×8: jalur optimal 14 langkah.
- TurtleBot3 + peta A*: 4 goal sukses di Gazebo.
- Keterbatasan Q-table membuka jalan ke DQN, PPO, DDPG, TD3, dan SAC.
- Demo: Q-Learning di labirin 8×8, TurtleBot3 di Gazebo, visualisasi di RViz.
- Tutup dengan terima kasih dan sesi tanya jawab.

## Pertanyaan yang mungkin ditanya

**Apa bedanya Q-Learning dengan A*?**
A* mencari jalur langsung di peta dengan aturan pencarian; Q-Learning belajar nilai
aksi dari pengalaman dan reward.

**Apa bedanya Q-Learning dengan DQN?**
DQN memakai neural network sebagai pengganti Q-table, sehingga bisa menangani
state kontinu/gambar.

**Mengapa epsilon diturunkan?**
Agar agent tidak terus mencoba aksi acak setelah pengetahuannya cukup.

**Apakah Q-Learning bisa untuk robot nyata?**
Bisa untuk state diskret. Untuk kontrol kontinu perlu diskretisasi atau beralih
ke DDPG/TD3/SAC.
