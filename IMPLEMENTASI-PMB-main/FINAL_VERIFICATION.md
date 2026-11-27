# Verifikasi Akhir — 27 November 2026

Lingkungan pengujian: Python 3.12.14; dependency dipasang dari requirements.txt (pytest-cov 4.1.0).

Perintah:

```sh
python -m pytest tests/ --cov=app --cov-report=term-missing --cov-fail-under=80
```

Hasil aktual: **55 passed**, **85.00% coverage app** (440 statements; 66 belum tercakup). Ambang 80% lolos. Output penuh: TEST_RESULTS.txt. Coverage ini adalah statement coverage folder app, bukan jaminan semua skenario teruji.

Verifikasi tambahan: instalasi database kosong melalui seed_data.py, seed kedua tidak menggandakan data, alembic check tanpa perubahan model, serta smoke test register → approve → approve ulang → duplikat email → stats menggunakan koneksi aplikasi.

Yang diverifikasi dalam suite:

- Empat endpoint wajib dan error validasi input.
- Format, urutan, dan idempotensi NIM.
- SQL langsung menolak email/phone/status invalid serta foreign key salah.
- Unique email di database.
- Migration upgrade, downgrade base, upgrade lagi, dan perbandingan metadata.
- Adopsi skema database lama dengan data tetap ada.
- Delapan alokasi NIM dari empat proses, termasuk retry satu calon.
- Empat approve API dari proses berbeda, termasuk retry serentak calon sama.
- Rollback alokasi tidak meninggalkan NIM; nomor tidak dipakai ulang setelah data dihapus.

Migration dan penguncian versi ini khusus SQLite. CHECK email database adalah pemeriksaan format dasar; EmailStr pada API melakukan validasi email lebih lengkap. Semua endpoint admin masih untuk demonstrasi lokal tugas.
