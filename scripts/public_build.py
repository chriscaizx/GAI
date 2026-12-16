"""Build only the web client, synthetic snapshot and restricted relay."""
import os, secrets, hashlib, json, subprocess, shutil
from pathlib import Path
base=Path(__file__).resolve().parents[1]
os.chdir(base)
os.environ.pop('IFIND_REFRESH_TOKEN',None)
d=base/'runtime/public-gai'
key=base/'runtime/gateway/key'
if not key.exists():
    with key.open('x') as f:
        key.chmod(0o600)
        f.write(secrets.token_hex(32))
manifest=d/'.openai/hosting.json'
manifest.write_text(json.dumps(dict(json.loads(manifest.read_text()),d1="DB",r2=None)))
client=d/'dist/client'
subprocess.run(['web/node_modules/.bin/vite','build','web','--outDir',str(client),'--emptyOutDir'],check=True,env=dict(os.environ,VITE_PUBLIC_GAI='1'))
os.chdir(key.parent)
from gai.api import config,api_market
for c in ['US','CN','GB']:
    (client/(c+'.json')).write_text(json.dumps(api_market(c,'demo'),allow_nan=False))
source=(base/'scripts/public_worker.mjs').read_text()
(d/'dist/server/index.js').write_text(source.replace('KEY_HASH',hashlib.sha256(key.read_bytes()).hexdigest()).replace('PUBLIC_CONFIG',json.dumps(dict(config(),research=True,mode='demo',savePrivate=False,versions={}))))
