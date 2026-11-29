from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class TournamentCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"name": "Copa de seis", "participants": ["Ana", "Bruno", "Carla", "Diego", "Elena", "Fabio"]},
        {"name": "Copa de ocho", "participants": ["Ana", "Bruno", "Carla", "Diego", "Elena", "Fabio", "Gina", "Hugo"]},
    ]})

    name: Name
    participants: list[Name] = Field(min_length=3)


class MatchNode(BaseModel):
    id: str
    round: int
    position: int
    sources: tuple[str, str] | None = None
    players: tuple[str | None, str | None]
    status: Literal["bye", "ready", "pending", "completed"]
    winner: str | None = None
    jira_state: Literal["new", "sending", "created", "stale", "review"] = "new"
    jira_key: str | None = None
    jira_error: str | None = None


class BracketResponse(BaseModel):
    id: UUID
    name: str
    participants: list[str]
    size: int
    byes: int
    matches: list[MatchNode]
    status: Literal["open", "started"] = "started"
    capacity: int | None = None
    can_manage: bool = False
    jira_auto_sync: bool = False
    registered_name: str | None = None
    avatars: dict[str, str] = Field(default_factory=dict)


class StoredBracket(BracketResponse):
    owner_id: UUID | None = None
    registrations: dict[UUID, str] = Field(default_factory=dict)


class TournamentPublish(BaseModel):
    name: Name
    capacity: int = Field(ge=3, le=9_223_372_036_854_775_807)


class Account(BaseModel):
    id: UUID
    username: str
    avatar_url: str | None = None


class ProfileUpdate(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=24,
                                               pattern=r"^[A-Za-z0-9_]+$")]


class Credentials(ProfileUpdate):
    password: SecretStr


class WinnerRequest(BaseModel):
    winner: Name


class AgentRequest(BaseModel):
    tournament_id: UUID
    action: Literal["inspect", "preview", "sync"] = Field(
        default="preview", description="Auditar, preparar propuestas o escribir en Jira con autorización.",
    )


class IssueResult(BaseModel):
    match_id: str
    summary: str
    labels: list[str]
    priority: str
    state: str = "preview"
    jira_key: str | None = None
    message: str | None = None


class SkillTrace(BaseModel):
    skill: str
    rules: dict
    outcome: dict


class AgentResponse(BaseModel):
    tournament_id: UUID
    applied_skills: list[str]
    agent_trace: list[SkillTrace]
    issues: list[IssueResult]
