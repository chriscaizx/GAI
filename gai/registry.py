from gai.universe import CODES

IDS   = "US CN GB EU JP DM EM UST GOV IG GOLD CMD REIT CASH".split()
CLASS = ['Equity']*7 + ['Government']*2 + ['Credit','Gold','Commodities','REITs','Cash']
BASES = {'US':'USD','CN':'CNY','GB':'GBP'}
ACTIVE_METHODOLOGY = "1.0-five-asset"
ACTIVE_BASES = ('US', 'CN')
ACTIVE_CLASSES = ('Equity', 'Government', 'Gold', 'Commodities', 'Cash')
NAMES = 'US equity|China broad (MCHI)|UK equity|Euro area|Japan equity|Canada|EM ex China|US Treasury 7–10y|Ex-US sovereign|USD IG credit|Gold|Broad commodities|Global REITs|Local cash'.split('|')


def validate_active(country, classes):
    if country not in ACTIVE_BASES:
        raise ValueError('Active methodology supports only US and CN')
    if not classes or any(c not in ACTIVE_CLASSES for c in classes):
        raise ValueError('Active methodology supports only Equity, Government, Gold, Commodities and Cash')
    return True


def registry(country, mode, start=None, end=None):
    out = []
    for i, id_ in enumerate(IDS):
        is_cash = (id_ == 'CASH')
        listing_ccy = BASES.get(country, 'USD') if is_cash else 'USD'
        geo = 'Global' if id_ in ('GOLD', 'CMD', 'REIT') else 'US' if id_ in ('US','UST') else \
              'China' if id_ == 'CN' else 'UK' if id_ == 'GB' else 'Euro area' if id_ == 'EU' else \
              'Japan' if id_ == 'JP' else 'Canada' if id_ == 'DM' else 'EM ex China' if id_ == 'EM' else \
              'Ex-US' if id_ == 'GOV' else 'USD credit' if id_=='IG' else 'Local'
        out.append({
            'id': id_,
            'name': NAMES[i],
            'assetClass': CLASS[i],
            'geo': geo,
            'economicCurrency': listing_ccy if is_cash else 'USD proxy' if id_ in ('UST','IG') else 'Unknown',
            'listingCurrency': listing_ccy,
            'market': 'Local' if is_cash else 'US',
            'instrument': 'cash' if is_cash else 'ETF',
            'code': CODES[i] if mode == 'market' and not is_cash else None,
            'hedging': 'Unknown',
            'inception': '2017-07-18' if id_=='EM' and mode=='market' else None,
            'history': [start, end],
            'source': 'synthetic' if mode=='demo' else 'assumption' if is_cash else 'iFinD',
            'basis': 'synthetic' if mode=='demo' else 'unremunerated' if is_cash else 'CPS2 requested',
            'applicability': 'research only',
            'limitations': LIMITS.get(id_, 'Indirect overlap possible. Eligibility unverified.'),
        })
    return out

LIMITS = {'CN':'Broad China exposure, not a mainland A-share index.',
          'DM':'Canada only. Does not represent all developed markets.',
          'EU':'Euro area only, excludes non-euro Europe.',
          'IG':'USD investment grade, not global credit.',
          'GOV':'No dedicated CNY or GBP duration hedge.',
          'REIT':'May overlap broad equities.', 'CMD':'Gold overlap and futures roll risk.',
          'CASH':'Local balance, separate from the rate proxy.'}
BENCH = {'US':('S&P 500','SPTR500N.GI','net total return'),
         'GB':('FTSE 100','UKX.FS','price index'),
         'CN':('CSI 300','H00300.CSI','total return')}
EQUITIES=[k for k,c in zip(IDS,CLASS) if c=='Equity']
