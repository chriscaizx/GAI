"""GAI local desktop service. Vendor credential scoped to private refresh only."""
import os, sys, threading

def prepare():
    from gai.daily import daily
    secret=os.environ.pop('IFIND_REFRESH_TOKEN',None)
    # Homepage prices are separate from the portfolio engine and its snapshots.
    if os.getenv('GAI_PUBLIC_FEED') != '1':
        from gai.home_market import home_market
        home_market.enable(secret)
    if '--market' in sys.argv:
        daily.enable(secret,os.getenv('GAI_LICENSED_CACHE')=='1')
        try:daily.refresh()
        except ValueError:print('Market refresh unavailable, check local data permissions.',flush=True)
        print('Coverage', {k:(v[0]['observation'],len(v[0]['dates']),sum(x is not None for x in v[0]['domestic']),sum(x is not None for x in v[0]['rf'])) for k,v in daily.cases.items()}, 'missing',daily.failed,flush=True)
        threading.Thread(target=daily.loop,daemon=True).start()

def serve():
    import uvicorn
    uvicorn.run('gai.api:app',host='127.0.0.1',port=int(os.environ.get('GAI_PORT','8765')),access_log=False)

if __name__=='__main__':
    prepare()
    serve()
