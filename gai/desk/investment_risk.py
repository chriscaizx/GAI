"""Validated portfolio facts and basic disclosures for autonomous research."""
from collections import defaultdict
import math

from pydantic import Field
from gai.registry import CLASS, IDS
from .contracts import Base, Text

CLASSES = dict(zip(IDS, CLASS))
FINANCIAL_CHECKS = {"budget", "volatility", "weights", "active", "stress"}


class RiskFactor(Base):
    title: Text
    description: Text
    impact: Text
    monitor: Text


class RiskAnalysis(Base):
    factors: list[RiskFactor] = Field(min_length=3, max_length=6)
    downside: Text
    limitations: Text


def require_portfolio(data, profile):
    checks = data.get("checks", {})
    if not all(checks.get(k) is True for k in FINANCIAL_CHECKS):
        raise ValueError("Portfolio did not pass the local financial constraints.")
    rows = data["rows"]
    if {r["id"] for r in rows} != set(IDS) or len(rows) != len(IDS):
        raise ValueError("Portfolio holdings are incomplete.")
    for field in ("weight", "implemented"):
        weights = [r[field] for r in rows]
        if (any(not math.isfinite(w) or not 0 <= w <= 1 + 1e-8 for w in weights)
                or not math.isclose(sum(weights), 1, abs_tol=1e-6)):
            raise ValueError("Portfolio weights are invalid.")
        if any(r[field] > 1e-8 and (CLASSES[r["id"]] not in profile["classes"]
                                  or r["id"] in profile["exclude"]) for r in rows):
            raise ValueError("Portfolio contains an excluded holding.")
        cash = next(r[field] for r in rows if r["id"] == "CASH")
        if cash + 1e-8 < max(profile["reserve"], profile["liquidity"]):
            raise ValueError("Portfolio is below the cash floor.")
    for field in ("amount", "implementationAmount"):
        if any(not math.isfinite(r[field]) or r[field] < 0 for r in rows):
            raise ValueError("Portfolio amounts are invalid.")
        if sum(round(r[field] * 100) for r in rows) != round(profile["capital"] * 100):
            raise ValueError("Portfolio amounts do not match the principal.")


def portfolio_facts(data):
    classes = defaultdict(float)
    holdings = {}
    for row in data["rows"]:
        weight = row["implemented"]
        if weight > 1e-8:
            classes[CLASSES[row["id"]]] += weight
            holdings[row["id"]] = {"label": row["name"], "weight": round(weight, 8)}
    return {
        "currency": data["currency"],
        "classWeights": {k: round(v, 8) for k, v in classes.items()},
        "holdings": holdings,
    }


def basic_risk(data, macro, views):
    facts = portfolio_facts(data)
    dominant, weight = max(facts["classWeights"].items(), key=lambda item: item[1])
    factors = [
        dict(title="Largest asset class", description=f"{dominant} is {weight:.1%} of the implemented portfolio.",
             impact="A shock to this class can have a disproportionate effect on the portfolio.",
             monitor="Asset-class weights and correlations."),
        dict(title="Macroeconomic downside", description=macro["risks"][:600],
             impact="Growth, inflation or rate surprises may cause losses across holdings.",
             monitor="Inflation releases, central-bank decisions and growth indicators."),
        dict(title="Return target uncertainty",
             description="The modeled range reaches the target." if data["audit"]["goalFeasible"]
             else "The modeled feasible return is below the target.",
             impact="Realized returns may fall short of the investment objective.",
             monitor="Return assumptions, realized drawdown and progress toward the target."),
    ]
    if any(v["score"] is None or v["confidence"] == "Low" for v in views):
        factors.append(dict(title="Research coverage", description="Some asset views are low confidence or unrated.",
                            impact="Material repricing may be missed by the available public evidence.",
                            monitor="Fresh data for the affected assets and updated source coverage."))
    worst_name, worst = min(data["audit"]["stresses"].items(), key=lambda item: item[1])
    return dict(mode="rules", factors=factors,
                downside=f"{worst_name} has the lowest modeled return ({worst:.1%}) among the local illustrative scenarios.",
                limitations="Rule-generated basic risk factors. Independent AI risk analysis was unavailable. Scenarios are illustrative.")
