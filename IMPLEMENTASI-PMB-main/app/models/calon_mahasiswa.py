from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Date, func, CheckConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum as PyEnum
from app.database import Base


class StatusPendaftaran(str, PyEnum):
    """Enum untuk status pendaftaran"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class CalonMahasiswa(Base):
    """Model untuk data calon mahasiswa"""
    
    __tablename__ = "calon_mahasiswa"
    
    __table_args__ = (
        CheckConstraint("email LIKE '%_@_%._%' AND instr(email, ' ') = 0", name="ck_calon_email"),
        CheckConstraint("((substr(phone,1,1)='0' AND length(phone) BETWEEN 10 AND 13 AND phone NOT GLOB '*[^0-9]*') OR (substr(phone,1,3)='+62' AND length(phone) BETWEEN 12 AND 15 AND substr(phone,4) NOT GLOB '*[^0-9]*'))", name="ck_calon_phone"),
        CheckConstraint("status IN ('PENDING','APPROVED','REJECTED')", name="ck_calon_status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    nama_lengkap = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=False, index=True)
    tanggal_lahir = Column(Date, nullable=False)
    alamat = Column(String(255), nullable=False)
    program_studi_id = Column(Integer, ForeignKey("program_studi.id"), nullable=False, index=True)
    jalur_masuk_id = Column(Integer, ForeignKey("jalur_masuk.id"), nullable=False, index=True)
    status = Column(Enum(StatusPendaftaran), default=StatusPendaftaran.PENDING, nullable=False, index=True)
    nim = Column(String(20), unique=True, nullable=True, index=True)  # NIM generated after approval
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    approved_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    program_studi = relationship("ProgramStudi")
    jalur_masuk = relationship("JalurMasuk")
    
    def __repr__(self):
        return f"<CalonMahasiswa(id={self.id}, nama={self.nama_lengkap}, email={self.email}, nim={self.nim})>"
