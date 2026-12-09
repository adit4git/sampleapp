"""The typed skill spec (what the Studio generates and engineers review)."""
from typing import Literal, Optional
from pydantic import BaseModel, Field

EffectPosture = Literal["read_only", "draft_only", "proposes_effect", "effect"]
Autonomy = Literal["L1", "L2", "L3"]
Behavior = Literal["NEEDS_REVIEW", "CLARIFY", "STOP_AND_EXPLAIN", "HAND_OFF", "STATE_LIMITATION"]

POSTURE_ORDER = ["read_only", "draft_only", "proposes_effect", "effect"]
AUTONOMY_FOR_POSTURE = {"read_only": "L1", "draft_only": "L1", "proposes_effect": "L2", "effect": "L3"}


class Match(BaseModel):
    action: str
    domain: str
    objective: str


class CapabilityRef(BaseModel):
    id: str
    status: Literal["ACTIVE", "DRAFT", "GAP"]
    added_because: Optional[str] = None   # e.g. "conversion.assess depends on it"


class Step(BaseModel):
    id: str
    capability: str
    depends_on: list[str] = []
    tools: list[str] = []
    consumes: list[str] = []
    produces: list[str] = []


class Input(BaseModel):
    name: str
    type_ref: str
    required: bool = True
    on_missing: str = "clarify"


class SkillException(BaseModel):
    condition: str
    behavior: Behavior
    source_line: str


class Clarification(BaseModel):
    term: str
    question: str
    options: list[str]
    answer: Optional[str] = None


class Gap(BaseModel):
    request: str
    reason: str
    capability: Optional[str] = None


class SkillTest(BaseModel):
    query: str
    expect_capability: Optional[str] = None     # None: any capability of this skill
    expect_not_this_skill: bool = False          # routing exclusion test
    must_not: list[str] = []                     # tool or phrase that must not appear in the plan
    source: str = "author"


class SkillSpec(BaseModel):
    schema_version: str = "1.0"
    skill_id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=64)
    version: int
    name: str
    owner: str
    description: str = Field(max_length=1024)
    kind: Literal["single", "composite"]
    matches: list[Match]
    intents: list[str]
    capabilities: list[CapabilityRef]
    steps: list[Step]
    tools_allowed: list[str]
    inputs: list[Input]
    outputs: list[str]
    exceptions: list[SkillException]
    prohibitions: list[str]
    effect_posture: EffectPosture
    autonomy_ceiling: Autonomy
    policies: list[str]
    clarifications: list[Clarification]
    tests: list[SkillTest]
    gaps: list[Gap]
    registry_version: str
    source_hash: str


def json_schema() -> dict:
    return SkillSpec.model_json_schema()
