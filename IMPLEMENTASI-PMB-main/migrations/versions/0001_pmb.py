"""Initial PMB schema, constraints, sequence counter; reversible to base."""
from alembic import op
import sqlalchemy as sa
revision = "0001_pmb"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Adopt an unversioned database from the original ZIP without deleting rows.
    existing = set(sa.inspect(op.get_bind()).get_table_names()) if not op.get_context().as_sql else set()
    legacy = {"program_studi", "jalur_masuk", "calon_mahasiswa"}
    if existing & legacy:
        if not legacy <= existing:
            raise RuntimeError("Database lama tidak lengkap; pulihkan backup sebelum migrasi")
        for table, checks in {
            "program_studi": [("ck_prodi_kode", "length(kode)=3 AND kode NOT GLOB '*[^0-9]*'")],
            "calon_mahasiswa": [
                ("ck_calon_email", "email LIKE '%_@_%._%' AND instr(email, ' ') = 0"),
                ("ck_calon_phone", "((substr(phone,1,1)='0' AND length(phone) BETWEEN 10 AND 13 AND phone NOT GLOB '*[^0-9]*') OR (substr(phone,1,3)='+62' AND length(phone) BETWEEN 12 AND 15 AND substr(phone,4) NOT GLOB '*[^0-9]*'))"),
                ("ck_calon_status", "status IN ('PENDING','APPROVED','REJECTED')"),
            ],
        }.items():
            names = {c["name"] for c in sa.inspect(op.get_bind()).get_check_constraints(table)}
            with op.batch_alter_table(table) as batch:
                for name, expression in checks:
                    if name not in names:
                        batch.create_check_constraint(name, expression)
        if "nim_sequence" not in existing:
            op.create_table("nim_sequence",
                sa.Column("prefix", sa.String(7), primary_key=True),
                sa.Column("last_number", sa.Integer, nullable=False),
                sa.CheckConstraint("last_number BETWEEN 0 AND 9999", name="ck_sequence_range"))
        return
    op.create_table("program_studi",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kode", sa.String(3), nullable=False),
        sa.Column("nama", sa.String(100), nullable=False),
        sa.Column("fakultas", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.CheckConstraint("length(kode)=3 AND kode NOT GLOB '*[^0-9]*'", name="ck_prodi_kode"))
    op.create_table("jalur_masuk",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kode", sa.String(20), nullable=False),
        sa.Column("nama", sa.String(100), nullable=False),
        sa.Column("deskripsi", sa.String(255)),
        sa.Column("created_at", sa.DateTime, nullable=False))
    op.create_table("calon_mahasiswa",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nama_lengkap", sa.String(100), nullable=False),
        sa.Column("email", sa.String(100), nullable=False),
        sa.Column("phone", sa.String(20), nullable=False),
        sa.Column("tanggal_lahir", sa.Date, nullable=False),
        sa.Column("alamat", sa.String(255), nullable=False),
        sa.Column("program_studi_id", sa.Integer, sa.ForeignKey("program_studi.id"), nullable=False),
        sa.Column("jalur_masuk_id", sa.Integer, sa.ForeignKey("jalur_masuk.id"), nullable=False),
        sa.Column("status", sa.String(8), nullable=False),
        sa.Column("nim", sa.String(20)),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("approved_at", sa.DateTime),
        sa.Column("updated_at", sa.DateTime, nullable=False),
        sa.CheckConstraint("email LIKE '%_@_%._%' AND instr(email, ' ') = 0", name="ck_calon_email"),
        sa.CheckConstraint("((substr(phone,1,1)='0' AND length(phone) BETWEEN 10 AND 13 AND phone NOT GLOB '*[^0-9]*') OR (substr(phone,1,3)='+62' AND length(phone) BETWEEN 12 AND 15 AND substr(phone,4) NOT GLOB '*[^0-9]*'))", name="ck_calon_phone"),
        sa.CheckConstraint("status IN ('PENDING','APPROVED','REJECTED')", name="ck_calon_status"))
    op.create_table("nim_sequence",
        sa.Column("prefix", sa.String(7), primary_key=True),
        sa.Column("last_number", sa.Integer, nullable=False),
        sa.CheckConstraint("last_number BETWEEN 0 AND 9999", name="ck_sequence_range"))
    for table, columns in {
        "program_studi": ["id", "kode"],
        "jalur_masuk": ["id", "kode"],
        "calon_mahasiswa": ["id", "email", "phone", "program_studi_id", "jalur_masuk_id", "status", "nim", "created_at"],
    }.items():
        for column in columns:
            op.create_index(f"ix_{table}_{column}", table, [column], unique=column in ("kode", "email", "nim"))


def downgrade():
    for table in ("nim_sequence", "calon_mahasiswa", "jalur_masuk", "program_studi"):
        op.drop_table(table)
