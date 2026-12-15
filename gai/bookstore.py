import os, sqlite3, json, hashlib
import pandas as pd
import numpy as np

class BookStore:
    def __init__(self, path):
        self.path = path
        self.db = os.path.join(path, "books.db")
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db) as con:
            con.execute(
                "CREATE TABLE IF NOT EXISTS books ("
                "version TEXT PRIMARY KEY, "
                "digest TEXT NOT NULL, "
                "payload TEXT NOT NULL, "
                "seq INTEGER NOT NULL)"
            )
            con.commit()

    def _serialize(self, book):
        out = {}
        for name, df in book.items():
            if not isinstance(df, pd.DataFrame):
                raise TypeError("book values must be DataFrames")
            if not isinstance(df.index, pd.DatetimeIndex):
                raise TypeError("index must be DatetimeIndex")
            if df.index.tz is not None:
                raise TypeError("index must be timezone-naive")
            cols = {}
            for col in df.columns:
                s = df[col]
                if not pd.api.types.is_numeric_dtype(s):
                    raise TypeError("columns must be numeric")
                vals = []
                for v in s.tolist():
                    if v is None or (isinstance(v, float) and np.isnan(v)):
                        vals.append(None)
                    elif isinstance(v, (np.integer,)):
                        vals.append(int(v))
                    elif isinstance(v, (np.floating, float)):
                        vals.append(float(v).hex())
                    else:
                        vals.append(int(v))
                cols[str(col)] = vals
            out[name] = {
                "index": [int(t.value) for t in df.index],
                "columns": cols,
            }
        return json.dumps(out, separators=(",", ":"), sort_keys=False)

    def _deserialize(self, payload):
        raw = json.loads(payload)
        book = {}
        for name, data in raw.items():
            idx = pd.DatetimeIndex([pd.Timestamp(int(v)) for v in data["index"]], name=None)
            cols = {}
            for cname, vals in data["columns"].items():
                converted = []
                for v in vals:
                    if v is None:
                        converted.append(np.nan)
                    elif isinstance(v, str):
                        converted.append(float.fromhex(v))
                    else:
                        converted.append(v)
                cols[cname] = converted
            df = pd.DataFrame(cols, index=idx)
            book[name] = df
        return book

    def save(self, version, book):
        payload = self._serialize(book)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        with sqlite3.connect(self.db) as con:
            try:
                con.execute("BEGIN IMMEDIATE")
                cur = con.execute(
                    "SELECT digest, payload FROM books WHERE version=?", (version,)
                )
                row = cur.fetchone()
                if row is not None:
                    if row[0] == digest and row[1] == payload:
                        con.commit()
                        return
                    con.rollback()
                    raise ValueError("version already exists with different content")
                cur = con.execute("SELECT COALESCE(MAX(seq), -1) + 1 FROM books")
                seq = cur.fetchone()[0]
                con.execute(
                    "INSERT INTO books (version, digest, payload, seq) VALUES (?,?,?,?)",
                    (version, digest, payload, seq),
                )
                con.commit()
            except Exception:
                con.rollback()
                raise

    def load(self, version=None):
        with sqlite3.connect(self.db) as con:
            if version is None:
                row = con.execute(
                    "SELECT payload, digest FROM books ORDER BY seq DESC LIMIT 1"
                ).fetchone()
            else:
                row = con.execute(
                    "SELECT payload, digest FROM books WHERE version=?", (version,)
                ).fetchone()
        if row is None:
            return {}
        payload, digest = row
        if hashlib.sha256(payload.encode("utf-8")).hexdigest() != digest:
            raise IOError("digest mismatch")
        return self._deserialize(payload)
