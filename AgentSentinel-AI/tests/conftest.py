import pytest
import agentsentinel.core as core
@pytest.fixture(autouse=True)
def isolate_db(tmp_path,monkeypatch):
    monkeypatch.setattr(core,'DB_PATH',str(tmp_path/'sentinel.sqlite3'))
    core.initialize()
