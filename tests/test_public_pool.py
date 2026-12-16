from concurrent.futures import ThreadPoolExecutor
import pytest
from scripts.public_host import connect, reserve

def test_public_pool_is_shared_and_persistent(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    connect().close()
    def attempt(i):
        connection=connect()
        try:
            reserve(connection)
            return 1
        except RuntimeError:
            return 0
        finally:
            connection.close()
    with ThreadPoolExecutor(8) as workers:
        assert sum(workers.map(attempt,range(151)))==120
    with pytest.raises(RuntimeError):
        reserve(connect())
