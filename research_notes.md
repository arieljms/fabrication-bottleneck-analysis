# Research Notes: Fabrication Workflow Bottleneck Analysis

Catatan riset dan sumber parameter untuk simulasi bengkel pipe spool.
Tujuannya: dataset sintetis dibuat **berdasarkan praktik nyata** fabrikasi pipe spool, bukan karangan bebas.

> **Penting:** datanya tetap **SINTETIS** (dibuat dengan kode). Riset ini hanya membuat polanya realistis. Ini bukan data perusahaan mana pun.

Legenda tingkat keyakinan:
- **[FAKTA]**: ada sumbernya (tautan di bawah).
- **[ASUMSI]**: pilihan desain, masuk akal tetapi tidak bersumber langsung.

---

## 1. Ringkasan riset (versi singkat)

1. **Alur nyata pipe shop** [FAKTA]: isometric drawing → material receiving & cutting → fit-up & tacking → welding (root, fill, cap sesuai WPS) → NDT/visual QC → PWHT bila perlu → hydrotest (kadang) → blasting & painting → shipping. Sumber: EPCLand, tesis University of Alberta.
2. **Produktivitas welding diukur dalam diameter-inch (DI)** [FAKTA]: DI = ukuran pipa (NPS, inci) × jumlah sambungan. Shop welder sekitar **25 sampai 40 DI per hari**, sekitar 2 sampai 3 kali lebih produktif dari welder di lapangan. Sumber: EPCLand.
3. **Repair rate las** [FAKTA]: survei TWI (2011) di oil & gas dan power: rata-rata **1 sampai 3%**. Untuk piping systems: mild steel **1,7%**, stainless **3,5%**, low-alloy **4,2%** (dihitung sebagai jumlah sambungan yang direpair dibagi total sambungan). Faktor utama: skill welder, akses/posisi las, dan fit-up yang buruk. Puncak bisa sampai 25% di lokasi tertentu (root pass, akses sulit).
4. **Berapa banyak las yang di-NDT** [FAKTA]: ASME B31.3: Normal fluid service minimal **5% random radiography**, Category M (fluida beracun) **20%**, High pressure/severe cyclic **100%**. Kalau 1 film ditolak, 2 las lain dari "lot" yang sama ikut diperiksa (progressive sampling). Sumber: The Fabricator.
5. **Bottleneck di pipe shop** [FAKTA, kualitatif]: simulasi (tesis U. Alberta) menemukan antrean terbesar di stasiun rolling-weld dan paint shop pada sistem "push". Lead time simulasi rata-rata **91 jam per spool (push)** vs **~48 jam (pull)**. Sumber industri lain menyebut material handling, dokumen/revisi gambar, dan tracking manual di Excel sebagai sumber hambatan.
6. **Value-added ratio itu rendah** [FAKTA]: studi lean di fabrikasi pipa Indonesia mencatat Process Cycle Efficiency naik dari **39,76% ke 51,40%** setelah perbaikan, dan lead time turun 22,63%. Artinya wajar kalau di data kita sebagian besar lead time adalah menunggu.
7. **Jam kerja Indonesia** [FAKTA]: 40 jam/minggu (8 jam × 5 hari atau 7 jam × 6 hari), lembur maksimal 4 jam/hari dan 18 jam/minggu. Libur nasional dan cuti bersama 2026 sesuai SKB 3 Menteri.

---

## 2. Penjelasan istilah (bahasa mudah)

Analogi umum: pabrik spool itu seperti **dapur restoran**. Bahan dipotong, disusun, dimasak, dicek, dihias, lalu disajikan. Kalau satu tahap kekurangan koki, semua pesanan menumpuk di depan tahap itu.

### Benda dan dokumen
| Istilah | Arti sederhana |
|---|---|
| **Pipe spool** | Potongan rangkaian pipa (pipa + flange + elbow/tee) yang dilas di bengkel, lalu dikirim ke lokasi untuk dipasang. Seperti "modul lego" pipa. |
| **Spool ID** | Kode unik tiap spool, biasanya diturunkan dari line number + nomor urut (contoh di data: `FG1107C3L-SP02`). |
| **Line number** | Kode jalur pipa di desain pabrik. Format umum: ukuran-servis-nomor-spesifikasi, contoh `6"-HC-1203-A1A` = pipa 6 inci, hydrocarbon, jalur 1203, spec A1A. |
| **Isometric drawing (ISO)** | Gambar 3D sederhana satu jalur pipa, berisi panjang potong, posisi las, dan daftar material. Dasar pembuatan spool. |
| **NPS (Nominal Pipe Size)** | Ukuran nominal pipa dalam inci (2", 6", 12", ...). |
| **Schedule (SCH)** | Ketebalan dinding pipa. Makin besar angkanya (SCH80, SCH160), makin tebal dan makin lama dilas. |
| **Material grade** | Jenis baja. Di data: A106 Gr.B (carbon steel, paling umum), A312 TP316L (stainless), A335 P11 (low-alloy Cr-Mo, butuh PWHT). |
| **Heat number** | Nomor produksi dari pabrik baja yang dicatat agar material bisa ditelusuri. |

### Tahap proses
| Istilah | Arti sederhana |
|---|---|
| **Cutting & bevelling** | Memotong pipa sesuai panjang dan membuat ujung miring (bevel) supaya bisa dilas. |
| **Fit-up** | Menyusun dan menyejajarkan potongan sesuai gambar, lalu dikunci dengan las kecil sementara (**tack weld**). |
| **Welding** | Pengelasan penuh: **root pass** (lapisan dasar, paling sulit), **fill**, lalu **cap** (lapisan atas). |
| **WPS (Welding Procedure Specification)** | "Resep" las resmi: proses, kawat, arus, suhu preheat. Dibuktikan oleh **PQR** (hasil uji resepnya). |
| **Welder qualification (WPQ)** | Sertifikat bahwa welder tertentu lulus uji untuk WPS tertentu. Setiap las dicatat siapa welder-nya (**welder stamp/ID**). |
| **GTAW / SMAW** | Jenis proses las. GTAW = las TIG (rapi, untuk root), SMAW = las elektroda (stick). |
| **NDT (Non-Destructive Testing)** | Memeriksa las **tanpa merusak**. |
| **VT** | Visual Testing, cek mata. Dilakukan ke semua las. |
| **RT** | Radiographic Testing, "rontgen" las dengan sinar-X/gamma. Butuh area steril radiasi, sering dijadwalkan di luar jam kerja. |
| **UT** | Ultrasonic Testing, cek pakai gelombang suara, sering untuk dinding tebal/pipa besar. |
| **MT / PT** | Magnetic Particle / Penetrant Testing, untuk retak di permukaan. |
| **PWHT (Post Weld Heat Treatment)** | Memanaskan area las lalu mendinginkan pelan-pelan supaya baja tidak getas. Wajib untuk material seperti P11 atau dinding sangat tebal. |
| **Hydrotest** | Uji tekanan pakai air untuk memastikan tidak bocor. Di proyek ini tidak dimodelkan (biasanya dilakukan per sistem di lapangan). |
| **Blasting & painting** | Membersihkan permukaan dengan semprotan abrasif, lalu dicat anti karat. Cat perlu waktu kering (**cure time**) sebelum spool boleh dipindah. |
| **QC release** | QC memeriksa dokumen (weld map, laporan NDT) lalu menyatakan spool siap kirim. |

### Kualitas
| Istilah | Arti sederhana |
|---|---|
| **Defect** | Cacat las: porosity (gelembung), lack of fusion (tidak menyatu), incomplete penetration (root tidak tembus), slag inclusion (kotoran terjebak), undercut (cekungan di tepi), crack (retak, paling serius). |
| **Repair / rework** | Las yang ditolak NDT harus digerinda lalu dilas ulang, lalu diperiksa lagi. |
| **Repair rate** | Persentase las yang harus direpair. Industri piping: sekitar 1,7 sampai 4,2% tergantung material. |
| **Hold point** | Titik di mana pekerjaan **wajib berhenti** sampai inspektur (QC/klien/third party) memeriksa. Sumber waktu tunggu yang bukan karena kru sibuk. |
| **NCR (Non-Conformance Report)** | Laporan resmi kalau sesuatu tidak sesuai spesifikasi. Belum dimodelkan di v1, bisa jadi pengembangan. |
| **First-Pass Yield (FPY)** | Persentase spool yang lolos tanpa perlu diulang sama sekali. |

### Industrial Engineering / Lean (KPI)
| Istilah | Arti sederhana | Rumus |
|---|---|---|
| **Processing time** | Waktu benar-benar dikerjakan. | end − start |
| **Waiting / queue time** | Waktu menunggu giliran (atau menunggu jadwal NDT, cat kering). | start − queue_in |
| **Lead time** | Total waktu dari spool dirilis ke bengkel sampai siap kirim. | selesai QC − release |
| **Value-Added Ratio / PCE** | Porsi waktu yang benar-benar "menambah nilai". | total processing ÷ lead time |
| **Bottleneck** | Tahap dengan kapasitas paling sempit. Memperbaiki tahap lain hampir tidak berpengaruh selama bottleneck dibiarkan. | biasanya utilisasi tertinggi + antrean terpanjang |
| **Utilization** | Seberapa sibuk sebuah stasiun. | jam kerja terpakai ÷ jam tersedia |
| **Throughput** | Jumlah spool selesai per minggu. | count per minggu |
| **WIP (Work in Progress)** | Jumlah spool yang sedang "nyangkut" di dalam bengkel pada satu waktu. | dihitung per hari |
| **Takt time** | Irama yang dibutuhkan pelanggan: waktu kerja tersedia dibagi permintaan. | jam kerja ÷ spool yang dibutuhkan |
| **OEE** | Availability × Performance × Quality. Biasanya untuk mesin; di proyek ini cukup disebut, tidak wajib dihitung. | |
| **On-Time Delivery (OTD)** | Persen spool yang selesai sebelum required date. | |
| **Little's Law** | WIP = throughput × lead time. Berguna untuk mengecek konsistensi angka. | |
| **Process map / VSM** | Gambar alur proses; VSM (Value Stream Map) menambahkan waktu proses dan waktu tunggu tiap tahap. | |
| **What-if** | Simulasi "bagaimana kalau", misalnya menambah 1 welder. | |

---

## 3. Parameter sources: apa yang dipakai di `generate_data.py`

| Parameter di kode | Nilai | Status | Dasar |
|---|---|---|---|
| Urutan tahap | CUT → FITUP → WELD → NDT → (PWHT) → PAINT → QC_RELEASE | FAKTA | EPCLand, tesis U. Alberta |
| Produktivitas welder | 35 DI per 8 jam (CS, dinding STD), lebih lambat untuk SS (×1,35), LAS (×1,55), SCH80 (×1,25), SCH160 (×1,6) | Basis FAKTA (25-40 DI/hari), faktor = ASUMSI | EPCLand |
| Waktu fit-up | ±40 menit per sambungan + 2 menit per inci | ASUMSI, dibulatkan dari model tesis (move 10 + set-up 20 + tack 10 + check 6 menit, grind 2 menit/DI) | Tesis U. Alberta |
| Waktu cutting | 8 menit + 0,9 menit per inci per potongan | ASUMSI (tesis: locate 20 menit/pipa, cut 3 menit) | Tesis U. Alberta |
| Painting | dipengaruhi berat (luas permukaan) + cure 4-12 jam | ASUMSI (tesis: 2-5 menit/DI) | Tesis U. Alberta |
| Repair rate dasar | CS 1,7%, SS 3,5%, LAS 4,2%, dikenakan ke **semua** las (lalu dikali faktor welder dan small-bore) | Angka FAKTA (TWI); penerapan ke semua las lewat VT/RT/UT = ASUMSI | TWI |
| Definisi repair rate | jumlah las yang pernah direpair ÷ **total semua las** | FAKTA (definisi TWI) | TWI |
| Socket weld (SW) | hanya NPS ≤ 2" (peluang 15%), tidak pernah RT/UT, hanya VT | ASUMSI | |
| Faktor welder | 2 welder dengan kualitas lebih rendah (×2,8 dan ×1,6) | ASUMSI (TWI: skill welder = faktor utama) | TWI |
| Small-bore lebih sering cacat | ×1,3 untuk NPS ≤ 3" | ASUMSI (TWI: akses sulit dan root pass) | TWI |
| Ekstensi NDT | Normal 10%, Category M 20%, Severe 100% | B31.3: 5/20/100% = FAKTA; 10% untuk Normal = ASUMSI spec proyek | The Fabricator / ASME B31.3 |
| Waktu tunggu booking NDT | Gamma, rata-rata ±6 jam kerja, **hanya** jika spool punya las yang diperiksa RT/UT | ASUMSI (RT butuh zona radiasi, sering di luar jam) | |
| Project code | satu line number = satu project (PRJ-A ±70%) | ASUMSI | |
| Angka acak | tiap pekerjaan punya pengacak sendiri, sehingga skenario 6 dan 7 welder mengerjakan hal yang sama | Desain simulasi | |
| PWHT | Wajib untuk P11 dan SCH160 ≥ 8"; 5-8 jam | Aturan wajib PWHT = FAKTA umum (P-No. 4/5); durasi = ASUMSI | |
| Kapasitas stasiun | Cut 2, Fit-up 5, Weld 6 (dari 8 welder), NDT 2, PWHT 1, Paint 2, QC 2 | ASUMSI, disetel supaya welding menjadi bottleneck | |
| Volume | ±800 spool dalam 26 minggu kerja, kurva S (22 → 37 → 22 spool/minggu), rilis per batch isometric | ASUMSI | |
| Kalender | Sen-Jum 08.00-12.00 & 13.00-17.00, libur nasional & cuti bersama 2026 | FAKTA (aturan jam kerja, SKB 2026); yard tutup saat libur = ASUMSI | L&E Global, Setneg |
| Data kotor | ±1,2% baris: duplikat, end time kosong, start/end tertukar, ID huruf kecil + spasi, berat kosong | ASUMSI | |

---

## 4. Hasil generator (seed 42), angka dihitung oleh kode

Output `python src/generate_data.py` (data bersih sebelum diberi data kotor). Satuan jam = jam kerja. Angka resmi diambil dari notebook.

| Stage | Kapasitas | Rata-rata proses (jam) | Rata-rata tunggu (jam) | Utilisasi | Porsi total waktu tunggu |
|---|---|---|---|---|---|
| CUT | 2 | 1,23 | 2,05 | 43% | 3% |
| FITUP | 5 | 3,75 | 0,67 | 52% | 1% |
| **WELD** | **6** | **6,91** | **51,30** | **91%** | **79%** |
| NDT | 2 | 0,99 | 3,19 | 39% | 5% |
| PWHT | 1 | 6,13 | 6,46 | 42% | 1% |
| PAINT | 2 | 1,75 | 0,93 | 61% | 1% |
| QC_RELEASE | 2 | 0,50 | 8,03 (sebagian besar cure cat) | 17% | 11% |

- 791 spool, 3.333 las, 5.036 baris stage, rilis 5 Jan sampai 24 Jul 2026.
- Lead time rata-rata **11,4 hari kerja** (median 10,5, p90 19,4).
- Value-added ratio **27,7%** (lebih rendah dari studi yang dikutip di bab 1, 39-51%).
- **31,9%** spool terlambat (tanggal selesai melewati `required_date`).
- Repair rate **3,45%** dari semua las (115 dari 3.333). Per material: CS 2,8%, SS 4,8%, LAS 5,7%. Lebih tinggi dari angka dasar TWI karena faktor welder dan small-bore.
- Repair rate per welder: W-103 6,8% dan W-107 4,9% (dua welder yang sengaja dibuat lebih lemah), welder lain 1,8-3,3%. Tiap welder mengelas 367-483 sambungan, jadi tetap tampilkan jumlah dan confidence interval.
- First-pass yield spool **86,6%**.
- What-if 7 welder, seed 42: lead time **6,9 hari kerja**, terlambat **3,2%**. Ini hanya satu kemungkinan, lihat 4.2.

### 4.1 Kenapa dataset utama memakai seed 42

- Seed 42 adalah nilai bawaan skrip, sehingga siapa pun bisa membuat ulang data yang sama persis. Seed ini tidak diganti setelah membandingkan hasil seed lain.
- Seed 42 **bukan hasil yang paling tipikal**. Keterlambatannya 31,9%, sedangkan nilai tengah 30 seed adalah 19,0% (seed 42 lebih tinggi dari 18 dari 30 seed). Anggap ini "setengah tahun yang cukup berat".
- 31,9% cocok dengan cerita studi kasus ("sekitar sepertiga terlambat"), jadi layak dipakai sebagai studi kasus. Kecocokan itu **bukan bukti** apa pun: parameter memang disetel supaya welding menjadi bottleneck (bab 3).
- Kesimpulan what-if tidak boleh hanya berdasarkan seed 42. Gunakan hasil 30 seed di bawah.

### 4.2 What-if 6 vs 7 welder, 30 seed

Output `python src/whatif_seeds.py` (seed 1-30, ditetapkan di awal; detail per seed di `data/whatif_30_seeds.csv`). Format: **nilai tengah** (terendah sampai tertinggi).

| Ukuran | 6 welder | 7 welder | Selisih per seed (7 - 6) |
|---|---|---|---|
| Spool terlambat (%) | 19,0 (0,1 sampai 59,6) | 2,1 (0,0 sampai 34,9) | -12,7 (-50,6 sampai 0,0) |
| Lead time rata-rata (hari kerja) | 9,9 (4,9 sampai 19,5) | 5,9 (4,4 sampai 11,8) | -4,0 (-8,3 sampai -0,5) |
| Utilisasi welder (%) | 88,7 (79,6 sampai 95,4) | 79,3 (68,2 sampai 90,5) | -10,2 (-12,4 sampai -3,4) |
| Porsi tunggu welding (%) | 73,4 (27,4 sampai 87,0) | 42,9 (14,3 sampai 76,2) | -25,0 (-39,1 sampai -9,5) |

Cara membaca:
- Kolom selisih dihitung per seed (spool yang sama, dengan dan tanpa welder ke-7), lalu diambil nilai tengahnya. Karena itu tidak sama dengan selisih dua nilai tengah.
- Welder ke-7 memperpendek lead time di semua 30 seed. Untuk keterlambatan, manfaatnya kecil sekali kalau bengkel memang sedang tidak padat.
- Dengan 6 welder, 12 dari 30 seed terlambat minimal 25%, dan 13 dari 30 di bawah 10%. Penyebab variasinya antara lain jumlah spool (693-816) dan kecepatan welder yang berbeda tiap seed, pada bengkel yang sudah hampir penuh.

---

## 5. Batasan

- Data sintetis; parameter diambil dari literatur dan asumsi, **bukan** data perusahaan.
- Tidak memodelkan: kekurangan material, revisi gambar, cuaca, lembur, NCR formal, hydrotest, multi-shift.
- Antrean dimodelkan FIFO dengan prioritas HIGH. Di dunia nyata supervisor sering mengatur urutan secara manual.
- Waktu cure cat dihitung dalam jam kerja (penyederhanaan; aslinya cat juga kering di malam hari).
- Jenis cacat tidak dibedakan menurut cara ditemukannya. Las yang hanya di-VT bisa tercatat punya cacat dalam (misalnya slag inclusion), padahal VT hanya melihat permukaan. Pada seed 42, 72 dari 115 las yang direpair tidak diperiksa RT/UT.

---

## 6. Sumber

- EPCLand, *Pipe Fabrication Shops Guide*: alur shop, WPS/PQR, 25-40 DI/hari, weld rejection: https://epcland.com/pipe-fabrication-shops-guide/
- TWI, *What are the typical repair rates for welded products?*: https://www.twi-global.com/technical-knowledge/faqs/what-are-the-typical-repair-rates-for-welded-products-and-what-are-the-main-factors-affecting-them
- The Fabricator, *Random radiography* (ASME B31.3 5% / 20% / 100%, progressive sampling): https://www.thefabricator.com/article/testingmeasuring/random-radiography
- Tesis University of Alberta, simulasi pipe spool fabrication (durasi per aktivitas, push vs pull, 91 jam vs 48 jam): https://era.library.ualberta.ca/items/af9bf8c1-3c6e-4ed5-b5d1-d103f6aa10d7/download/5bdc9a96-8814-489a-a1e1-201e17ad3d22
- *Flow Production of Pipe Spool Fabrication: Simulation to Support Implementation of Lean Technique*, ASCE Journal of Construction Engineering and Management: https://ascelibrary.com/doi/10.1061/%28ASCE%29CO.1943-7862.0000068
- Studi lean fabrikasi pipa di Indonesia (PCE 39,76% → 51,40%, MLT −22,63%): https://www.scientific.net/EI.17.109
- Msuite, bottleneck umum di spool shop (tracking manual, revisi gambar, weld log): https://www.msuite.com/pipe-spool-fabrication-how-the-right-shop-management-software-eliminates-your-biggest-bottlenecks/
- The Fabricator, *Speeding up pipe fabrication at P1 Group*: https://www.thefabricator.com/thefabricator/article/tubepipefabrication/speeding-up-pipe-fabrication-at-p1-group
- L&E Global, jam kerja dan lembur di Indonesia: https://leglobal.law/countries/indonesia/employment-law/employment-law-overview-indonesia/working-conditions-in-indonesia/
- Setneg, SKB 3 Menteri libur nasional & cuti bersama 2026: https://www.setneg.go.id/baca/index/inilah_skb_3_menteri_libur_nasional_dan_cuti_bersama_2026

Belum bisa diverifikasi (perlu dicek manual bila ingin dikutip): angka durasi rinci di bab 4-5 tesis U. Alberta, isi lengkap paper ASCE (berbayar).
