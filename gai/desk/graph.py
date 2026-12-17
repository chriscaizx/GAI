STAGES = 'plan lookup macro assets committee strategist portfolio risk report'.split()
REVIEW = ('committee', 'risk')


def graph(ctx):
    i = 0
    repairs = ctx.r.setdefault('repairs', [])
    while i < len(STAGES):
        stage = STAGES[i]
        v = ctx.call(stage)
        if stage in REVIEW and v.get('status') in ('PASS', 'PASS_WITH_LIMITATIONS', 'REVISE', 'BLOCKED'):
            st = v['status']
            if st == 'BLOCKED':
                raise ValueError(f'BLOCKED at {stage}: {v.get("reason")}')
            if st == 'REVISE':
                count = sum(1 for r in repairs if r.get('reviewStage') == stage)
                if count >= getattr(ctx, 'repair_limits', {}).get(stage, 3):
                    raise ValueError(f'Repair cap exceeded at {stage}')
                owner = 'assets' if stage=='committee' and v['owner']=='strategist' else v['owner']
                start = STAGES.index(owner) if owner in STAGES else 0
                ctx.repair(stage, dict(v,owner=owner), STAGES[start:])
                i = start
                continue
        i += 1

def packet(run, stage, v):
    repairs = run.get('repairs', [])
    return dict(
        requestId=run['id'],
        findingId=f'f-{len(repairs)}',
        round=sum(1 for r in repairs if r.get('reviewStage') == stage) + 1,
        owner=v.get('owner'),
        artifactId=v.get('owner'),
        problem=v.get('reason'),
        evidence=v.get('evidence'),
        requiredRepair=v.get('repair'),
        acceptance='Cited update and fresh reviewer pass',
        reviewStage=stage,
    )
