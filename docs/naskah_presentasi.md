# Naskah Presentasi Q-Learning — Lengkap per Slide

Dokumen ini adalah **naskah bicara** untuk 13 slide di
`ppt/Q_Learning_Presentasi.pptx`.

Cara pakai:
- Teks di dalam tanda kutip (`>`) bisa dibaca langsung, tapi sebaiknya tidak
  dihafal kata per kata — pahami poinnya lalu ucapkan dengan bahasa sendiri.
- Bagian **"Tunjuk di layar"** adalah petunjuk bagian yang perlu ditunjuk/di-highlight.
- Bagian **"Transisi"** adalah kalimat penghubung ke slide berikutnya.

Perkiraan total durasi: **±10–12 menit** + tanya jawab.

| Slide | Topik | Perkiraan waktu |
|---|---|---:|
| 1 | Cover | 30 detik |
| 2 | Apa itu Reinforcement Learning? | 1 menit |
| 3 | Konsep dasar MDP | 1 menit |
| 4 | Ide dasar Q-Learning | 1 menit |
| 5 | Rumus update Q-Learning | 1 menit |
| 6 | Eksplorasi vs eksploitasi | 1 menit |
| 7 | Alur kerja Q-Learning | 1 menit |
| 8 | Studi kasus labirin 8×8 | 1 menit |
| 9 | Hasil training labirin 8×8 | 1 menit |
| 10 | Kebijakan & jalur hasil belajar | 45 detik |
| 11 | Q-Learning di TurtleBot3 + peta | 1,5 menit |
| 12 | Kelebihan, kekurangan, perbandingan | 1 menit |
| 13 | Kesimpulan & demo | 1 menit |

---

## Slide 1 — Cover (±30 detik)

**Tujuan:** membuka presentasi dan menyampaikan gambaran besar.

**Naskah yang diucapkan:**

> Selamat pagi/siang teman-teman. Kami dari kelompok [nama kelompok].
> Hari ini kami akan menjelaskan tentang **Q-Learning**, salah satu algoritma
> di dalam Reinforcement Learning.
>
> Kami akan mulai dari konsep dasarnya, lalu melihat contoh sederhana di labirin
> 8×8, dan terakhir penerapannya pada robot TurtleBot3 di simulasi Gazebo.
>
> Intinya, kita akan belajar bagaimana sebuah robot bisa menemukan jalur sendiri
> hanya dengan mencoba dan menerima reward — tanpa diberi tahu jalurnya.

**Tunjuk di layar:**
- Judul besar **Q-LEARNING**
- Subjudul "Dari labirin 8×8 ke TurtleBot3 World di Gazebo"

**Transisi:**
> Baik, kita mulai dari pertanyaan paling dasar: sebenarnya apa itu Reinforcement
> Learning?

---

## Slide 2 — Apa Itu Reinforcement Learning? (±1 menit)

**Tujuan:** menjelaskan konsep RL dengan bahasa sederhana.

**Naskah yang diucapkan:**

> Reinforcement Learning adalah cabang AI di mana sebuah **agent** belajar
> dari pengalaman berinteraksi dengan **environment**.
>
> Bedanya dengan belajar biasa: di sini tidak ada jawaban benar atau salah yang
> diberitahukan. Agent hanya tahu bahwa aksinya tadi mendapat **reward** atau
> tidak. Kalau reward-nya bagus, dia cenderung mengulangi aksi itu. Kalau
> reward-nya buruk, dia akan belajar menghindarinya.
>
> Tujuannya bukan sekadar mendapat reward sesaat, tapi mendapatkan **total
> reward yang banyak** selama menjalankan tugas.
>
> Contohnya seperti melatih hewan atau bermain game: coba aksi, lihat hasilnya,
> lalu perbaiki keputusan berikutnya.

**Tunjuk di layar:**
- Diagram: kotak **AGENT** → panah **aksi** → **ENVIRONMENT**
- Panah balik: **state baru + reward**
- Kotak hitam "Inti Reinforcement Learning"

**Transisi:**
> Untuk bisa mempelajari ini secara matematis, kita perlu kerangka atau istilah
> yang jelas. Kerangka itu namanya MDP.

---

## Slide 3 — Konsep Dasar MDP (±1 menit)

**Tujuan:** memperkenalkan 5 istilah dasar RL.

**Naskah yang diucapkan:**

> MDP singkatan dari **Markov Decision Process**. Ini adalah kerangka yang
> menjelaskan masalah RL. Ada lima komponen utama.
>
> Pertama, **State** — posisi atau keadaan agent saat ini. Di labirin nanti,
> state adalah sel tempat robot berada.
>
> Kedua, **Action** — pilihan yang bisa dilakukan agent. Di labirin kita ada
> empat: atas, bawah, kiri, kanan.
>
> Ketiga, **Reward** — nilai atau umpan balik setelah aksi dilakukan. Misalnya
> +100 kalau sampai tujuan, -1 kalau cuma berjalan biasa, -5 kalau menabrak
> dinding.
>
> Keempat, **Policy** — aturan atau strategi untuk memilih aksi. Inilah yang
> ingin dipelajari oleh agent.
>
> Kelima, **Value** — perkiraan seberapa besar total reward yang bisa didapat
> dari suatu state atau aksi. Nilai inilah yang disimpan oleh Q-Learning di
> Q-table.

**Tunjuk di layar:**
- Lima kartu: STATE, ACTION, REWARD, POLICY, VALUE
- Baris kotak penerapan di labirin
- Tulisan "Q-Learning tidak membutuhkan P (model-free)" — cukup disebut singkat

**Transisi:**
> Dengan istilah-istilah itu, sekarang kita masuk ke inti algoritmanya:
> Q-Learning.

---

## Slide 4 — Ide Dasar Q-Learning (±1 menit)

**Tujuan:** menjelaskan apa itu Q(s,a) dan Q-table.

**Naskah yang diucapkan:**

> Ide utama Q-Learning adalah memberi nilai pada setiap pasangan
> **state dan aksi**. Nilai itu disebut **Q(s, a)**.
>
> Q(s, a) artinya: "kalau saya berada di state s dan melakukan aksi a,
> kira-kira berapa total reward yang akan saya dapat nanti?"
>
> Semua nilai itu disimpan dalam sebuah tabel yang disebut **Q-table**.
> Barisnya adalah state, kolomnya adalah aksi. Di tabel kanan ini ada contoh
> ilustrasi: angka terbesar di setiap baris ditandai warna biru. Angka itu
> adalah aksi yang paling disarankan.
>
> Q-Learning disebut **model-free** karena agent tidak perlu tahu aturan
> lingkungan secara detail — dia belajar dari pengalaman. Setelah tabelnya
> belajar, agent tinggal memilih aksi dengan nilai Q paling tinggi. Itu yang
> disebut kebijakan greedy.

**Tunjuk di layar:**
- Kartu kanan: contoh Q-table
- Sorot angka yang di-highlight biru
- Poin "Setelah belajar: greedy = pilih Q terbesar"

**Transisi:**
> Pertanyaannya: bagaimana nilai Q itu diperbarui saat agent belajar?
> Ada satu rumus yang menjadi kuncinya.

---

## Slide 5 — Rumus Update Q-Learning (±1 menit)

**Tujuan:** menjelaskan rumus update Q-Learning secara intuitif, bukan
menghafal.

**Naskah yang diucapkan:**

> Ini rumus utama Q-Learning.
>
> Cara membacanya: **Q(s, a) panah Q(s, a) ditambah alpha dikali
> [r ditambah gamma dikali max Q(s', a') dikurangi Q(s, a)]**.
>
> Mari kita pecah pelan-pelan.
>
> `Q(s, a)` di kiri adalah nilai lama. `r` adalah reward yang baru saja didapat.
> `gamma` adalah diskon, seberapa penting reward di masa depan. `max Q(s', a')`
> adalah perkiraan nilai terbaik dari state berikutnya.
>
> Bagian `r + gamma × max Q(s', a')` disebut nilai target. Lalu kita kurangi
> dengan nilai Q yang sekarang. Selisih inilah yang disebut error. Alpha adalah
> kecepatan belajar — seberapa besar kita mengoreksi nilai lama.
>
> Intinya: nilai Q yang lama digeser sedikit ke arah nilai target yang lebih
> realistis. Kalau state berikutnya adalah goal atau terminal, maka nilai masa
> depannya nol.

**Tunjuk di layar:**
- Rumus besar di kotak biru tua
- Kartu α, γ, TD target
- Kartu kanan bawah: "Jika state berikutnya goal, max Q = 0"

**Transisi:**
> Tapi saat belajar, agent tidak boleh hanya memilih aksi yang sudah dia anggap
> bagus. Dia juga harus berani mencoba hal baru. Itulah gunanya eksplorasi.

---

## Slide 6 — Eksplorasi vs Eksploitasi (±1 menit)

**Tujuan:** menjelaskan konsep ε-greedy.

**Naskah yang diucapkan:**

> Ada dua pilihan perilaku saat agent belajar.
>
> Pertama, **eksplorasi**: agent memilih aksi secara acak untuk mencari
> kemungkinan jalur lain yang belum pernah dicoba. Ini penting di awal belajar,
> karena agent belum tahu apa-apa.
>
> Kedua, **eksploitasi**: agent memilih aksi dengan nilai Q tertinggi, memakai
> pengetahuan yang sudah didapat.
>
> Strategi yang dipakai adalah **epsilon-greedy**. Dengan peluang sebesar
> epsilon, agent memilih aksi acak. Dengan peluang sisanya, agent memilih aksi
> terbaik.
>
> Nilai epsilon ini diturunkan perlahan setiap episode. Jadi di awal hampir
> semua aksi dicoba acak, lama-lama agent makin percaya pada pengalamannya.
> Seperti belajar naik sepeda: awalnya coba-coba, nanti sudah terbiasa.

**Tunjuk di layar:**
- Kartu kiri EKSKPLORASI dan kartu kanan EKSPLOITASI
- Kalimat "Dengan peluang ε..." dan "Dengan peluang 1−ε..."
- Bar oranye sampai biru di bawah

**Transisi:**
> Kalau semua konsep itu digabung, alur kerja Q-Learning sebenarnya sederhana.

---

## Slide 7 — Alur Kerja Q-Learning (±1 menit)

**Tujuan:** merangkum seluruh proses menjadi 5 langkah mudah.

**Naskah yang diucapkan:**

> Ini siklus yang diulang terus-menerus saat training.
>
> Langkah pertama, agent berada di suatu state.
> Kedua, agent memilih aksi — acak atau yang nilai Q-nya tertinggi.
> Ketiga, setelah aksi dilakukan, agent mendapatkan reward dan pindah ke state
> baru.
> Keempat, Q-table diperbarui menggunakan rumus Bellman yang tadi.
> Kelima, langkah ini diulang sampai agent mencapai goal.
>
> Proses ini dijalankan ribuan kali. Setelah itu Q-table menyimpan nilai terbaik
> untuk setiap state dan aksi. Jadi intinya: **trial and error, dapat reward,
> perbaiki keputusan berikutnya**.
>
> Perlu diingat, semua proses belajar ini terjadi saat training. Saat robot
> dijalankan nanti, tabelnya sudah selesai dan tinggal dipakai.

**Tunjuk di layar:**
- Lima kartu bernomor 1–5
- Kotak bawah "Inti Q-Learning: Trial & error → dapat reward → perbaiki..."

**Transisi:**
> Supaya lebih jelas, kita lihat contoh pertama: labirin 8×8.

---

## Slide 8 — Studi Kasus: Labirin 8×8 (±1 menit)

**Tujuan:** menjelaskan environment sederhana yang dipakai untuk belajar.

**Naskah yang diucapkan:**

> Di contoh pertama, kita buat labirin kecil berukuran 8 kali 8.
>
> Kotak hijau S di kiri atas adalah posisi awal. Kotak merah G di kanan bawah
> adalah tujuan. Kotak hitam adalah dinding.
>
> Total ada 64 sel: 49 sel bisa dilewati dan 15 sel adalah dinding.
> Agent hanya punya empat aksi: atas, bawah, kiri, kanan.
>
> Aturan reward-nya sederhana: setiap langkah biasa mendapat -1, menabrak
> dinding -5, dan mencapai goal +100.
>
> Sebagai pembanding, kita hitung jalur terpendek dengan metode BFS, hasilnya
> 14 langkah. Angka ini hanya dipakai untuk mengecek apakah nanti Q-Learning
> berhasil menemukan jalur yang sama pendeknya.

**Tunjuk di layar:**
- Gambar labirin: S, G, dinding hitam
- Empat poin di kanan: state, aksi, reward, jalur terpendek BFS

**Transisi:**
> Sekarang kita lihat hasil trainingnya.

---

## Slide 9 — Hasil Training Labirin 8×8 (±1 menit)

**Tujuan:** menunjukkan bahwa Q-Learning berhasil belajar.

**Naskah yang diucapkan:**

> Ini kurva belajar dari 400 episode training.
>
> Sumbu x adalah episode atau banyaknya percobaan. Sumbu y adalah total reward.
> Di awal, reward-nya sangat negatif karena agent masih jalan acak dan sering
> menabrak dinding. Setelah sekitar puluhan episode, reward-nya naik cepat dan
> kemudian stabil di sekitar +85.
>
> Grafik bawah menunjukkan tingkat keberhasilan. Dalam 100 episode terakhir,
> agent berhasil mencapai goal 100 persen, dengan rata-rata sekitar 14,8 langkah.
>
> Saat diuji dengan kebijakan terbaiknya, agent mencapai goal dalam 14 langkah.
> Itu sama dengan jalur terpendek hasil BFS. Jadi Q-Learning berhasil menemukan
> jalur yang optimal.
>
> Q-table-nya juga kecil: hanya 64 state kali 4 aksi, total 256 nilai.

**Tunjuk di layar:**
- Gambar kurva belajar
- Kartu metrik di kanan: 400 episode, sukses pertama ep 14, 100%, 14.84 langkah
- Kotak bawah: evaluasi greedy 14 langkah = BFS

**Transisi:**
> Kalau kita lihat isi kebijakan dan jalurnya, hasilnya seperti ini.

---

## Slide 10 — Kebijakan dan Jalur Hasil Belajar (±45 detik)

**Tujuan:** memperlihatkan bentuk kebijakan yang dipelajari.

**Naskah yang diucapkan:**

> Gambar kiri adalah kebijakan hasil belajar. Warna menunjukkan nilai Q di setiap
> sel — makin gelap makin tinggi nilainya. Panah menunjukkan aksi terbaik yang
> dipilih agent di sel tersebut.
>
> Gambar kanan adalah jalur yang dihasilkan kalau agent mengikuti kebijakan
> greedy dari start sampai goal. Panjangnya 14 langkah.
>
> Yang penting di sini: agent tidak pernah diberi tahu jalurnya. Dia hanya tahu
> reward saat mencapai goal, lalu menemukan jalur ini sendiri dari pengalaman.

**Tunjuk di layar:**
- Panah-panah di gambar kiri
- Garis jalur di gambar kanan
- Judul "14 langkah"

**Transisi:**
> Setelah berhasil di labirin kecil, kita coba terapkan Q-Learning ke robot
> sungguhan, yaitu TurtleBot3 di simulasi Gazebo, dengan peta yang sama seperti
> proyek A*.

---

## Slide 11 — Q-Learning di TurtleBot3 + Peta (±1,5 menit)

**Tujuan:** menunjukkan penerapan nyata Q-Learning pada peta TurtleBot3.

**Naskah yang diucapkan:**

> Di sini kita memakai peta **turtlebot3_world**, peta yang sama dengan yang
> dipakai di proyek A*.
>
> Petanya diubah menjadi grid kasar berukuran 24 kali 26 dengan ukuran sel
> 0,2 meter. Ada sekitar 300 sel yang bisa dilewati. Rintangan juga diperbesar
> sesuai ukuran robot supaya agent tidak memilih jalur yang terlalu mepet
> dinding.
>
> Karena kita punya empat tujuan, kita melatih empat Q-table secara terpisah:
> dari start ke P1, P1 ke P2, P2 ke P3, dan P3 ke P4.
>
> Hasilnya bisa dilihat di tabel. Untuk P1, Q-Learning menemukan 25 langkah,
> sama dengan jalur terpendek BFS. P2 17 langkah, P3 5 langkah, dan P4 15
> langkah. Semuanya sama dengan jalur terpendek.
>
> Setelah dilatih, robot dijalankan di Gazebo. Robot mengikuti jalur hasil
> Q-Learning dengan kendali sederhana. Di RViz kita bisa melihat peta, posisi
> robot, jalur yang diikuti, dan data LaserScan. Keempat goal berhasil dicapai.
>
> Perbedaan dengan A*: A* mencari jalur langsung di peta dengan aturan
> pencarian, sedangkan Q-Learning belajar nilai aksi dari pengalaman dan reward.
> Petanya sama, tapi cara menentukan jalurnya berbeda.

**Tunjuk di layar:**
- Gambar rute di kiri: warna tiap leg dan titik P1–P4
- Kartu Konfigurasi kanan atas
- Tabel hasil: P1 25/25, P2 17/17, P3 5/5, P4 15/15, semua SUCCEEDED
- Kotak bawah "Yang terjadi saat demo"

**Transisi:**
> Setelah melihat hasilnya, kita tahu Q-Learning punya kelebihan tapi juga
> keterbatasan.

---

## Slide 12 — Kelebihan, Kekurangan, dan Perbandingan (±1 menit)

**Tujuan:** memberi penilaian kritis dan posisi Q-Learning.

**Naskah yang diucapkan:**

> Kelebihan Q-Learning: sederhana, mudah diimplementasikan, dan Q-table-nya
> mudah dipahami karena kita bisa melihat nilai setiap aksi. Dia juga tidak
> membutuhkan model lingkungan.
>
> Kekurangannya: Q-Learning hanya cocok untuk state dan aksi yang jumlahnya
> sedikit dan diskret. Kalau state-nya sangat banyak apalagi kontinu, seperti
> gambar atau sensor, tabelnya akan terlalu besar. Q-Learning juga bisa lambat
> kalau reward-nya jarang didapat.
>
> Karena itu ada pengembangan lanjutan. DQN mengganti Q-table dengan neural
> network. PPO memakai pendekatan policy gradient yang stabil. DDPG, TD3, dan
> SAC cocok untuk aksi kontinu. Tapi semuanya tetap berangkat dari ide dasar
> Q-Learning dan reward.

**Tunjuk di layar:**
- Kartu Kelebihan dan Kekurangan di atas
- Tabel perbandingan di bawah, sorot baris Q-Learning

**Transisi:**
> Jadi, apa kesimpulan yang bisa kita ambil?

---

## Slide 13 — Kesimpulan & Demo (±1 menit)

**Tujuan:** menutup presentasi dan menunjukkan demo.

**Naskah yang diucapkan:**

> Kesimpulannya, Q-Learning adalah algoritma Reinforcement Learning yang
> mempelajari nilai aksi dari pengalaman dan reward.
>
> Dengan rumus update Bellman dan strategi epsilon-greedy, agent bisa menemukan
> kebijakan yang optimal. Di labirin 8×8, agent menemukan jalur optimal 14
> langkah. Di TurtleBot3 dengan peta turtlebot3_world, keempat goal berhasil
> dicapai di Gazebo.
>
> Keterbatasan Q-table kemudian membuka jalan ke algoritma lain seperti DQN,
> PPO, DDPG, TD3, dan SAC.
>
> Untuk demo, ada dua program: demo labirin 8×8 di Python, dan demo TurtleBot3
> di Gazebo dengan visualisasi di RViz.
>
> Sekian presentasi dari kami. Terima kasih, dan silakan kalau ada pertanyaan.

**Tunjuk di layar:**
- Tiga kartu statistik: 14 langkah, 4/4 goal sukses, 100%
- Kartu Demo
- Tulisan "Terima kasih!"

---

## Cadangan: Jawaban Singkat untuk Tanya Jawab

**1. Apa bedanya Q-Learning dengan A\*?**
> A* mencari jalur langsung dengan aturan pencarian di peta. Q-Learning belajar
> nilai aksi dari pengalaman dan reward, lalu memakai nilai itu untuk memilih
> jalur.

**2. Apa bedanya Q-Learning dengan DQN?**
> DQN pada dasarnya Q-Learning, tapi Q-table-nya diganti neural network supaya
> bisa menangani state yang kompleks seperti gambar atau sensor kontinu.

**3. Kenapa epsilon harus diturunkan?**
> Supaya agent tidak terus-menerus mencoba aksi acak. Di awal eksplorasi tinggi
> agar agent menemukan banyak pengalaman, di akhir eksploitasi tinggi agar
> memanfaatkan pengalaman terbaiknya.

**4. Kenapa memakai reward +100 dan -1?**
> Agar agent terdorong cepat mencapai goal, tapi juga menghargai jalur yang
> singkat. -1 per langkah membuat jalur yang terlalu berputar kurang menarik.
> -5 untuk dinding membuat agent menghindari tabrakan.

**5. Apakah Q-Learning bisa dipakai di robot nyata?**
> Bisa untuk state diskret. Untuk kontrol kecepatan yang kontinu, perlu
> diskretisasi atau beralih ke DDPG, TD3, atau SAC.

**6. Apakah Q-Learning di proyek ini memakai A\*?**
> Tidak. Map-nya sama dengan proyek A*, tapi perencanaan jalurnya murni
> memakai Q-table hasil belajar. BFS hanya dipakai sebagai pembanding panjang
> jalur.

**7. Berapa lama training-nya?**
> Untuk labirin 8×8 sekitar 400 episode dan selesai dalam hitungan detik. Untuk
> peta TurtleBot3, 1200 episode per leg, total empat leg, juga hanya beberapa
> detik karena training dilakukan offline di grid, bukan di Gazebo.

**8. Kenapa demo di Gazebo tidak belajar lagi saat jalan?**
> Karena training dan eksekusi dipisah. Saat training, agent belajar dan
> mengisi Q-table. Saat demo, Q-table sudah selesai dan hanya dipakai untuk
> memilih jalur. Ini membuat demo lebih cepat dan stabil.

---

## Tips Singkat Saat Presentasi

1. Jangan membaca slide kata per kata; baca naskah di atas dengan bahasa sendiri.
2. Saat menjelaskan rumus, tunjuk simbolnya satu per satu, jangan buru-buru.
3. Saat slide 9 dan 10, tunjuk grafik dan jalur — ceritakan bahwa reward naik
   dan jalurnya menjadi 14 langkah.
4. Saat slide 11, tekankan: Q-Learning belajar dari reward, bukan dari A*;
   A* hanya memakai peta yang sama.
5. Sisakan waktu untuk demo atau tanya jawab. Kalau waktu mepet, slide 12 bisa
   diringkas menjadi satu kalimat: "Q-Learning sederhana, tetapi terbatas untuk
   state diskret, sehingga berkembang menjadi DQN dan lainnya."
