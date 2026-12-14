# Kamus kolom (data untuk Power BI dan Excel)

Data **sintetis**. Dibuat oleh `notebooks/analysis.ipynb`; jangan diedit dengan tangan.

Saat impor ke Power BI: pemisah desimal adalah **titik**, jadi pilih Locale **English (United States)**.
Sel kosong berarti tidak diketahui, bukan nol.

## stage_visits.csv
Satu baris per kunjungan tahap (dipakai pivot Excel).

| Kolom | Arti |
|---|---|
| `spool_id` | Kode spool |
| `stage` | Nama tahap |
| `stage_order` | Urutan proses |
| `attempt` | Kunjungan ke berapa (lebih dari 1 = ulang karena perbaikan) |
| `resource_id` | Orang atau mesin yang mengerjakan |
| `queue_week` | Senin pada minggu spool masuk antrean |
| `proc_h` | Waktu proses (jam kerja) |
| `wait_h` | Waktu tunggu (jam kerja) |
| `project_code` | Proyek |
| `material_code` | CS, SS, atau LAS |
| `priority` | HIGH atau NORMAL |

## weld_load_by_month.csv
Beban las menurut bulan rilis (dipakai slide presentasi).

| Kolom | Arti |
|---|---|
| `release_month` | Bulan rilis (1 = Januari) |
| `working_days` | Jumlah hari kerja |
| `weld_hours_released` | Jam las dari spool yang dirilis bulan itu |
| `load_6_welders_pct` | Jam las dibagi kapasitas 6 welder (%) |
| `load_7_welders_pct` | Jam las dibagi kapasitas 7 welder (%) |

## repaired_welds.csv
Satu baris per las yang diperbaiki (dipakai pivot Pareto Excel).

| Kolom | Arti |
|---|---|
| `weld_id` | Kode las |
| `spool_id` | Kode spool |
| `welder_id` | Welder pengelasan pertama |
| `defect_type` | Jenis cacat |
| `project_code` | Proyek |
| `material_code` | CS, SS, atau LAS |
| `priority` | HIGH atau NORMAL |

## stage_summary.csv
Satu baris per tahap. Jam = jam kerja, per kunjungan.

| Kolom | Arti |
|---|---|
| `stage` | Nama tahap |
| `stage_order` | Urutan proses (untuk mengurutkan grafik) |
| `visits` | Jumlah kunjungan, termasuk pengulangan |
| `proc_mean_h` | Rata-rata waktu proses |
| `proc_median_h` | Nilai tengah waktu proses |
| `proc_p90_h` | 90% kunjungan di bawah waktu proses ini |
| `wait_mean_h` | Rata-rata waktu tunggu |
| `wait_median_h` | Nilai tengah waktu tunggu |
| `wait_p90_h` | 90% kunjungan di bawah waktu tunggu ini |
| `stage_lead_mean_h` | Rata-rata tunggu + proses |
| `repeat_visit_pct` | Persen kunjungan yang merupakan pengulangan karena perbaikan |
| `capacity` | Jumlah mesin/orang yang bisa bekerja bersamaan (asumsi simulasi) |
| `util_whole_period_pct` | Kesibukan, seluruh periode |
| `util_release_period_pct` | Kesibukan, selama masa rilis |
| `share_of_waiting_pct` | Porsi dari seluruh waktu tunggu |
| `avg_queue_spools` | Panjang antrean rata-rata |

## spools.csv
Satu baris per spool.

| Kolom | Arti |
|---|---|
| `spool_id` | Kode spool |
| `project_code` | Proyek |
| `line_number` | Jalur pipa |
| `material_code` | CS, SS, atau LAS |
| `service_class` | Kelas servis |
| `priority` | HIGH atau NORMAL |
| `nps_in` | Ukuran pipa (inci) |
| `schedule` | Ketebalan dinding |
| `shop_weld_count` | Jumlah las |
| `diameter_inches` | Ukuran x jumlah las |
| `weight_kg` | Berat (kg) |
| `weight_imputed` | True = berat perkiraan |
| `pwht_required` | True = perlu PWHT |
| `release_date` | Tanggal dirilis |
| `required_date` | Tanggal dibutuhkan |
| `release_week` | Senin pada minggu rilis |
| `finish_date` | Tanggal selesai QC |
| `finish_week` | Senin pada minggu selesai |
| `has_finish_time` | False = jam selesai QC hilang; kolom hasil dikosongkan |
| `lead_hours` | Lead time (jam kerja) |
| `lead_days` | Lead time (hari kerja) |
| `proc_hours` | Total waktu proses (jam kerja) |
| `wait_hours` | Total waktu tunggu (jam kerja) |
| `wait_weld_hours` | Waktu tunggu di antrean las (jam kerja) |
| `late` | True = selesai setelah tanggal dibutuhkan |
| `days_late` | Hari kalender terlambat (0 = tepat waktu) |
| `repaired` | True = ada las yang diperbaiki |

## weekly_flow.csv
Satu baris per minggu. Antrean las ada di sini.

| Kolom | Arti |
|---|---|
| `week_start` | Senin pada minggu itu |
| `working_days` | Jumlah hari kerja |
| `wip_avg_spools` | Rata-rata spool di dalam bengkel (tanpa 4 spool yang jam selesainya hilang) |
| `weld_queue_avg_spools` | Rata-rata spool menunggu las (semua spool) |
| `released_spools` | Spool dirilis (tanpa 4 spool itu) |
| `finished_spools` | Spool selesai |
| `mean_lead_days_finished` | Rata-rata lead time spool yang selesai minggu itu (hari kerja) |

## defect_pareto.csv
Satu baris per jenis cacat.

| Kolom | Arti |
|---|---|
| `defect_type` | Jenis cacat |
| `welds` | Jumlah las |
| `share_pct` | Porsi (%) |
| `cumulative_pct` | Porsi kumulatif (%) |

## repair_by_welder.csv
Satu baris per welder. Las dihitung ke welder pengelasan pertama.

| Kolom | Arti |
|---|---|
| `welder_id` | Kode welder |
| `welds` | Jumlah las |
| `repaired` | Jumlah las yang pernah diperbaiki |
| `rate_pct` | Tingkat perbaikan (%) |
| `low_pct` | Batas bawah interval kepercayaan 95% (%) |
| `high_pct` | Batas atas interval kepercayaan 95% (%) |

## repair_by_material.csv
Satu baris per material.

| Kolom | Arti |
|---|---|
| `material_code` | CS, SS, atau LAS |
| `welds` | Jumlah las |
| `repaired` | Jumlah las yang pernah diperbaiki |
| `rate_pct` | Tingkat perbaikan (%) |
| `low_pct` | Batas bawah interval kepercayaan 95% (%) |
| `high_pct` | Batas atas interval kepercayaan 95% (%) |

## whatif_30_seeds.csv
Satu baris per simulasi (30 seed x 2 jumlah welder). Seed 42 tidak termasuk.

| Kolom | Arti |
|---|---|
| `seed` | Nomor simulasi |
| `welders` | Posisi las bersamaan (6 atau 7) |
| `spools` | Jumlah spool |
| `late_pct` | Persen terlambat |
| `lead_days` | Lead time rata-rata (hari kerja) |
| `weld_util_pct` | Kesibukan posisi las (%) |
| `weld_wait_share_pct` | Porsi waktu tunggu di las (%) |

## whatif_summary.csv
Ringkasan 30 simulasi.

| Kolom | Arti |
|---|---|
| `metric` | Ukuran (sama dengan nama kolom di whatif_30_seeds.csv) |
| `scenario` | 6 welders, 7 welders, atau selisih per seed |
| `median` | Nilai tengah |
| `lowest` | Terendah |
| `highest` | Tertinggi |
