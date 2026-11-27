# Implementasi Modul PMB — Minggu 3–4

REST API penerimaan mahasiswa baru, memakai FastAPI, SQLAlchemy, SQLite, Alembic, dan pytest. Tiga tabel domain: calon_mahasiswa, program_studi, jalur_masuk. Tabel tambahan nim_sequence menyimpan nomor terakhir per tahun/prodi.

## Menjalankan (Windows)

Gunakan Python 3.10–3.12 dan SQLite 3.35 atau lebih baru. Buka terminal pada folder proyek hasil ekstrak:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python seed_data.py
.venv\Scripts\python -m uvicorn app.main:app --reload
```

`seed_data.py` menjalankan migration terlebih dahulu lalu mengisi master data awal.
Buka http://127.0.0.1:8000/docs untuk mencoba registrasi melalui Swagger (klik endpoint, Try it out, isi JSON, Execute). Form web terpisah tidak diperlukan untuk pengujian browser/Postman dalam tugas.

Untuk Linux/macOS, ganti `.venv\Scripts\python` dengan `.venv/bin/python`.

## Alur demo untuk dosen

1. POST `/api/pmb/register` menggunakan contoh JSON di bawah.
2. GET `/api/pmb/status/1`: status `pending`, NIM masih kosong.
3. PUT `/api/pmb/approve/1` dengan body `{}`: status `approved`, NIM terbentuk.
4. Approve lagi: NIM tetap sama.
5. Ulangi pendaftaran dengan email sama: HTTP 409.
6. GET `/api/pmb/stats`: lihat jumlah total dan per status/prodi/jalur.

```json
{
  "nama_lengkap": "Nabil Maulana Hafiz",
  "email": "nabil@example.com",
  "phone": "081234567890",
  "tanggal_lahir": "2005-01-15",
  "alamat": "Bekasi, Jawa Barat",
  "program_studi_id": 1,
  "jalur_masuk_id": 1
}
```

ID contoh mengasumsikan database baru setelah seed. Gunakan ID dari respons registrasi jika datanya sudah bertambah.

## Endpoint wajib

| Method | Path | Hasil |
| --- | --- | --- |
| POST | /api/pmb/register | Registrasi, HTTP 201 |
| GET | /api/pmb/status/{id} | Data dan status |
| PUT | /api/pmb/approve/{id} | Approve + generate NIM; body `{}` |
| GET | /api/pmb/stats | Total, status, prodi, jalur |

Endpoint tambahan: master prodi/jalur, daftar pendaftar, reject, dan health.
Kesalahan input menghasilkan 400, ID tidak ditemukan 404, email duplikat 409.

## Database dan validasi

- Email unik di database; API memakai EmailStr dan menyimpan email lowercase.
- CHECK database menolak format email dasar yang salah. Validasi lengkap email dilakukan pada API.
- Nomor HP Indonesia: `0` + 9–12 digit atau `+62` + 9–12 digit. API menormalkan ke +62. CHECK database juga memeriksa format.
- Enum Python status: pending/approved/rejected. Penyimpanan SQLAlchemy enum menggunakan PENDING/APPROVED/REJECTED dan dibatasi CHECK database.
- Foreign key ke prodi/jalur diperiksa pada API dan diaktifkan pada koneksi SQLite aplikasi.
- Kode prodi tepat tiga digit, dibatasi API dan database.

## NIM dan transaksi

Format `YYYYKKK-NNNN`, misalnya `2026001-0001`; tahun mengikuti waktu approve.
Nomor urut tersendiri untuk kombinasi tahun/prodi. NIM yang sudah ada dikembalikan tanpa alokasi ulang.

`BEGIN IMMEDIATE` mengunci transaksi penulis SQLite sebelum membaca data calon. Counter dinaikkan dengan UPSERT, lalu NIM, status, dan approved_at di-commit bersama. Penguncian berlaku antarproses server; tidak bergantung pada threading.Lock. Counter tetap naik saat data lama dihapus. Batas 9999 per tahun/prodi ditolak jika habis. Pemanggil utility generate_nim wajib commit/rollback transaksi.

Backend yang didukung versi ini adalah SQLite. File database harus berada pada disk lokal yang mendukung locking SQLite; konfigurasi MySQL memerlukan penyesuaian migration dan alokasi counter.

## Migration dan rollback

Migration berada di `migrations/versions/0001_pmb.py`.

```powershell
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python -m alembic current
.venv\Scripts\python -m alembic check
```

`seed_data.py` sudah otomatis melakukan upgrade, sehingga perintah upgrade manual bersifat opsional untuk instalasi awal.

Database lama dari ZIP awal juga dapat di-upgrade: hentikan server, buat salinan backup `pmb.db`, lalu jalankan `alembic upgrade head`. Migration mempertahankan baris lama dan menambah CHECK/counter. Data lama yang melanggar constraint harus diperbaiki terlebih dahulu; migration tidak menghapusnya otomatis. Uji adopsi skema lama tersedia dalam suite.

Rollback berikut khusus database percobaan: perintah ini menghapus seluruh tabel PMB beserta datanya. Backup sebelum memakai rollback.

```powershell
.venv\Scripts\python -m alembic downgrade base
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python seed_data.py
```

Rollback lalu upgrade diuji menggunakan database sementara.
Konfigurasi opsional `.env`: `DATABASE_URL=sqlite:///./pmb.db`.

## Pengujian

```powershell
.venv\Scripts\python -m pytest tests/ --cov=app --cov-report=term-missing --cov-fail-under=80
```

Hasil verifikasi terdapat di `FINAL_VERIFICATION.md` dan `TEST_RESULTS.txt`. Tes mencakup email/phone, duplikasi, status, sequential/idempotent NIM, constraint SQL langsung, migration/rollback, adopsi database lama, pembatalan transaksi, serta alokasi dan approve serentak dari empat proses.

Tes memakai database pengujian, tidak memakai pmb.db aplikasi. Database, cache Python, virtualenv, dan coverage biner tidak disertakan dalam ZIP untuk GitHub.

## Batas penggunaan

Ini implementasi tugas kuliah dan belum memiliki autentikasi admin; endpoint approve tidak boleh dibuka ke internet sebagai layanan produksi tanpa kontrol akses. Tidak ada klaim benchmark performa.
