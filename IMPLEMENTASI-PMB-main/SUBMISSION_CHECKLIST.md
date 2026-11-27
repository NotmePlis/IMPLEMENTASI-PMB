# Checklist Kesesuaian PDF Minggu 3–4

| Deliverable | Bobot | Implementasi/bukti |
| --- | --- | --- |
| Database Schema | 25% | Tiga tabel utama, relasi, unique email, CHECK phone/email dasar/status, Alembic upgrade/downgrade |
| API Endpoints | 35% | POST register; GET status; PUT approve; GET stats, prefix /api/pmb |
| NIM Generator | 20% | YYYYKKK-NNNN, sequential per tahun/prodi, idempotent; transaksi database untuk concurrency |
| Unit Tests | 15% | Email/phone invalid, email duplikat, NIM sequential, approve ID invalid; tes tambahan migration dan proses bersamaan |
| AI Usage Log | 5% | AI_USAGE_LOG.md, mencatat bantuan dan verifikasi sesi ini |

Kriteria sukses: Swagger /docs tersedia; registrasi melalui browser/Postman; email duplikat ditolak; NIM otomatis saat approve; coverage minimal 80% ditegakkan dengan --cov-fail-under=80.

Bobot di atas berasal dari tugas, bukan prediksi nilai dosen. Framework yang dipilih FastAPI dan database yang dipilih SQLite, sesuai pilihan tools PDF.
