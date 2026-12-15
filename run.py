"""Single-user entry point. Run from the repository root."""
import sys,os
if __name__=='__main__':
    import uvicorn
    if '--market' in sys.argv:
        from scripts.check_market import verify
        try:
            print(verify(),flush=True)
        except Exception as e:
            print('Market refresh failed:',type(e).__name__,str(e)[:90] if type(e) in (ValueError,RuntimeError) else 'check connection',flush=True)
    os.environ.pop('IFIND_REFRESH_TOKEN',None)
    uvicorn.run("gai.api:app",host="127.0.0.1",port=8765,access_log=False)
