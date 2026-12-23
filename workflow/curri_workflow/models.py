from typing import Any, Literal

from pydantic import BaseModel, Field


class IngestionInput(BaseModel):
    method: str | None = None
    headers: dict[str, str] = Field(default_factory=dict)
    body: dict[str, Any] | None = None
    backfill: bool = False
    source_paths: list[str] = Field(default_factory=list)
    offset: int = Field(default=0, ge=0)
    max_files: int | None = Field(default=None, ge=1, le=100)


class SourceRef(BaseModel):
    path: str
    commit: str
    revision: str


class ResolveResult(BaseModel):
    refs: list[SourceRef] = Field(default_factory=list)
    naechster_offset: int | None = None


class Klassenangabe(BaseModel):
    id: str
    titel: str


class ClassDiscovery(BaseModel):
    fach: str
    klassen: list[Klassenangabe]


class AgentResult(BaseModel):
    status: Literal["success", "error"]
    pull_request_url: str | None = None
    bericht: str = ""
    unklar: list[str] = Field(default_factory=list)
    fehler: str | None = None


class IngestionResult(BaseModel):
    status: Literal["success", "error"]
    source_path: str
    klasse_id: str
    pull_request_url: str | None = None
    bericht: str = ""
    unklar: list[str] = Field(default_factory=list)
    fehler: str | None = None


class WorkflowResult(BaseModel):
    status: Literal["success", "partial", "error", "ignored"]
    quellen: int
    ergebnisse: list[IngestionResult] = Field(default_factory=list)
    naechster_offset: int | None = None
