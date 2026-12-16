from gai.registry import IDS, CLASS

def review_scope(classes, exclude):
    universe = dict(zip(IDS, CLASS))
    excl = set(exclude or [])
    eligible = [i for i, c in zip(IDS, CLASS) if c in set(classes or []) and i not in excl]
    instr = (
        "Mandatory 7-class committee research coverage is not holdings; "
        "auditor must check available simulation.weights by id for any nonzero excluded or ineligible positions. "
        "Route research/scoring issues to assets, sizing to strategist. "
        "In private mode simulation is withheld, local deterministic gates handle numerical checks. "
        "Do not bias PASS. Do not expose user capital."
    )
    return {"universe": universe, "eligibleIds": eligible, "reviewInstructions": instr}

def simulated_limits(profile, portfolio):
    from gai.registry import NAMES
    from gai.optimizer import _bounds_zero_non_classes, _class_sleeves
    return dict(
        instruments=dict(zip(IDS, NAMES)),
        maximumWeights=dict(zip(IDS, [upper for _, upper in _bounds_zero_non_classes(profile)])),
        equityPlusReitLimit=_class_sleeves(profile)['eq_reit_cap'],
        strategic={row['id']:row['strategic'] for row in portfolio['rows']},
        target={row['id']:row['weight'] for row in portfolio['rows']},
        classActiveLimit=0.04, instrumentActiveLimit=0.03, oneWayActiveLimit=0.06,
        interpretation='Limits on active changes compare target minus strategic, never total holdings. Simulation weights are implemented fractions rounded to six decimals. Government has two distinct regional proxies with no additional combined cap. Review combined concentration and duration risk independently. Cite the actual rule when alleging a breach.')
