"""Pydantic v2 schemas for ValidAI."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------- Projects
class ProjectCreate(BaseModel):
    name: str
    description: str | None = None
    system_type: str | None = None
    status: str = "Draft"


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    system_type: str | None = None
    status: str | None = None


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str | None = None
    system_type: str | None = None
    status: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------- Requirements
class RequirementCreate(BaseModel):
    title: str
    description: str | None = None
    category: str | None = None
    priority: str | None = None
    status: str = "Draft"
    acceptance_criteria: str | None = None


class RequirementUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    priority: str | None = None
    status: str | None = None
    acceptance_criteria: str | None = None
    version: int | None = None


class RequirementOut(BaseModel):
    id: int
    project_id: int
    req_id: str
    title: str
    description: str | None = None
    category: str | None = None
    priority: str | None = None
    status: str
    acceptance_criteria: str | None = None
    version: int

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------- Risks
class RiskCreate(BaseModel):
    requirement_id: int | None = None
    title: str
    failure_scenario: str | None = None
    impact_area: str = "product_quality"
    severity: int = Field(ge=1, le=5)
    probability: int = Field(ge=1, le=5)
    detectability: int = Field(ge=1, le=5)
    mitigation: str | None = None
    testing_coverage: str | None = None
    rationale: str | None = None
    status: str = "Draft"


class RiskUpdate(BaseModel):
    requirement_id: int | None = None
    title: str | None = None
    failure_scenario: str | None = None
    impact_area: str | None = None
    severity: int | None = Field(default=None, ge=1, le=5)
    probability: int | None = Field(default=None, ge=1, le=5)
    detectability: int | None = Field(default=None, ge=1, le=5)
    mitigation: str | None = None
    testing_coverage: str | None = None
    rationale: str | None = None
    status: str | None = None


class RiskOut(BaseModel):
    id: int
    project_id: int
    requirement_id: int | None = None
    title: str
    failure_scenario: str | None = None
    impact_area: str
    severity: int
    probability: int
    detectability: int
    rps: int
    mitigation: str | None = None
    testing_coverage: str | None = None
    rationale: str | None = None
    status: str

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------- Test cases
class TestCaseCreate(BaseModel):
    requirement_id: int | None = None
    risk_id: int | None = None
    type: str = "functional"
    objective: str | None = None
    preconditions: str | None = None
    test_data: str | None = None
    steps: list[str] | None = None
    expected_results: str | None = None
    actual_results: str | None = None
    status: str = "Not Run"
    evidence: str | None = None
    reviewer_comments: str | None = None


class TestCaseUpdate(BaseModel):
    requirement_id: int | None = None
    risk_id: int | None = None
    type: str | None = None
    objective: str | None = None
    preconditions: str | None = None
    test_data: str | None = None
    steps: list[str] | None = None
    expected_results: str | None = None
    actual_results: str | None = None
    status: str | None = None
    evidence: str | None = None
    reviewer_comments: str | None = None


class TestCaseOut(BaseModel):
    id: int
    project_id: int
    requirement_id: int | None = None
    risk_id: int | None = None
    test_id: str
    type: str
    objective: str | None = None
    preconditions: str | None = None
    test_data: str | None = None
    steps: list[Any] | None = None
    expected_results: str | None = None
    actual_results: str | None = None
    status: str
    evidence: str | None = None
    reviewer_comments: str | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------- Defects
class DefectCreate(BaseModel):
    test_case_id: int | None = None
    title: str
    description: str | None = None
    severity: str | None = None
    status: str = "Open"


class DefectUpdate(BaseModel):
    test_case_id: int | None = None
    title: str | None = None
    description: str | None = None
    severity: str | None = None
    status: str | None = None


class DefectOut(BaseModel):
    id: int
    project_id: int
    test_case_id: int | None = None
    title: str
    description: str | None = None
    severity: str | None = None
    status: str

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------- Approvals
class ApprovalCreate(BaseModel):
    document_type: str | None = None
    document_id: str | None = None
    status: str = "Pending"
    role: str | None = None
    reviewer: str | None = None
    comments: str | None = None


class ApprovalUpdate(BaseModel):
    document_type: str | None = None
    document_id: str | None = None
    status: str | None = None
    role: str | None = None
    reviewer: str | None = None
    comments: str | None = None


class ApprovalOut(BaseModel):
    id: int
    project_id: int
    document_type: str | None = None
    document_id: str | None = None
    status: str
    role: str | None = None
    reviewer: str | None = None
    comments: str | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------- Audit / AI
class AuditLogOut(BaseModel):
    id: int
    project_id: int | None = None
    actor: str
    role: str
    action: str
    entity_type: str
    entity_id: str
    details: str | None = None
    timestamp: datetime | None = None
    prev_hash: str
    hash: str

    model_config = {"from_attributes": True}


class AIAnalysisOut(BaseModel):
    id: int
    project_id: int
    requirement_id: int | None = None
    kind: str
    model: str
    prompt_version: str
    output: dict | None = None
    citations: list[Any] | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class KnowledgeEntryOut(BaseModel):
    id: str
    source: str
    topic: str
    summary: str
    guidance: str


class RTMRow(BaseModel):
    requirement_id: int
    req_id: str
    requirement_title: str
    requirement_status: str
    risks: list[dict]
    tests: list[dict]
    test_results: dict
    defects: list[dict]
    coverage: str
