"""Coverage gates for the research desk.

Regional equity rows without direct fundamentals are withheld from scoring rather than
forced to a fabricated Neutral. Approved FX context (DEXCHUS, DEXUSUK, DTWEXBGS) may be
attached as context only. The shared review policy separates a numeric rating (including
evidenced Neutral 0) from an explicit not-rated null (insufficient evidence), accepts a
disclosed null instead of demanding unavailable data, and leaves PASS/REVISE/BLOCKED to
the reviewer.
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Tuple

from gai.registry import EQUITIES

def split_coverage(keys: Iterable[str]) -> Tuple[List[str], List[Dict[str, str]]]:
    """Split keys into (class keys evaluable now, withheld list).

    ALL regional IDs are withheld from gai.registry.EQUITIES until direct evidence
    exists. We do not fabricate neutral ratings.
    """
    class_keys: List[str] = []
    withheld: List[Dict[str, str]] = []

    equities = set(EQUITIES) if EQUITIES is not None else set()

    for raw in keys:
        key = str(raw)
        if key in equities:
            # Regional equity: no direct fundamentals in current catalog -> withhold.
            withheld.append(
                {
                    "asset": key,
                    "reason": "No direct regional equity fundamentals in the current catalog.",
                }
            )
        else:
            class_keys.append(key)

    return class_keys, withheld


def supplement(country, keys, allowed, requested):
    regions = set(keys).intersection(EQUITIES)
    result = list(dict.fromkeys(requested))
    if not set(result).issubset(allowed):
        raise ValueError("Unapproved request")
    for code, needed in [('DEXCHUS', country == 'CN' or 'CN' in regions),
                         ('DEXUSUK', country == 'GB' or 'GB' in regions),
                         ('DTWEXBGS', bool(regions - {country}))]:
        if needed and code in allowed and code not in result:
            result.append(code)
    return result


def review_policy(withheld: Iterable[Dict[str, str]]) -> str:
    """Short review prompt for all roles. Does not decide reviewer status."""
    withheld_ids = [str(w.get("asset", "")) for w in withheld if isinstance(w, dict)]
    withheld_list = ", ".join(withheld_ids) if withheld_ids else "(none)"

    return (
        "Review policy (all roles): Require class-level evidence for every numeric "
        "score, including Neutral 0; a null score marks a class as not rated "
        "(insufficient evidence) and must state the gap in limits. Never fabricate "
        "Neutral for missing data. Accept a disclosed null instead of demanding data "
        "the catalog does not provide; do not auto-PASS because data are limited. "
        "Not-rated classes carry no active view. Scope any US proxy claims to US "
        "macro or documented transmission channels; do not generalize them to "
        "regional equity returns. FX codes are context only; do not infer local "
        "equity returns from FX moves. Preserve REVISE for unsupported numeric "
        "ratings, contradictions or undisclosed gaps. Do not leak profile or "
        "role-specific guidance into the review output. Withheld IDs are outside "
        f"scoring and must not be rated, inferred or defaulted: {withheld_list}. "
        "Final reviewer status remains the reviewer's decision."
    )
