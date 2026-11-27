"""SQLite NIM allocation. Caller commits allocation and approval together."""
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.models import CalonMahasiswa


def begin_nim_transaction(db: Session):
    """SQLite reserves the database writer before reading registration state.

    BEGIN IMMEDIATE works across threads AND separate server processes.
    The transaction stays open until the caller commits/rolls back.
    """
    connection = db.connection()
    if connection.dialect.name != "sqlite":
        raise ValueError("Implementasi ini menggunakan SQLite")
    raw = connection.connection.driver_connection
    if not raw.in_transaction:
        connection.exec_driver_sql("BEGIN IMMEDIATE")


def generate_nim(calon_id: int, tahun: int, kode_prodi: str, db: Session) -> str:
    if type(tahun) is not int or not 2000 <= tahun <= 2100:
        raise ValueError(f"Tahun tidak valid: {tahun}")
    if not isinstance(kode_prodi, str) or len(kode_prodi) != 3 or not kode_prodi.isascii() or not kode_prodi.isdigit():
        raise ValueError("Kode prodi harus 3 digit")
    begin_nim_transaction(db)
    calon = db.query(CalonMahasiswa).populate_existing().filter_by(id=calon_id).first()
    if calon is None:
        raise ValueError("Calon mahasiswa tidak ditemukan")
    if calon.nim:
        return calon.nim
    if calon.program_studi.kode != kode_prodi:
        raise ValueError("Kode prodi tidak sesuai data pendaftar")
    prefix = f"{tahun}{kode_prodi}"
    # MAX also supports previously issued NIMs; deletion never reuses the counter.
    last = db.execute(text("SELECT coalesce(max(cast(substr(nim,9) AS INTEGER)),0) FROM calon_mahasiswa WHERE nim LIKE :pattern"), {"pattern": prefix + "-%"}).scalar_one()
    result = db.execute(text("""
        INSERT INTO nim_sequence(prefix,last_number) VALUES (:prefix,:number)
        ON CONFLICT(prefix) DO UPDATE SET last_number=max(nim_sequence.last_number,:previous)+1
        WHERE max(nim_sequence.last_number,:previous) < 9999
        RETURNING last_number
    """), {"prefix": prefix, "number": min(last + 1, 9999), "previous": last}).scalar_one_or_none()
    if result is None or last >= 9999:
        raise ValueError("Nomor urut NIM untuk tahun/prodi ini sudah habis")
    calon.nim = f"{prefix}-{result:04d}"
    db.flush()
    return calon.nim


def validate_nim_format(nim: str) -> bool:
    """
    Validasi format NIM
    
    Args:
        nim: NIM string
    
    Returns:
        True jika format valid, False sebaliknya
    """
    import re
    # Format: YYYY[3digit]-XXXX
    pattern = r'^\d{4}\d{3}-\d{4}$'
    return bool(re.match(pattern, nim))


def parse_nim(nim: str) -> dict:
    """
    Parse NIM menjadi komponennya
    
    Args:
        nim: NIM string (e.g., '2025001-0001')
    
    Returns:
        Dictionary dengan keys: tahun, kode_prodi, running_number
    
    Raises:
        ValueError: Jika format NIM tidak valid
    """
    if not validate_nim_format(nim):
        raise ValueError(f"Format NIM tidak valid: {nim}")
    
    tahun = int(nim[:4])
    kode_prodi = nim[4:7]
    running_number = int(nim[8:])
    
    return {
        'tahun': tahun,
        'kode_prodi': kode_prodi,
        'running_number': running_number
    }
