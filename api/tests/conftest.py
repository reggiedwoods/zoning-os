import socket
from collections.abc import Iterator
from typing import Any

import pytest
from pytest_asyncio import is_async_test

from app.rate_limit import limiter

# SI-22: tests may reach only the compose services, never Anthropic or the web.
_ALLOWED_HOSTS = {"db", "localhost", "127.0.0.1", "::1"}


def _allowed_addresses() -> set[str]:
    addresses = set(_ALLOWED_HOSTS)
    for host in ("db", "localhost"):
        try:
            addresses.update(str(info[4][0]) for info in socket.getaddrinfo(host, None))
        except OSError:
            continue
    return {str(address) for address in addresses}


_ALLOWED = _allowed_addresses()
_real_connect = socket.socket.connect


def _guarded_connect(self: socket.socket, address: Any) -> Any:
    if isinstance(address, tuple) and str(address[0]) not in _ALLOWED:
        raise ConnectionRefusedError(f"network blocked in tests: {address[0]}")
    return _real_connect(self, address)


@pytest.fixture(autouse=True, scope="session")
def block_network() -> Iterator[None]:
    socket.socket.connect = _guarded_connect  # type: ignore[method-assign,assignment]
    yield
    socket.socket.connect = _real_connect  # type: ignore[method-assign]


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    # Tests share the session loop with the session-scoped engine and fixtures.
    session_loop = pytest.mark.asyncio(loop_scope="session")
    for item in filter(is_async_test, items):
        item.add_marker(session_loop, append=False)


@pytest.fixture(autouse=True)
def reset_rate_limits() -> None:
    limiter.reset()
