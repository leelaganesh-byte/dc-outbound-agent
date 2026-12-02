from __future__ import annotations
import enum
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, Enum as SAEnum,
    ForeignKey, JSON, Index, create_engine
)
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession


class Base(DeclarativeBase):
    pass


class CallDisposition(str, enum.Enum):
    connected_interested   = "connected_interested"
    connected_not_interested = "connected_not_interested"
    callback_requested     = "callback_requested"
    appointment_booked     = "appointment_booked"
    wrong_number           = "wrong_number"
    dnc                    = "dnc"
    voicemail              = "voicemail"
    no_answer              = "no_answer"
    busy                   = "busy"
    failed                 = "failed"
    pending                = "pending"


class CallMode(str, enum.Enum):
    instant_callback = "instant_callback"   # Mode A
    icp_campaign     = "icp_campaign"       # Mode B


class Client(Base):
    __tablename__ = "clients"
    id          = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    name        = Column(String(128), nullable=False)
    ghl_token   = Column(Text, nullable=False)
    location_id = Column(String(64), nullable=False)
    config_path = Column(String(256))          # path to YAML
    is_active   = Column(Boolean, default=True)
    paused      = Column(Boolean, default=False)
    created_at  = Column(DateTime, default=datetime.utcnow)


class Lead(Base):
    __tablename__ = "leads"
    __table_args__ = (
        Index("ix_leads_client_phone", "client_id", "phone"),
    )
    id              = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id       = Column(String(64), ForeignKey("clients.id"), nullable=False)
    ghl_contact_id  = Column(String(64))
    phone           = Column(String(20), nullable=False)      # E.164
    first_name      = Column(String(64))
    email           = Column(String(128))
    source          = Column(String(64))
    form_data       = Column(JSON)                             # raw form fields
    consent_given   = Column(Boolean, default=False)
    consent_source  = Column(String(128))
    consent_at      = Column(DateTime)
    is_dnc          = Column(Boolean, default=False)
    attempts        = Column(Integer, default=0)
    next_attempt_at = Column(DateTime)
    created_at      = Column(DateTime, default=datetime.utcnow)
    calls           = relationship("CallRecord", back_populates="lead")


class CallRecord(Base):
    __tablename__ = "call_records"
    id              = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id       = Column(String(64), ForeignKey("clients.id"), nullable=False)
    lead_id         = Column(String(64), ForeignKey("leads.id"), nullable=False)
    call_mode       = Column(SAEnum(CallMode), nullable=False)
    disposition     = Column(SAEnum(CallDisposition), default=CallDisposition.pending)
    plivo_call_uuid = Column(String(64))
    caller_number   = Column(String(20))
    callee_number   = Column(String(20))
    language        = Column(String(10))
    llm_provider    = Column(String(32))           # which provider handled the call
    # Timing
    initiated_at    = Column(DateTime, default=datetime.utcnow)
    answered_at     = Column(DateTime)
    ended_at        = Column(DateTime)
    duration_seconds = Column(Float)
    # Per-stage latency (ms)
    latency_stt_ms  = Column(Float)
    latency_llm_ms  = Column(Float)
    latency_tts_ms  = Column(Float)
    # Outcomes
    transcript      = Column(Text)
    summary         = Column(Text)
    qual_answers    = Column(JSON)
    appointment_dt  = Column(DateTime)
    # Compliance audit
    consent_verified   = Column(Boolean, default=False)
    dnc_checked        = Column(Boolean, default=False)
    disclosure_played  = Column(Boolean, default=False)
    number_policy_ok   = Column(Boolean, default=False)
    # GHL write-back
    ghl_note_id        = Column(String(64))
    ghl_opp_stage      = Column(String(64))
    ghl_appt_id        = Column(String(64))
    # Errors
    error_message      = Column(Text)
    lead               = relationship("Lead", back_populates="calls")


class DNCEntry(Base):
    __tablename__ = "dnc"
    phone      = Column(String(20), primary_key=True)
    client_id  = Column(String(64), ForeignKey("clients.id"))   # None = global
    reason     = Column(String(128))
    added_at   = Column(DateTime, default=datetime.utcnow)


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    key        = Column(String(128), primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Campaign(Base):
    __tablename__ = "campaigns"
    id          = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id   = Column(String(64), ForeignKey("clients.id"), nullable=False)
    name        = Column(String(128), nullable=False)
    icp_pdf     = Column(String(256))
    profile     = Column(JSON)              # CampaignProfile JSON
    status      = Column(String(32), default="draft")  # draft|active|paused|done
    created_at  = Column(DateTime, default=datetime.utcnow)


# ─── Async engine / session factory ──────────────────────────────
_engine = None
_session_factory = None


def init_db(database_url: str):
    global _engine, _session_factory
    _engine = create_async_engine(database_url, echo=False)
    _session_factory = async_sessionmaker(_engine, expire_on_commit=False, class_=AsyncSession)


async def create_tables():
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def get_session() -> AsyncSession:
    return _session_factory()
