from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=600)]


class Base(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Plan(Base):
    focus: Text
    macro: Text
    assets: Text


class Macro(Base):
    summary: Text
    regime: Text
    countries: Text
    drivers: Text
    policy: Text
    implications: Text
    base: Text
    bull: Text
    bear: Text
    risks: Text
    limits: Text
    evidence: list[Text] = Field(min_length=1)
    cycle: Literal["growth", "slowdown", "balanced"]


class View(Base):
    asset: str
    contrary: list[Text] = Field(default_factory=list)
    thesis: Text
    valuation: Text
    catalyst: Text
    risk: Text
    invalidate: Text
    limits: Text
    macro: Text
    score: int = Field(ge=-2, le=2)
    evidence: list[Text] = Field(min_length=1)


class Book(Base):
    views: list[View]
    scenarios: Text


class Verdict(Base):
    status: Literal["PASS", "REVISE", "BLOCKED"]
    reason: Text
    owner: Literal["macro", "assets", "strategist"]
    repair: Text
    evidence: list[Text] = Field(min_length=1)


class Committee(Verdict):
    scores: dict[str, Annotated[int, Field(ge=-2,le=2)]]
    cycle: Literal["growth", "slowdown", "balanced"]


class Strategy(Base):
    rationale: Text
    intensity: Literal["full", "half", "neutral"]
    tool: Literal["optimize"]


class Report(Base):
    summary: Text
    risks: Text
    monitor: Text
    evidence: list[Text] = Field(min_length=1)
