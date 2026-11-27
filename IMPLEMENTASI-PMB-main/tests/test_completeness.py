"""Regression tests for assignment gaps: DB constraints, rollback, and concurrency."""
from concurrent.futures import ProcessPoolExecutor
from datetime import date
import multiprocessing
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import CalonMahasiswa, JalurMasuk, ProgramStudi
from app.utils.nim_generator import generate_nim


def make_engine(url):
    engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})
    @event.listens_for(engine, "connect")
    def foreign_keys(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")
    return engine


def allocate_in_process(args):
    """Each worker owns its engine/session, as independent server workers do."""
    url, calon_id = args
    engine = make_engine(url)
    try:
        with sessionmaker(bind=engine)() as db:
            nim = generate_nim(calon_id, 2026, "001", db)
            db.commit()
            return nim
    finally:
        engine.dispose()


@pytest.fixture
def database(tmp_path):
    url = "sqlite:///" + str(tmp_path / "fresh.db")
    engine = make_engine(url)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    with sessionmaker(bind=engine)() as db:
        db.add(ProgramStudi(id=1, kode="001", nama="TI", fakultas="Teknik"))
        db.add(JalurMasuk(id=1, kode="SNBP", nama="SNBP"))
        db.commit()
    yield url, engine, config
    engine.dispose()


def candidate(index=1):
    return dict(nama_lengkap="Calon Test", email=f"test{index}@example.com",
                phone="+628123456789", tanggal_lahir=date(2005, 1, 1),
                alamat="Alamat pengujian", program_studi_id=1, jalur_masuk_id=1)


@pytest.fixture
def api(database):
    _, engine, _ = database
    previous = app.dependency_overrides.copy()
    def override():
        with sessionmaker(bind=engine)() as db:
            yield db
    app.dependency_overrides[get_db] = override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    app.dependency_overrides.update(previous)


@pytest.mark.parametrize("field,value", [
    ("email", "invalid-email"), ("phone", "abc"), ("status", "INVALID"),
    ("program_studi_id", 999), ("jalur_masuk_id", 999),
])
def test_database_rejects_invalid_direct_insert(database, field, value):
    _, engine, _ = database
    # Raw SQL bypasses Pydantic and the ORM enum converter.
    data = candidate()
    data.update(status="PENDING", **{field: value}) if field != "status" else data.update(status=value)
    sql = """INSERT INTO calon_mahasiswa
        (nama_lengkap,email,phone,tanggal_lahir,alamat,program_studi_id,jalur_masuk_id,status,created_at,updated_at)
        VALUES (:nama_lengkap,:email,:phone,:tanggal_lahir,:alamat,:program_studi_id,:jalur_masuk_id,:status,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"""
    with engine.connect() as connection:
        with pytest.raises(IntegrityError):
            connection.execute(text(sql), data)
        connection.rollback()


def test_database_duplicate_email(database):
    _, engine, _ = database
    with sessionmaker(bind=engine)() as db:
        db.add(CalonMahasiswa(**candidate()))
        db.commit()
        db.add(CalonMahasiswa(**candidate()))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_migration_rollback_and_upgrade(database):
    _, engine, config = database
    command.downgrade(config, "base")
    assert "calon_mahasiswa" not in inspect(engine).get_table_names()
    assert "nim_sequence" not in inspect(engine).get_table_names()
    command.upgrade(config, "head")
    assert {"calon_mahasiswa", "program_studi", "jalur_masuk", "nim_sequence"} <= set(inspect(engine).get_table_names())
    command.check(config)


@pytest.mark.parametrize("field,value", [("phone", "123"), ("email", "invalid")])
def test_invalid_registration_returns_400(api, field, value):
    data = candidate()
    data["tanggal_lahir"] = "2005-01-01"
    data[field] = value
    assert api.post("/api/pmb/register", json=data).status_code == 400


def test_invalid_prodi_cannot_later_break_approval(api):
    response = api.post("/api/master/program-studi", json={"kode": "ABC", "nama": "Test", "fakultas": "Teknik"})
    assert response.status_code == 400
    assert api.put("/api/pmb/approve/999", json={}).status_code == 404


def test_swagger_and_health(api):
    assert api.get("/docs").status_code == 200
    assert api.get("/openapi.json").status_code == 200
    assert api.get("/health").json()["status"] == "healthy"
    assert api.get("/").json()["docs"] == "/docs"


def test_nim_multi_process_sequential_and_idempotent(database):
    url, engine, _ = database
    with sessionmaker(bind=engine)() as db:
        rows = [CalonMahasiswa(**candidate(i)) for i in range(8)]
        db.add_all(rows)
        db.commit()
        ids = [row.id for row in rows]
    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=4, mp_context=context) as pool:
        nims = list(pool.map(allocate_in_process, [(url, i) for i in ids]))
        # Multiple processes retrying the SAME registration must get its old NIM.
        repeated = list(pool.map(allocate_in_process, [(url, ids[0])] * 4))
    assert len(set(nims)) == 8
    assert sorted(int(nim[-4:]) for nim in nims) == list(range(1, 9))
    assert repeated == [nims[0]] * 4


def test_allocation_and_approval_rollback_together(database):
    _, engine, _ = database
    with sessionmaker(bind=engine)() as db:
        row = CalonMahasiswa(**candidate())
        db.add(row)
        db.commit()
        row_id = row.id
        assert generate_nim(row_id, 2026, "001", db).endswith("0001")
        db.rollback()
        assert db.get(CalonMahasiswa, row_id).nim is None
        assert generate_nim(row_id, 2026, "001", db).endswith("0001")
        db.commit()


def test_deleted_registration_does_not_reuse_number(database):
    _, engine, _ = database
    with sessionmaker(bind=engine)() as db:
        first = CalonMahasiswa(**candidate(1))
        db.add(first)
        db.commit()
        assert generate_nim(first.id, 2026, "001", db).endswith("0001")
        db.commit()
        db.delete(first)
        db.commit()
        second = CalonMahasiswa(**candidate(2))
        db.add(second)
        db.commit()
        assert generate_nim(second.id, 2026, "001", db).endswith("0002")
        db.commit()


def test_migrate_legacy_database_preserves_rows(tmp_path):
    """Original schema: no migration history and no CHECK constraints."""
    url = "sqlite:///" + str(tmp_path / "legacy.db")
    engine = make_engine(url)
    import sqlalchemy as sa
    legacy = sa.MetaData()
    for table in Base.metadata.sorted_tables:
        if table.name != "nim_sequence":
            clone = table.to_metadata(legacy)
            for constraint in list(clone.constraints):
                if isinstance(constraint, sa.CheckConstraint):
                    clone.constraints.remove(constraint)
    legacy.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        db.add(ProgramStudi(id=1, kode="001", nama="TI", fakultas="Teknik"))
        db.add(JalurMasuk(id=1, kode="SNBP", nama="SNBP"))
        db.commit()
        db.add(CalonMahasiswa(**candidate()))
        db.commit()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.attributes["database_url"] = url
    command.upgrade(config, "head")
    command.check(config)
    with sessionmaker(bind=engine)() as db:
        row = db.query(CalonMahasiswa).one()
        assert row.email == "test1@example.com"
        assert generate_nim(row.id, 2026, "001", db) == "2026001-0001"
        db.commit()
    engine.dispose()


def approve_in_process(args):
    url, calon_id = args
    engine = make_engine(url)
    def override():
        with sessionmaker(bind=engine)() as db:
            yield db
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            response = client.put(f"/api/pmb/approve/{calon_id}", json={})
            assert response.status_code == 200, response.text
            return response.json()["nim"]
    finally:
        engine.dispose()


def test_concurrent_api_approvals(database):
    url, engine, _ = database
    with sessionmaker(bind=engine)() as db:
        rows = [CalonMahasiswa(**candidate(i)) for i in range(4)]
        db.add_all(rows)
        db.commit()
        ids = [row.id for row in rows]
    with ProcessPoolExecutor(max_workers=4, mp_context=multiprocessing.get_context("spawn")) as pool:
        nims = list(pool.map(approve_in_process, [(url, i) for i in ids]))
        retries = list(pool.map(approve_in_process, [(url, ids[0])] * 4))
    assert len(set(nims)) == 4
    assert retries == [nims[0]] * 4
    with sessionmaker(bind=engine)() as db:
        assert all(row.status.value == "approved" and row.approved_at is not None for row in db.query(CalonMahasiswa).all())
