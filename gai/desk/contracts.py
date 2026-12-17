from typing import Annotated, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=600)]
# Numeric rating relative to strategic allocation. None means "not rated":
# evidence is insufficient for the class. It is distinct from 0 (evidenced Neutral).
Rating = Optional[Annotated[int, Field(ge=-2, le=2)]]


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
    score: Rating
    ratingBasis: Optional[Literal["FUNDAMENTAL", "TACTICAL", "MACRO_ONLY", "NOT_RATED"]] = None
    evidence: list[Text]

    @model_validator(mode="after")
    def _support_for_numeric_rating(self):
        if self.score is not None and not self.evidence:
            raise ValueError("A numeric rating requires supporting citations")
        return self


class Book(Base):
    views: list[View]
    scenarios: Text


class Verdict(Base):
    status: Literal["PASS", "REVISE", "BLOCKED"]
    reason: Text
    owner: Literal["macro", "assets", "strategist"]
    repair: Text
    evidence: list[Text] = Field(min_length=1)


REVIEWED = ("PASS", "PASS_WITH_LIMITATIONS")


class Committee(Verdict):
    status: Literal["PASS", "PASS_WITH_LIMITATIONS", "REVISE", "BLOCKED"]
    scores: dict[str, Rating]
    supplementalCodes: list[str] = Field(default_factory=list, max_length=4)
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
