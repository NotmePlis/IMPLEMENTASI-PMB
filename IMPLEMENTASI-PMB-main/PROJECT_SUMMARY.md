# Ringkasan Proyek

Sistem PMB untuk tugas Minggu 3–4: registrasi calon mahasiswa, status pendaftaran, persetujuan dengan NIM otomatis, dan statistik. Implementasi memakai FastAPI, SQLAlchemy, SQLite, dan Alembic.

Struktur: `app/models` untuk ORM, `app/schemas` untuk Pydantic, `app/routers` untuk API, `app/utils` untuk validasi/NIM, `migrations` untuk perubahan skema, `tests` untuk unit/integrasi/concurrency.

NIM disusun dari tahun approve, kode prodi tiga digit, dan urutan empat digit. Utility tidak melakukan commit sendiri: endpoint menyimpan NIM dan persetujuan dalam satu transaksi SQLite.

Panduan: README.md. Pemetaan tugas: SUBMISSION_CHECKLIST.md. Hasil aktual: FINAL_VERIFICATION.md dan TEST_RESULTS.txt.
