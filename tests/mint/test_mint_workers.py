import socket

from click.testing import CliRunner

from cashu.core.settings import settings
from cashu.mint import main as mint_main


def test_workers_need_postgres(monkeypatch):
    monkeypatch.setattr(settings, "mint_database", "data/mint")
    started = []
    monkeypatch.setattr(mint_main.uvicorn, "run", lambda *a, **k: started.append(a))
    result = CliRunner().invoke(mint_main.main, ["--workers", "2"])
    assert result.exit_code != 0
    assert "needs Postgres" in result.output
    assert not started


def test_workers_refuse_the_rpc_server(monkeypatch):
    monkeypatch.setattr(settings, "mint_database", "postgres://u:p@localhost:5432/mint")
    monkeypatch.setattr(settings, "mint_require_auth", False)
    monkeypatch.setattr(settings, "mint_rpc_server_enable", True)
    started = []
    monkeypatch.setattr(mint_main.uvicorn, "run", lambda *a, **k: started.append(a))
    result = CliRunner().invoke(mint_main.main, ["--workers", "2"])
    assert result.exit_code != 0
    assert "management RPC" in result.output
    assert not started


def test_workers_prepare_once_then_start(monkeypatch):
    monkeypatch.setattr(settings, "mint_database", "postgres://u:p@localhost:5432/mint")
    monkeypatch.setattr(settings, "mint_require_auth", False)
    monkeypatch.setattr(settings, "mint_rpc_server_enable", False)
    calls = []

    async def prepare_once():
        calls.append("prepare")

    monkeypatch.setattr(mint_main, "prepare_once", prepare_once)

    class Multiprocess:
        def __init__(self, config, target, sockets):
            calls.append(("start", config.workers, [s.proto for s in sockets]))
            for s in sockets:
                s.close()

        def run(self):
            calls.append("run")

    monkeypatch.setattr(mint_main.uvicorn.supervisors, "Multiprocess", Multiprocess)
    result = CliRunner().invoke(mint_main.main, ["--workers", "3", "--port", "0"])
    assert result.exit_code == 0, result.output
    # The shared socket is marked as TCP, so asyncio turns Nagle off on its connections.
    assert calls == ["prepare", ("start", 3, [socket.IPPROTO_TCP]), "run"]
