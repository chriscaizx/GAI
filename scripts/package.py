"""Package the existing working tree and complete Git database. No remote operations."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED


def git(*args, cwd='.'):
    return subprocess.check_output(['git', *args], cwd=cwd)


def check(ok, note):
    if not ok:
        raise SystemExit(note)


def package(student):
    check(re.fullmatch(r'[A-Za-z0-9_-]+',student), 'Invalid identifier')
    check(not git('status','--porcelain'), 'Commit changes first')
    check(git('rev-parse','--is-shallow-repository').strip()==b'false','Shallow history')
    check(not Path('.git/objects/info/alternates').exists(), 'External objects')
    git('fsck','--full')
    files=[Path(os.fsdecode(x)) for x in git('ls-files','-z').split(b'\0') if x]
    for root in (Path('.git'), Path('web/dist')):
        files.extend(p for p in root.rglob('*') if p.is_file())
    check(Path('web/dist/index.html') in files, 'Build web first')
    secrets=[os.environ[k].encode() for k in ('IFIND_REFRESH_TOKEN','ARK_API_KEY','VOLCENGINE_SECRET_ACCESS_KEY') if os.environ.get(k)]
    pattern=rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|sk-[a-zA-Z0-9]{24,}|ep-\d{12,}-[a-z0-9]+|https?://[^/\s]+:[^/\s]+@'
    def scan(data):
        check(not any(k in data for k in secrets) and not re.search(pattern,data),'Sensitive material detected')
    for oid in git('rev-list','--objects','--all').splitlines():
        scan(git('cat-file','-p',oid.split()[0]))
    for f in files:
        check(not f.is_symlink() and not set(f.parts).intersection({'runtime','.venv','node_modules','__pycache__','.pytest_cache'}) and not f.name.startswith('.env') and not f.name.endswith(('.sqlite','.db','.pem','.key','.log','.zip')), 'Unexpected file')
        scan(f.read_bytes())
    dst=Path(student+'-aic.zip')
    check(not dst.exists(),'Archive already exists. Preserve the previous copy before repackaging.')
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)/'package.zip'
        with ZipFile(tmp,'w',ZIP_DEFLATED) as z:
            for f in sorted(files):
                z.write(f,Path('ACF')/f)
        with ZipFile(tmp) as z:
            check(z.testzip() is None,'CRC')
            z.extractall(td)
        out=Path(td)/'ACF'
        git('fsck','--full',cwd=out)
        for args in [('rev-list','--all'),('rev-parse','HEAD'),('status','--porcelain')]:
            check(git(*args,cwd=out)==git(*args),'Extracted repository mismatch')
        for f in files:
            if '.git' not in f.parts:
                check((out/f).read_bytes()==f.read_bytes(),'File mismatch')
        with dst.open('xb') as handle:
            handle.write(tmp.read_bytes())
    print(dst, len(files),'files',git('rev-list','--count','HEAD').decode().strip(),'commits',hashlib.sha256(dst.read_bytes()).hexdigest())


if __name__=='__main__':
    package(sys.argv[1] if len(sys.argv)>1 else 'studentID')
