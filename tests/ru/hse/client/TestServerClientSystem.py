import os
import re
import shutil
import time
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from urllib.parse import urlsplit
from uuid import uuid4

import pytest

from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client


@pytest.fixture(scope="module")
def server_for_tests(tmp_path_factory):
    server_url = os.getenv("SERVER_URL")
    if server_url:
        yield server_url
        return

    java = shutil.which("java")
    if java is None:
        pytest.fail("A JDK with a java executable on PATH is required")

    project_root = Path(__file__).resolve().parents[4]
    jar_path = project_root / "server" / "HomeTask04Java.jar"
    server_dir = tmp_path_factory.mktemp("java-server")
    log_path = server_dir / "server.log"

    with log_path.open("wb") as log, Popen(
        [java, "-jar", str(jar_path), "0"],
        cwd=server_dir,
        stdin=PIPE,
        stdout=log,
        stderr=STDOUT,
        text=True,
    ) as process:
        try:
            yield _wait_for_url(process, log_path)
        finally:
            try:
                process.communicate("stop\n", timeout=5)
            except TimeoutExpired:
                process.kill()
                process.communicate()


def _wait_for_url(process, log_path):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline and process.poll() is None:
        output = log_path.read_text(encoding="utf-8", errors="replace")
        match = re.search(r"Listening on http://localhost:(\d+)/", output)
        if match:
            return f"http://127.0.0.1:{match.group(1)}"
        time.sleep(0.1)
    output = log_path.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(f"The Java test server did not start:\n{output}")


class TestServerClientSystem:
    def test_client_register_success(self, server_for_tests):
        client = Client(server_for_tests, None)
        login = f"register_{uuid4().hex}"

        account = client.register(login, "somePassword")
        assert account is not None
        assert account.active_session is not None
        assert client.logout(account)

    def test_client_login_success(self, server_for_tests):
        client = Client(server_for_tests, None)
        login = f"relogin_{uuid4().hex}"
        account = client.register(login, "somePassword")
        assert account is not None
        assert client.logout(account)

        account = client.login(login, "somePassword")
        assert account is not None
        assert account.active_session is not None
        assert client.logout(account)

    def test_java_balance_protocol(self, server_for_tests):
        client = Client(server_for_tests, None)
        account = client.register(f"balance_{uuid4().hex}", "somePassword")
        assert account is not None
        balance = client.get_balance(account)

        assert client.deposit(account, 25.5) == pytest.approx(balance + 25.5)
        assert client.withdraw(account, 10.25) == pytest.approx(balance + 15.25)
        assert client.get_balance(account) == pytest.approx(balance + 15.25)
        assert client.logout(account)

    def test_ping_checks_service_port(self, server_for_tests):
        api_client = ApiClient(server_for_tests)
        host = urlsplit(server_for_tests).hostname
        assert host is not None
        assert api_client.ping(host, retry_count=1)
