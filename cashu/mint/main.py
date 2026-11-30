import asyncio
import socket
from typing import Optional

import click
import uvicorn
import uvicorn.supervisors
from click import Context

from ..core.settings import VERSION, settings


async def prepare_once() -> None:
    """Does what has to happen once, before the workers start: brings the databases up to date
    and stores the keysets. Workers starting together would otherwise race each other to insert
    the same keyset, and the losers would fail to start. Each worker's own startup then finds
    both done."""
    from ..core.migrations import migrate_databases
    from . import migrations as mint_migrations
    from .auth import migrations as auth_migrations
    from .startup import auth_ledger, ledger

    try:
        await migrate_databases(ledger.db, mint_migrations)
        await ledger._startup_keysets()
        if settings.mint_require_auth:
            await migrate_databases(auth_ledger.db, auth_migrations)
            await auth_ledger.init_keysets()
    finally:
        await ledger.db.engine.dispose()
        await auth_ledger.db.engine.dispose()


@click.command(
    context_settings=dict(
        ignore_unknown_options=True,
        allow_extra_args=True,
    )
)
@click.version_option(version=VERSION, prog_name="Nutshell")
@click.option("--port", default=settings.mint_listen_port, help="Port to listen on")
@click.option("--host", default=settings.mint_listen_host, help="Host to run mint on")
@click.option("--ssl-keyfile", default=None, help="Path to SSL keyfile")
@click.option("--ssl-certfile", default=None, help="Path to SSL certificate")
@click.option(
    "--workers",
    default=settings.mint_workers,
    type=click.IntRange(min=1),
    help="Processes serving the mint (MINT_WORKERS); more than one needs Postgres",
)
@click.pass_context
def main(
    ctx: Context,
    port: int = settings.mint_listen_port,
    host: str = settings.mint_listen_host,
    ssl_keyfile: Optional[str] = None,
    ssl_certfile: Optional[str] = None,
    workers: int = settings.mint_workers,
):
    """This routine starts the uvicorn server if the Cashu mint is
    launched with `poetry run mint` at root level"""
    # this beautiful beast parses all command line arguments and passes them to the uvicorn server
    d = dict()
    for a in ctx.args:
        item = a.split("=")
        if len(item) > 1:  # argument like --key=value
            d[item[0].strip("--").replace("-", "_")] = (
                int(item[1])  # need to convert to int if it's a number
                if item[1].isdigit()
                else item[1]
            )
        else:
            d[a.strip("--")] = True  # argument like --key

    options = dict(
        port=port,
        host=host,
        ssl_keyfile=ssl_keyfile,
        ssl_certfile=ssl_certfile,
        proxy_headers=settings.mint_rate_limit_proxy_trust,
        forwarded_allow_ips=settings.mint_forwarded_allow_ips,
        **d,
    )

    if workers == 1:
        config = uvicorn.Config("cashu.mint.app:app", **options)  # type: ignore
        server = uvicorn.Server(config)
        server.run()
        return

    # Several processes on one port, each with its own event loop: Python runs one thread of
    # Python code at a time per process, so one process uses about one core.
    if "://" not in settings.mint_database or (
        settings.mint_require_auth and "://" not in settings.mint_auth_database
    ):
        raise click.UsageError(
            "--workers above 1 needs Postgres: SQLite takes one writer at a time, and the"
            " workers would lock each other out"
        )
    if settings.mint_rpc_server_enable:
        raise click.UsageError(
            "--workers above 1 can't run the management RPC server: it listens on one port."
            " Set MINT_RPC_SERVER_ENABLE=FALSE, or run one worker"
        )
    asyncio.run(prepare_once())
    config = uvicorn.Config("cashu.mint.app:app", workers=workers, **options)  # type: ignore
    server = uvicorn.Server(config)
    sock = config.bind_socket()
    # uvicorn makes the shared socket without a protocol number, and asyncio turns Nagle off
    # (TCP_NODELAY) only on connections from a socket marked as TCP. Without it, a response
    # written in two parts waits for the client's delayed ACK: about 40 ms each.
    if sock.family in (socket.AF_INET, socket.AF_INET6) and sock.proto == 0:
        sock = socket.socket(sock.family, sock.type, socket.IPPROTO_TCP, fileno=sock.detach())
    uvicorn.supervisors.Multiprocess(config, target=server.run, sockets=[sock]).run()
