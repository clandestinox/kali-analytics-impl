import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, Float, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AnalyticsHost(Base):
    __tablename__ = "analytics_hosts"
    __table_args__ = (UniqueConstraint("host_ip", name="uq_analytics_hosts_ip"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    host_ip: Mapped[str] = mapped_column(String(45), index=True, nullable=False)
    hostname: Mapped[str | None] = mapped_column(String(255))
    os: Mapped[str | None] = mapped_column(String(120))
    kernel: Mapped[str | None] = mapped_column(String(255))
    segment: Mapped[str | None] = mapped_column(String(120), index=True)
    general_status: Mapped[str] = mapped_column(String(30), default="UNKNOWN", index=True)
    authenticated_scan_status: Mapped[str] = mapped_column(String(40), default="UNKNOWN")
    last_scan: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metadata_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class AnalyticsExecutionRun(Base):
    __tablename__ = "analytics_execution_runs"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    playbook: Mapped[str] = mapped_column(String(255), nullable=False)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    target_user: Mapped[str | None] = mapped_column(String(80))
    source_file: Mapped[str | None] = mapped_column(String(255))


class AnalyticsHostResult(Base):
    __tablename__ = "analytics_host_results"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    host_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("analytics_hosts.id", ondelete="CASCADE"), index=True)
    run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("analytics_execution_runs.id", ondelete="CASCADE"), index=True)
    tasks_ok: Mapped[int] = mapped_column(Integer, default=0)
    tasks_changed: Mapped[int] = mapped_column(Integer, default=0)
    tasks_failed: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="UNKNOWN", index=True)
    error_code: Mapped[str | None] = mapped_column(String(120))
    root_cause: Mapped[str | None] = mapped_column(String(80), index=True)
    recommendation: Mapped[str | None] = mapped_column(Text)
    console_error: Mapped[str | None] = mapped_column(Text)
    source_file: Mapped[str | None] = mapped_column(String(255))


class AnalyticsVulnerabilitySummary(Base):
    __tablename__ = "analytics_vulnerabilities_summary"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    period: Mapped[str] = mapped_column(String(40), index=True)
    source_file: Mapped[str] = mapped_column(String(255))
    coverage_pct: Mapped[float | None] = mapped_column(Float)
    unique_ips: Mapped[int | None] = mapped_column(Integer)
    total_findings: Mapped[int | None] = mapped_column(Integer)
    critical: Mapped[int] = mapped_column(Integer, default=0)
    high: Mapped[int] = mapped_column(Integer, default=0)
    medium: Mapped[int] = mapped_column(Integer, default=0)
    low: Mapped[int] = mapped_column(Integer, default=0)
