from typing import Any, Literal

from pydantic import BaseModel, Field


class IngestionInput(BaseModel):
    method: str | None = None
    headers: dict[str, str] = Field(default_factory=dict)
    body: dict[str, Any] | None = None
    backfill: bool = False
    prefix: str | None = None
    source_paths: list[str] = Field(default_factory=list)
    offset: int = Field(default=0, ge=0)
    limit: int | None = Field(default=None, ge=1, le=1000)
    batch_size: int = Field(default=10, ge=1, le=1000)


class SourceRef(BaseModel):
    path: str
    commit: str
    revision: str


class ResolveResult(BaseModel):
    refs: list[SourceRef] = Field(default_factory=list)
    naechster_offset: int | None = None


class AgentResult(BaseModel):
    status: Literal["success", "error"]
    pull_request_url: str | None = None
    bericht: str = ""
    unklar: list[str] = Field(default_factory=list)
    fehler: str | None = None


class BatchResult(BaseModel):
    status: Literal["success", "error"]
    quellen: list[str] = Field(default_factory=list)
    pull_request_url: str | None = None
    bericht: str = ""
    unklar: list[str] = Field(default_factory=list)
    fehler: str | None = None


class WorkflowResult(BaseModel):
    status: Literal["success", "partial", "error", "ignored"]
    quellen: int
    batches: list[BatchResult] = Field(default_factory=list)
    naechster_offset: int | None = None
