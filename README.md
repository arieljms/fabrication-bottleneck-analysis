# Di Mana Waktunya Hilang? Analisis Bottleneck Fabrikasi Pipe Spool

Studi kasus Industrial Engineering: mencari penyebab keterlambatan di bengkel pipe spool, mengukur dampaknya, dan mengusulkan perbaikan.

> **Semua data di proyek ini sintetis (hasil simulasi).** Ini bukan data perusahaan mana pun, dan bengkel serta proyeknya fiktif. Angka di bawah menggambarkan cara analisisnya, bukan kondisi bengkel nyata.

## Masalah

Bengkel pipe spool fiktif di Batam mengerjakan dua proyek (Januari-Juli 2026). Sekitar sepertiga spool selesai setelah tanggal dibutuhkan. Empat pertanyaan yang dijawab:

| Pertanyaan | Jawaban singkat |
|---|---|
| Waktu habis untuk bekerja atau menunggu? | **81,4% menunggu**. Yang menambah nilai 16,6%, inspeksi 1,7%, kerja ulang 0,2% |
| Tahap mana yang jadi bottleneck? | **WELD (las)**: 78,5% dari seluruh waktu tunggu, kesibukan 90,7% |
| Apakah perbaikan las berpengaruh? | Ya, tetapi bukan penyebab utama: putaran perbaikan memakan 7,2% lead time |
| Apa pengaruh tambahan satu welder? | Median 30 simulasi: lead time -4,0 hari kerja, keterlambatan -12,7 poin, dengan rentang lebar |

## Hasil utama (dataset utama: seed 42, 6 welder)

| Ukuran | Nilai |
|---|---|
| Spool | 791 (787 dihitung; 4 tidak punya jam selesai QC) |
| Spool terlambat | 249 dari 787 (31,6%) |
| Lead time: rata-rata / median / P90 | 11,3 / 10,4 / 19,4 hari kerja |
| Rasio value-added (rata-rata per spool) | 27,8% |
| Tingkat perbaikan las | 3,45% (115 dari 3.333 las) |
| First pass yield spool | 86,7% |
| Antrean las: rata-rata / puncak | 40,4 / 99 spool (minggu 8 Juni) |

Antrean tidak merata. Rata-rata Januari-Maret hanya 3,2 spool, sedangkan April-Juli 71,0 spool. Jam las dari spool yang dirilis pada April mencapai 144% dari kapasitas 6 welder.

Cek Little's Law menunjukkan hal yang sama: dari Januari-Maret ke April-Juli, throughput hanya naik dari 5,2 ke 5,7 spool per hari, tetapi WIP naik dari 26 ke 93 spool dan lead time dari 4,6 ke 14,9 hari kerja.

![Value stream map](docs/value_stream_map.png)

## Rekomendasi

| Perbaikan | Dasar dari data | Asumsi dan batasan |
|---|---|---|
| **R1.** Jadwalkan rilis berdasarkan jam las, bukan jumlah spool | Beban April 144% | Total beban Januari-Juli sudah 96,4%, jadi perlu digabung dengan R2. Dampaknya belum disimulasikan |
| **R2.** Tambah jam las saat puncak: lembur dulu, baru welder | WELD menanggung 78,5% waktu tunggu | Lembur belum disimulasikan dan biayanya belum dihitung |
| **R3.** Kurangi tunggu sebelum QC release | 8,8% lead time, padahal pemeriksa hanya sibuk 17,1% | Kemungkinan waktu cat mengering. Perlu diukur dulu; potensi nyata kemungkinan lebih kecil |
| **R4.** Kurangi perbaikan las (cek fit-up, elektroda, gas pelindung) | Putaran perbaikan 7,2% lead time | Data tidak mencatat penyebab cacat |

## What-if: 6 vs 7 welder

30 simulasi dengan susunan pekerjaan berbeda, masing-masing dijalankan dengan 6 dan 7 welder.

| Ukuran (nilai tengah) | 6 welder | 7 welder | Selisih per simulasi |
|---|---|---|---|
| Spool terlambat | 19,0% | 2,1% | -12,7 poin (-50,6 sampai 0,0) |
| Lead time (hari kerja) | 9,9 | 5,9 | -4,0 (-8,3 sampai -0,5) |

Selisih dihitung per simulasi lalu diambil nilai tengahnya, sehingga tidak sama dengan selisih dua nilai tengah.

**Dataset utama termasuk skenario berat.** Seed 42 menghasilkan 31,6% terlambat, sedangkan nilai tengah 30 simulasi 19,0%. Alasan memakai seed ini ada di [research_notes.md](research_notes.md) bagian 4.1.

## Hasil kerja

| Hasil | File |
|---|---|
| Ringkasan untuk manajemen (6 slide) | [docs/ringkasan_manajemen.pptx](docs/ringkasan_manajemen.pptx) |
| Versi desain di Canva | [Lihat di Canva](https://canva.link/c88ywjr914s9jnr) |
| Analisis lengkap (Python) | [notebooks/analysis.ipynb](notebooks/analysis.ipynb) |
| Workbook KPI dengan pivot table | [excel/kpi_workbook.xlsx](excel/kpi_workbook.xlsx) |
| Dashboard Power BI (5 halaman) | [dashboard/spool_bottleneck_final.pbix](dashboard/spool_bottleneck_final.pbix) |
| Catatan riset dan sumber parameter | [research_notes.md](research_notes.md) |

### Dashboard

![Overview](docs/dashboard_1_overview.png)
![Stage analysis](docs/dashboard_2_stage.png)
![Bottleneck detail](docs/dashboard_3_bottleneck.png)
![Quality](docs/dashboard_4_quality.png)
![What-if](docs/dashboard_5_whatif.png)

## Proses yang dianalisis

```
Isometric dirilis -> CUT -> FITUP -> WELD -> NDT -> (PWHT) -> PAINT -> QC_RELEASE -> siap kirim
                                      ^       |
                                      +-------+  ditolak NDT: las ulang
```

## Cara analisisnya

1. **Membuat data.** `src/generate_data.py` mensimulasikan bengkel: antrean, kapasitas tiap tahap, perbaikan las, dan kalender kerja. Data sengaja dikotori (sekitar 1,2% baris).
2. **Membersihkan data.** 15 kode spool salah tulis, 15 baris duplikat, 15 jam mulai dan selesai tertukar, 15 jam selesai kosong (11 dipulihkan, 4 dibiarkan kosong), dan 7 berat kosong (diisi perkiraan dan ditandai). Hasilnya dibandingkan dengan `data/clean_reference/`.
3. **Menghitung jam kerja.** Senin-Jumat 08.00-12.00 dan 13.00-17.00, tanpa libur nasional dan cuti bersama 2026.
4. **Analisis.** KPI per tahap dan per spool, bottleneck, Little's Law, Pareto cacat, tingkat perbaikan dengan interval kepercayaan, dan what-if 30 simulasi.

## Asumsi dan batasan

- Data sintetis. Parameter berasal dari literatur publik dan asumsi; rinciannya (mana fakta, mana asumsi) ada di [research_notes.md](research_notes.md) bagian 3.
- Kapasitas stasiun disetel supaya pengelasan menjadi bottleneck. Jadi temuan "WELD adalah bottleneck" menunjukkan **cara** menemukannya, bukan bukti tentang bengkel nyata.
- Tidak dimodelkan: kekurangan material, revisi gambar, cuaca, lembur, NCR formal, hydrotest, dan shift tambahan.
- Antrean dimodelkan FIFO dengan prioritas HIGH. Di dunia nyata urutan sering diatur manual oleh supervisor.
- Waktu kering cat dihitung dalam jam kerja, padahal cat juga kering di malam hari.
- Jenis cacat tidak dibedakan menurut cara ditemukannya. 72 dari 115 las yang diperbaiki hanya diperiksa visual, padahal sebagian jenis cacat ada di dalam las.
- Jumlah cacat per welder kecil, jadi interval kepercayaannya saling tumpang tindih.
- **Belum dikerjakan** dari rencana awal: regresi waktu las, takt time, dan tingkat perbaikan per kelompok ukuran pipa.
- Tabel di `research_notes.md` bagian 4 dihitung dari data bersih milik generator (791 spool), sehingga angkanya sedikit berbeda dari hasil notebook, misalnya 31,9% dan 31,6% terlambat.

## Sumber parameter

Daftar lengkap ada di [research_notes.md](research_notes.md) bagian 6. Yang utama:

- [EPCLand, Pipe Fabrication Shops Guide](https://epcland.com/pipe-fabrication-shops-guide/): alur bengkel dan produktivitas las
- [TWI, typical repair rates for welded products](https://www.twi-global.com/technical-knowledge/faqs/what-are-the-typical-repair-rates-for-welded-products-and-what-are-the-main-factors-affecting-them): tingkat perbaikan las
- [The Fabricator, random radiography](https://www.thefabricator.com/article/testingmeasuring/random-radiography): porsi pemeriksaan menurut ASME B31.3
- [University of Alberta, simulasi pipe spool fabrication](https://era.library.ualberta.ca/items/af9bf8c1-3c6e-4ed5-b5d1-d103f6aa10d7/download/5bdc9a96-8814-489a-a1e1-201e17ad3d22): durasi aktivitas
- [Setneg, SKB 3 Menteri libur 2026](https://www.setneg.go.id/baca/index/inilah_skb_3_menteri_libur_nasional_dan_cuti_bersama_2026): kalender kerja

## Struktur folder

```
data/        CSV sintetis, versi bersih acuan, skenario 7 welder, hasil 30 simulasi
src/         generator data, simulasi what-if, hitungan jam kerja
notebooks/   analysis.ipynb
excel/       kpi_workbook.xlsx
dashboard/   file Power BI, data ringkasan, panduan
docs/        value stream map, screenshot dashboard, slide
```

## Menjalankan ulang

Diuji dengan Python 3.14 di Windows.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python src/generate_data.py                                               # data utama (seed 42)
python src/generate_data.py --weld-capacity 7 --out data/whatif_7_welders # skenario 7 welder
python src/whatif_seeds.py                                                # 30 simulasi
```

Lalu buka `notebooks/analysis.ipynb` (misalnya di VS Code) dan pilih **Run All**.

Workbook Excel dan slide disusun dari CSV di `dashboard/data/` yang ditulis oleh notebook.

File Power BI menyimpan alamat CSV di komputer pembuatnya. Untuk memuat ulang data di komputer lain, ubah alamat sumber datanya lebih dulu.

---

Proyek portofolio oleh Ariel James, 2026.
