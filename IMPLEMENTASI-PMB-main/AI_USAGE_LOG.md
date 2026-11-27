# AI Usage Log

## Pelengkapan dan verifikasi — 27 November 2026

Asisten: ChatGPT (Codex). Instruksi pengguna: "lengkapi yang belum ada" setelah membandingkan PDF tugas dan source ZIP.

| Bagian | Bantuan AI | Verifikasi |
| --- | --- | --- |
| Analisis tugas | Membaca PDF dan membandingkan deliverable dengan source | Kekurangan migration/rollback, constraint, respons validasi, locking ditemukan |
| Database | Menambahkan CHECK phone, email dasar, status, kode prodi; mengaktifkan foreign key aplikasi | Insert SQL invalid ditolak dalam tes |
| Migration | Alembic upgrade/downgrade dan adopsi skema lama tanpa menghapus data | Upgrade, rollback, upgrade ulang, metadata check, dan preservasi baris diuji |
| NIM | Mengganti lock proses dengan transaksi SQLite BEGIN IMMEDIATE dan counter UPSERT | Sequential, idempotent, empat proses, rollback, penghapusan data diuji |
| API | Menyesuaikan error validasi ke 400; menangani konflik saat commit registrasi | Tes API valid/invalid dan duplikasi |
| Dokumentasi | Memperbarui panduan Windows, checklist, dan hasil verifikasi | Angka hasil berasal dari eksekusi pytest aktual |

Kode awal memang sudah memakai bantuan AI menurut log yang disertakan. Riwayat tanggal, model, persentase kontribusi, serta klaim performa pada log awal tidak diverifikasi dalam sesi ini; log ini mencatat pekerjaan dan pengujian yang dilakukan pada pelengkapan ini.

Pemahaman yang perlu dijelaskan mahasiswa: hubungan foreign key, perbedaan validasi API/constraint database, migration upgrade/downgrade, transaksi SQLite, race condition, idempotensi, dan coverage.
