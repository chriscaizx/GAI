import math
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import Mapping

from .feeds import CAT
from .official_evidence import REGISTRY, allowed_for_model
from .reviewed_evidence import SERIES
from gai.registry import EQUITIES
from .sleeve22 import scoped_evidence

SUPPORTED_CLASSES = frozenset({
    "Equity", "Government", "Credit", "Gold", "Commodities", "REITs", "Cash",
})


@dataclass(frozen=True)
class EvidenceSpec:
    source: str
    id: str
    unit: str
    max_age_days: int
    asset_classes: frozenset
    kind: str
    geographic_scope: str
    macro_targets: frozenset = field(default_factory=frozenset)
    global_transmission: bool = False


# Catalog scope is set by the server. Oil is an input for commodities research.
# It is not direct evidence of returns for a diversified commodity basket.
_CONTEXT = {
    "UNRATE": {"Equity", "Credit", "REITs"},
    "CPIAUCSL": {"Government", "Gold", "Commodities"},
    "PCEPI": {"Government", "Gold", "Commodities"},
    "FEDFUNDS": {"Cash", "Government", "Credit", "REITs"},
    "DGS3MO": {"Cash", "Government"},
    "DGS2": {"Government", "Equity", "Credit", "REITs"},
    "DGS10": {"Government", "Equity", "Credit", "REITs"},
    "DFII10": {"Government", "Gold", "REITs"},
    "DCOILWTICO": {"Commodities"},
    "DEXCHUS": {"Equity", "Gold", "Commodities"},
    "DEXUSUK": {"Equity", "Gold", "Commodities"},
    "DTWEXBGS": {"Equity", "Gold", "Commodities"},
    "M2SL": {"Equity", "Credit", "Cash"},
}
_DIRECT = {"DGS2": {"Government"}, "DGS10": {"Government"}, "DGS3MO": {"Cash"}}
DEFAULT_REGISTRY = {
    ("FRED", code): EvidenceSpec(
        "FRED", code, CAT[code][1], 7 if CAT[code][2] == "daily" else 45,
        frozenset(_DIRECT.get(code, ())), "direct" if code in _DIRECT else "macro",
        {"DEXCHUS":"CN", "DEXUSUK":"GB"}.get(code, "US"),
        macro_targets=frozenset(targets),
        global_transmission=code not in {"DEXCHUS", "DEXUSUK"},
    )
    for code, targets in _CONTEXT.items()
}


for code, official in REGISTRY.items():
    prior = DEFAULT_REGISTRY.get(('FRED',code))
    macro = prior.macro_targets if prior else frozenset({'Government','Equity','Gold'})
    direct = frozenset({'Government'}) if code in {'DGS2','DGS5','DGS10'} else frozenset()
    DEFAULT_REGISTRY[(official.provider,code)] = EvidenceSpec(
        official.provider, code, official.unit, 7 if official.frequency=='daily' else 45,
        direct, 'direct' if direct else 'macro', 'US', macro_targets=macro,
        global_transmission=True,
    )


def _iso_date(value):
    if not isinstance(value, str) or len(value) != 10:
        return None
    if value[4] != "-" or value[7] != "-":
        return None
    digits = value[:4] + value[5:7] + value[8:]
    if not digits.isascii() or not digits.isdigit():
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def classify(asset_class, scope, rows, asof, registry):
    """Classify eligible evidence; direct eligibility is not a quality rating."""
    result = {"state": "insufficient", "direct": [], "macro": [], "rejected": {}}
    asof_date = _iso_date(asof)
    if asof_date is None or asset_class not in SUPPORTED_CLASSES:
        return result
    rows = list(rows)
    counts = Counter(row.get("id") for row in rows
                     if isinstance(row, Mapping) and isinstance(row.get("id"), str))
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        source, evidence_id = row.get("source"), row.get("id")
        if not isinstance(source, str) or not isinstance(evidence_id, str):
            continue
        key = (source, evidence_id)
        label = f"{source}:{evidence_id}"
        if counts[evidence_id] > 1:
            result["rejected"][label] = "duplicate id"
            continue
        spec = registry.get(key)
        if spec is None:
            result["rejected"][label] = "unknown evidence"
            continue
        reason = None
        value = row.get("value")
        observed = _iso_date(row.get("date"))
        if row.get("permission") != "public research":
            reason = "permission"
        elif row.get("status") != "observed":
            reason = "status"
        elif row.get("unit") != spec.unit:
            reason = "unit"
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            reason = "value"
        elif observed is None:
            reason = "observed date"
        else:
            age = (asof_date - observed).days
            if age < 0 or age > spec.max_age_days:
                reason = "age"
        if reason:
            result["rejected"][label] = reason
            continue
        direct = (spec.kind == "direct" and asset_class in spec.asset_classes
                  and spec.geographic_scope == scope)
        macro = (asset_class in spec.macro_targets
                 and (scope == "GLOBAL" or spec.geographic_scope == scope
                      or spec.global_transmission))
        if direct:
            result["direct"].append(label)
        if macro:
            result["macro"].append(label)
        if not direct and not macro:
            result["rejected"][label] = "not applicable"
    result["direct"].sort()
    result["macro"].sort()
    if result["direct"]:
        result["state"] = "direct"
    elif result["macro"]:
        result["state"] = "macro"
    return result


def summarize_scope(asset, rows, asof, country, *, scoped=False, supports=None):
    narrow = scoped_evidence(asset, rows, asof, country, supports=supports) if scoped else None
    if narrow is not None:
        return narrow
    asset_class = "Equity" if asset in EQUITIES else asset
    scope = country if asset == "Cash" else asset if asset in EQUITIES else "GLOBAL"
    result = classify(asset_class, scope, rows, asof, DEFAULT_REGISTRY)
    if scoped:
        direct = {}
        for row in rows:
            spec = SERIES.get(row.get("id"))
            if (spec and spec[:2] == (asset_class, scope) and allowed_for_model(row)
                    and row.get("status") == "observed" and row["date"] <= asof):
                direct[row["id"]] = spec[2]
                result["rejected"].pop(f"{row['source']}:{row['id']}", None)
        cited = direct.keys() if supports is None else supports
        has_support = bool(direct.keys() & cited)
        families = set(direct.values())
        corroborated = bool(result["macro"])
        if asset == "Commodities":
            has_support = "COMMODITY_BROAD" in direct and "COMMODITY_BROAD" in cited
        if asset == "Cash":
            has_support = (has_support and "CGB_3M" in cited
                           and {"short-rate", "inflation"} <= families)
            corroborated = True
        candidates = sorted(code for code, spec in SERIES.items() if spec[:2] == (asset_class, scope))
        result.update(
            direct=sorted(direct),
            missing=[code for code in candidates if code not in direct],
            state="direct" if has_support and corroborated else "macro" if result["macro"] else "insufficient",
            strongAllowed=asset_class == "Equity" and has_support and {"valuation", "earnings"} <= families,
        )
    return dict(result, scope=scope)


def check_supported_rating(view, rows, asof, country):
    ids = set(view["evidence"])
    selected = [row for row in rows if row["id"] in ids]
    result = summarize_scope(view["asset"], selected, asof, country)
    if view["score"] is not None and result["state"] != "direct":
        raise ValueError("Use null when cited evidence contains no eligible direct observation")
    return result


def review_proposed_rating(view, rows, asof, country, *, scoped=False):
    """Record an unsupported proposal as an abstention before committee review."""
    cited = set(view["evidence"])
    selected = [row for row in rows if row.get("id") in cited | set(view.get("contrary", []))]
    if scoped:
        coverage = summarize_scope(view["asset"], selected, asof, country, scoped=True, supports=cited)
        quality = view["quality"]
        quality["evidenceCoverage"] = coverage
        score = view["score"]
        requested = view.get("ratingBasis")
        basis = requested or ("TACTICAL" if score is not None else "NOT_RATED")
        reason = None
        if score is not None:
            if coverage["state"] != "direct":
                reason = "Missing scope-matched direct evidence and corroboration."
            elif basis == "FUNDAMENTAL" and not coverage.get("strongAllowed"):
                reason = "Fundamental rating requires both valuation and earnings."
            elif basis == "TACTICAL" and abs(score) > 1:
                reason = "Tactical rating supports only scores from -1 to 1."
            elif basis not in ("TACTICAL", "FUNDAMENTAL"):
                reason = "The proposed basis does not support a numeric score."
        if reason:
            quality["ratingWithheld"] = {"proposedScore": score, "reason": reason}
            view["score"] = None
        if view["score"] is None:
            basis = "MACRO_ONLY" if coverage["state"] == "macro" else "NOT_RATED"
        else:
            quality["confidence"] = "Medium" if basis == "FUNDAMENTAL" or score == 0 else "Low"
        view["ratingBasis"] = basis
        if score is None:
            reason = view.get("limits", "Analyst abstained.") if coverage["state"] == "direct" else (
                "Missing scope-matched direct evidence and corroboration."
            )
        view["ratingAudit"] = dict(proposedScore=score, proposedBasis=requested,
                                   validatedScore=view["score"], reason=reason,
                                   missing=coverage.get("missing", []),
                                   support=sorted(cited), contrary=sorted(view.get("contrary", [])))
        return
    coverage = scoped_evidence(view["asset"], selected, asof, country, supports=cited) if scoped else None
    if coverage is None:
        coverage = summarize_scope(view["asset"], selected, asof, country)
    elif coverage["state"] == "direct":
        quality_confidence = view["quality"]
        quality_confidence.update(confidence="Medium", reasons=["Scope-matched current first-party support and corroboration."])
    quality = view["quality"]
    quality["evidenceCoverage"] = coverage
    score = view["score"]
    if score is None:
        return
    reason = None
    if coverage["state"] != "direct":
        reason = "Cited observations do not directly cover this asset and scope."
    elif abs(score) == 2 and coverage.get("strongAllowed") is False:
        reason = "Strong scores require verified product and valuation evidence."
    elif score == 0 and quality.get("confidence") != "Medium":
        reason = "A neutral rating requires stronger corroboration."
    if reason:
        quality["ratingWithheld"] = {"proposedScore": score, "reason": reason}
        view["score"] = None


def v1_asset_status(view, coverage):
    """Classify rating use without mutating inputs or changing portfolio weights."""
    score = view.get("score")
    state = coverage.get("state")
    if state == "direct" and type(score) is int and -2 <= score <= 2:
        return {
            "status": "APPROVED_RATING",
            "reason": "Scope-matched evidence and approved review.",
        }
    if state == "macro":
        return {
            "status": "MACRO_ONLY",
            "reason": "Macro context only. No active adjustment.",
        }
    return {
        "status": "NOT_RATED",
        "reason": "No approved rating. The strategic allocation still applies.",
    }
