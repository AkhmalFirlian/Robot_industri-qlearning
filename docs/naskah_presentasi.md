# Naskah Presentasi Q-Learning (Sederhana)

Naskah ini untuk 13 slide di `ppt/Q_Learning_Presentasi.pptx`.
Kalimat di dalam tanda kutip bisa langsung diucapkan dengan bahasa sendiri.

Total durasi: ±8–10 menit.

---

## Slide 1 — Cover (±30 detik)

**Inti:** Perkenalkan topik.

**Ucapkan:**
> Selamat pagi/siang. Kami dari kelompok [nama kelompok]. Hari ini kami akan
> menjelaskan Q-Learning, salah satu algoritma Reinforcement Learning. Kita
> akan mulai dari konsep dasar, lalu melihat contoh di labirin 8×8 dan robot
> TurtleBot3 di Gazebo.

**Transisi:** "Kita mulai dari pengertian Reinforcement Learning."

---

## Slide 2 — Apa Itu Reinforcement Learning? (±1 menit)

**Inti:** Agent belajar dari pengalaman dan reward.

**Ucapkan:**
> Reinforcement Learning adalah cara AI belajar dari pengalaman. Agent mencoba
> suatu aksi, lalu environment memberi reward. Kalau reward-nya bagus, aksi itu
> diulang. Kalau jelek, agent belajar menghindarinya. Tujuannya mendapatkan
> total reward yang banyak.

**Tunjuk:** diagram Agent ↔ Environment (aksi, state, reward).

**Transisi:** "Untuk mempelajarinya, kita pakai kerangka bernama MDP."

---

## Slide 3 — Konsep Dasar MDP (±1 menit)

**Inti:** Lima istilah dasar.

**Ucapkan:**
> MDP punya lima komponen. State adalah posisi agent. Action adalah pilihan
> aksi. Reward adalah nilai setelah aksi. Policy adalah aturan memilih aksi.
> Value adalah perkiraan reward masa depan. Di labirin, state = sel, aksi =
> atas/bawah/kiri/kanan.

**Tunjuk:** lima kartu STATE, ACTION, REWARD, POLICY, VALUE.

**Transisi:** "Sekarang kita masuk ke inti Q-Learning."

---

## Slide 4 — Ide Dasar Q-Learning (±1 menit)

**Inti:** Q(s,a) dan Q-table.

**Ucapkan:**
> Q-Learning memberi nilai pada setiap state dan aksi. Nilai itu disebut Q(s,a):
> perkiraan total reward kalau agent berada di state s dan memilih aksi a.
> Semua nilai disimpan di Q-table. Setelah belajar, agent memilih aksi dengan
> nilai Q paling tinggi.

**Tunjuk:** contoh Q-table di kanan.

**Transisi:** "Nilai Q ini diperbarui dengan satu rumus utama."

---

## Slide 5 — Rumus Update Q-Learning (±1 menit)

**Inti:** Rumus Bellman.

**Ucapkan:**
> Rumusnya: Q(s,a) diperbarui dengan menambahkan alpha dikali reward ditambah
> gamma kali nilai terbaik berikutnya, dikurangi nilai Q sekarang. Alpha
> mengatur kecepatan belajar. Gamma mengatur seberapa penting reward masa
> depan. Intinya, nilai Q lama dikoreksi sedikit ke arah nilai yang lebih
> realistis.

**Tunjuk:** rumus besar, lalu kartu alpha, gamma, dan target.

**Transisi:** "Selain belajar, agent juga harus berani mencoba hal baru."

---

## Slide 6 — Eksplorasi vs Eksploitasi (±1 menit)

**Inti:** ε-greedy.

**Ucapkan:**
> Ada dua perilaku saat belajar. Eksplorasi: memilih aksi acak untuk mencoba
> hal baru. Eksploitasi: memilih aksi dengan nilai Q tertinggi. Strategi
> epsilon-greedy memilih acak dengan peluang epsilon, dan memilih aksi terbaik
> dengan peluang sisanya. Nilai epsilon diturunkan perlahan, jadi awalnya
> banyak mencoba, lama-lama makin percaya pada pengalaman.

**Tunjuk:** kartu Eksplorasi dan Eksploitasi, lalu bar di bawah.

**Transisi:** "Kalau digabung, alur kerjanya seperti ini."

---

## Slide 7 — Alur Kerja Q-Learning (±1 menit)

**Inti:** Lima langkah berulang.

**Ucapkan:**
> Agent berada di suatu state. Lalu memilih aksi. Setelah aksi, dia dapat
> reward dan state baru. Q-table diperbarui dengan rumus tadi. Langkah ini
> diulang terus sampai agent mencapai goal. Intinya: trial and error, dapat
> reward, perbaiki keputusan.

**Tunjuk:** kartu nomor 1–5, lalu kalimat "Inti Q-Learning".

**Transisi:** "Kita lihat contoh pertama, labirin 8×8."

---

## Slide 8 — Studi Kasus: Labirin 8×8 (±1 menit)

**Inti:** Environment sederhana.

**Ucapkan:**
> Labirinnya 8 kali 8. S adalah posisi awal, G adalah tujuan, kotak hitam
> adalah dinding. Ada 64 state dan 4 aksi. Reward-nya: -1 setiap langkah, -5
> kalau menabrak dinding, dan +100 kalau mencapai goal. Jalur terpendek
> hasil BFS adalah 14 langkah, ini hanya untuk pembanding.

**Tunjuk:** peta labirin dan poin-poin di kanan.

**Transisi:** "Sekarang kita lihat hasil trainingnya."

---

## Slide 9 — Hasil Training Labirin 8×8 (±1 menit)

**Inti:** Agent berhasil belajar.

**Ucapkan:**
> Kurva ini menunjukkan reward naik dari negatif menjadi sekitar +85. Pada 100
> episode terakhir, agent sukses 100% dengan rata-rata sekitar 14,8 langkah.
> Saat diuji, agent mencapai goal dalam 14 langkah, sama dengan jalur terpendek
> BFS. Jadi Q-Learning berhasil menemukan jalur optimal.

**Tunjuk:** kurva belajar dan kartu metrik (14 langkah, 100%).

**Transisi:** "Ini bentuk kebijakan dan jalur yang dipelajari."

---

## Slide 10 — Kebijakan dan Jalur Hasil Belajar (±45 detik)

**Inti:** Visualisasi kebijakan.

**Ucapkan:**
> Gambar kiri menunjukkan nilai Q dan panah aksi terbaik di setiap sel. Gambar
> kanan adalah jalur yang dipilih agent, 14 langkah dari start ke goal. Agent
> menemukan jalur ini sendiri hanya dari reward, tanpa diberi tahu jalurnya.

**Tunjuk:** panah di gambar kiri dan garis jalur di gambar kanan.

**Transisi:** "Setelah labirin, kita coba ke TurtleBot3 di Gazebo."

---

## Slide 11 — Q-Learning di TurtleBot3 + Peta (±1,5 menit)

**Inti:** Penerapan pada peta dan robot.

**Ucapkan:**
> Kita memakai peta turtlebot3_world, sama seperti proyek A*. Peta diubah
> menjadi grid 24 kali 26 dengan ukuran sel 0,2 meter. Ada empat rute yang
> dilatih terpisah: start ke P1, P1 ke P2, P2 ke P3, dan P3 ke P4. Hasilnya,
> P1 25 langkah, P2 17, P3 5, dan P4 15. Semuanya sama dengan jalur terpendek
> dan berhasil dijalankan di Gazebo. Di RViz kita bisa melihat peta, robot,
> jalur, dan LaserScan.

**Tunjuk:** gambar rute, tabel hasil, dan kotak demo.

**Catatan:** A* mencari jalur langsung dengan aturan pencarian; Q-Learning
belajar dari pengalaman dan reward. Petanya sama, caranya berbeda.

**Transisi:** "Setelah melihat hasilnya, kita lihat kelebihan dan kekurangannya."

---

## Slide 12 — Kelebihan, Kekurangan, dan Perbandingan (±1 menit)

**Inti:** Penilaian singkat.

**Ucapkan:**
> Kelebihan Q-Learning: sederhana, mudah dipahami, dan tidak butuh model
> lingkungan. Kekurangannya: hanya cocok untuk state dan aksi yang sedikit dan
> diskret. Kalau state-nya banyak atau kontinu, Q-table jadi terlalu besar.
> Karena itu muncul DQN, PPO, DDPG, TD3, dan SAC.

**Tunjuk:** kartu Kelebihan/Kekurangan dan baris Q-Learning di tabel.

**Transisi:** "Kita masuk ke kesimpulan."

---

## Slide 13 — Kesimpulan & Demo (±1 menit)

**Inti:** Penutup.

**Ucapkan:**
> Kesimpulannya, Q-Learning belajar dari pengalaman dan reward. Di labirin 8×8
> agent menemukan jalur optimal 14 langkah. Di TurtleBot3, keempat goal
> berhasil dicapai di Gazebo. Untuk demo, ada labirin 8×8 di Python dan
> TurtleBot3 di Gazebo dengan RViz. Sekian dan terima kasih.

**Tunjuk:** tiga kartu statistik (14 langkah, 4/4 goal, 100%) dan kartu Demo.

---

## Tanya Jawab Singkat

**Bedanya Q-Learning dengan A\*?**
> A* mencari jalur langsung di peta. Q-Learning belajar nilai aksi dari
> pengalaman dan reward.

**Bedanya dengan DQN?**
> DQN memakai neural network sebagai pengganti Q-table, supaya bisa menangani
> state yang kompleks.

**Kenapa epsilon diturunkan?**
> Supaya agent tidak terus mencoba aksi acak, dan mulai memakai pengalaman
> terbaiknya.

**Bisa untuk robot nyata?**
> Bisa untuk state diskret. Untuk kontrol kontinu perlu diskretisasi atau
> beralih ke DDPG, TD3, atau SAC.
