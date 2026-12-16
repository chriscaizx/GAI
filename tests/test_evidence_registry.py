import pytest

from gai.desk.evidence_registry import (
    DEFAULT_REGISTRY, EvidenceSpec, check_supported_rating, classify,
)

ASOF = '2026-12-16'


def row(code='DGS10', **changes):
    return dict({'source': 'FRED', 'id': code, 'date': '2026-12-15',
                 'unit': '%', 'permission': 'public research',
                 'status': 'observed', 'value': 3.8}, **changes)


def test_us_yields_are_context_for_global_government():
    coverage = classify('Government', 'GLOBAL', [row()], ASOF, DEFAULT_REGISTRY)
    assert coverage['state'] == 'macro'
    assert coverage['direct'] == []
    draft = dict(asset='Government', evidence=['DGS10'], score=1)
    with pytest.raises(ValueError, match='null'):
        check_supported_rating(draft, [row()], ASOF, 'US')
    assert check_supported_rating(dict(draft, score=None), [row()], ASOF, 'US')['macro']


def test_cash_requires_matching_currency_scope_and_citation():
    bill = row('DGS3MO')
    draft = dict(asset='Cash', evidence=['DGS3MO'], score=1)
    assert check_supported_rating(draft, [bill], ASOF, 'US')['state'] == 'direct'
    for country in ('CN', 'GB'):
        with pytest.raises(ValueError):
            check_supported_rating(draft, [bill], ASOF, country)
    with pytest.raises(ValueError):
        check_supported_rating(dict(draft, evidence=['DGS10']), [bill], ASOF, 'US')


@pytest.mark.parametrize('changes', [
    {'permission': 'local'}, {'date': '2026-12-17'}, {'date': '2026-11-01'},
    {'value': True}, {'unit': 'index'}, {'value': float('inf')},
])
def test_invalid_rows_never_qualify(changes):
    assert classify('Government', 'US', [row(**changes)], ASOF, DEFAULT_REGISTRY)['state'] == 'insufficient'


def test_second_provider_requires_registry_and_duplicates_fail_closed():
    obs = row('TEST', source='Fixture', unit='index')
    spec = EvidenceSpec('Fixture', 'TEST', 'index', 7, frozenset({'Equity'}), 'direct', 'GLOBAL')
    registry = {**DEFAULT_REGISTRY, ('Fixture', 'TEST'): spec}
    assert classify('Equity', 'GLOBAL', [obs], ASOF, DEFAULT_REGISTRY)['state'] == 'insufficient'
    assert classify('Equity', 'GLOBAL', [obs], ASOF, registry)['state'] == 'direct'
    assert classify('Equity', 'GLOBAL', [obs, obs], ASOF, registry)['state'] == 'insufficient'
