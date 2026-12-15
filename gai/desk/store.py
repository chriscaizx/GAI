import json, os, uuid, threading, copy, hashlib
from pathlib import Path

class Store:
    def __init__(self, root='runtime/desk'):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._lock = threading.RLock()
        self._private = {}

    def _digest(self, rec):
        body = {k: v for k, v in rec.items() if k != 'digest'}
        return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

    def save(self, r):
        if not isinstance(r, dict) or 'id' not in r:
            raise ValueError('bad record')
        rid = r['id']
        if not isinstance(rid, str) or not rid or '/' in rid or '\\' in rid or rid in ('.', '..'):
            raise ValueError('bad id')
        with self._lock:
            if r.get('private', False):
                rec = copy.deepcopy(r)
                self._private[rid] = rec
                return rid
            rec = copy.deepcopy(r)
            rec.pop('digest', None)
            rec['digest'] = self._digest(rec)
            path = self.root / (rid + '.json')
            tmp = self.root / (rid + '.tmp')
            data = json.dumps(rec, sort_keys=False,allow_nan=False)
            tmp.write_text(data)
            os.replace(tmp, path)
            return rid

    def get(self, id):
        if not isinstance(id, str) or not id or '/' in id or '\\' in id or id in ('.', '..'):
            raise KeyError(id)
        with self._lock:
            if id in self._private:
                return copy.deepcopy(self._private[id])
            path = self.root / (id + '.json')
            if not path.is_file():
                raise KeyError(id)
            rec = json.loads(path.read_text())
            if rec.get('digest') != self._digest(rec):
                raise KeyError(id)
            return copy.deepcopy(rec)

    def all(self):
        with self._lock:
            out = [copy.deepcopy(v) for v in self._private.values()]
            for path in sorted(self.root.glob('*.json')):
                try:
                    rec = json.loads(path.read_text())
                    if rec.get('digest') == self._digest(rec):
                        out.append(copy.deepcopy(rec))
                except Exception:
                    continue
            return out
