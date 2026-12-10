"""SQLAlchemy models for ValidAI. Field names follow the shared data model exactly."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    system_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="Draft", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)

    requirements: Mapped[list["Requirement"]] = relationship("Requirement", back_populates="project", cascade="all, delete-orphan")
    risks: Mapped[list["Risk"]] = relationship("Risk", back_populates="project", cascade="all, delete-orphan")
    test_cases: Mapped[list["TestCase"]] = relationship("TestCase", back_populates="project", cascade="all, delete-orphan")
    defects: Mapped[list["Defect"]] = relationship("Defect", back_populates="project", cascade="all, delete-orphan")
    approvals: Mapped[list["Approval"]] = relationship("Approval", back_populates="project", cascade="all, delete-orphan")
    audit_logs: Mapped[list["AuditLog"]] = relationship("AuditLog", back_populates="project", cascade="all, delete-orphan")
    ai_analyses: Mapped[list["AIAnalysis"]] = relationship("AIAnalysis", back_populates="project", cascade="all, delete-orphan")


class Requirement(Base):
    __tablename__ = "requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    req_id: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    priority: Mapped[str | None] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="Draft", nullable=False)
    acceptance_criteria: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="requirements")
    risks: Mapped[list["Risk"]] = relationship("Risk", back_populates="requirement")
    test_cases: Mapped[list["TestCase"]] = relationship("TestCase", back_populates="requirement")


class Risk(Base):
    __tablename__ = "risks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    requirement_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("requirements.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    failure_scenario: Mapped[str | None] = mapped_column(Text, nullable=True)
    impact_area: Mapped[str] = mapped_column(String(100), nullable=False)  # patient_safety | product_quality | data_integrity
    severity: Mapped[int] = mapped_column(Integer, nullable=False)
    probability: Mapped[int] = mapped_column(Integer, nullable=False)
    detectability: Mapped[int] = mapped_column(Integer, nullable=False)
    rps: Mapped[int] = mapped_column(Integer, nullable=False)  # severity * probability * detectability
    mitigation: Mapped[str | None] = mapped_column(Text, nullable=True)
    testing_coverage: Mapped[str | None] = mapped_column(Text, nullable=True)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="Draft", nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="risks")
    requirement: Mapped["Requirement | None"] = relationship("Requirement", back_populates="risks")
    test_cases: Mapped[list["TestCase"]] = relationship("TestCase", back_populates="risk")


class TestCase(Base):
    __tablename__ = "test_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    requirement_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("requirements.id"), nullable=True, index=True)
    risk_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("risks.id"), nullable=True, index=True)
    test_id: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[str] = mapped_column("type", String(50), nullable=False)  # SIT/UAT/functional/negative/boundary/data_integrity/access_control
    objective: Mapped[str | None] = mapped_column(Text, nullable=True)
    preconditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    test_data: Mapped[str | None] = mapped_column(Text, nullable=True)
    steps: Mapped[list | None] = mapped_column(JSON, nullable=True)
    expected_results: Mapped[str | None] = mapped_column(Text, nullable=True)
    actual_results: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="Not Run", nullable=False)  # Not Run/Pass/Fail/Blocked
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewer_comments: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="test_cases")
    requirement: Mapped["Requirement | None"] = relationship("Requirement", back_populates="test_cases")
    risk: Mapped["Risk | None"] = relationship("Risk", back_populates="test_cases")


class Defect(Base):
    __tablename__ = "defects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    test_case_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("test_cases.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str | None] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="Open", nullable=False)  # Open/In Progress/Resolved/Closed

    project: Mapped["Project"] = relationship("Project", back_populates="defects")


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    document_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    document_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="Pending", nullable=False)  # Pending/Approved/Rejected
    role: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reviewer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="approvals")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(255), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="GENESIS")
    hash: Mapped[str] = mapped_column(String(64), nullable=False)

    project: Mapped["Project | None"] = relationship("Project", back_populates="audit_logs")


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    requirement_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("requirements.id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(100), nullable=False)  # requirements_review/risk_assessment/test_generation/rtm_summary
    model: Mapped[str] = mapped_column(String(255), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(100), nullable=False)
    output: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    citations: Mapped[list | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="ai_analyses")
