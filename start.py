"""Run the Artel FastAPI and Next.js development servers together."""

import hashlib
import os
import shutil
import signal
import socket
import subprocess
import time
from contextlib import suppress
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, build_opener

PROJECT_ROOT = Path(__file__).resolve().parent
FRONTEND_ROOT = PROJECT_ROOT / "frontend"
HOST = "127.0.0.1"
API_PORT = 8013
WEB_PORT = 3000
API_URL = f"http://{HOST}:{API_PORT}"
WEB_URL = f"http://{HOST}:{WEB_PORT}"
NEXT_CLI = FRONTEND_ROOT / "node_modules/next/dist/bin/next"


def require_command(name: str) -> str:
    executable = shutil.which(name)
    if not executable:
        raise RuntimeError(f"Buyruq topilmadi: {name}. Uni o‘rnating va terminalni qayta oching.")
    return executable


def require_free_port(port: int) -> None:
    with socket.socket() as probe:
        probe.settimeout(0.5)
        if probe.connect_ex((HOST, port)) == 0:
            raise RuntimeError(f"{port} porti band. Avval shu portdagi servisni to‘xtating.")


def install_dependencies(uv: str, node: str, npm: str) -> None:
    version = subprocess.check_output([node, "--version"], text=True).strip()
    if int(version.lstrip("v").split(".")[0]) < 22:
        raise RuntimeError(f"Node.js 22 yoki yangirog‘i kerak. Joriy versiya: {version}.")

    subprocess.run([uv, "sync", "--locked"], cwd=PROJECT_ROOT, check=True)

    stamp = FRONTEND_ROOT / "node_modules/.chatbot-install"
    fingerprint = hashlib.sha256(version.encode())
    for filename in ("package.json", "package-lock.json"):
        fingerprint.update((FRONTEND_ROOT / filename).read_bytes())
    expected = fingerprint.hexdigest()
    if NEXT_CLI.is_file() and stamp.is_file() and stamp.read_text(encoding="ascii") == expected:
        return

    subprocess.run([npm, "ci", "--no-fund"], cwd=FRONTEND_ROOT, check=True)
    stamp.write_text(expected, encoding="ascii")


def launch(command: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.Popen:
    # Give each server its own process group so the launcher owns shutdown.
    if os.name == "nt":
        return subprocess.Popen(
            command, cwd=cwd, env=env, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
    return subprocess.Popen(command, cwd=cwd, env=env, start_new_session=True)


def wait_until_ready(name: str, process: subprocess.Popen, url: str) -> None:
    opener = build_opener(ProxyHandler({}))
    deadline = time.monotonic() + 60
    last_status: int | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{name} ishga tushmadi. Yuqoridagi chiqishni tekshiring.")
        try:
            with opener.open(url, timeout=2):
                return
        except HTTPError as exc:
            last_status = exc.code
            exc.close()
        except (URLError, TimeoutError):
            pass
        time.sleep(1)
    if url == f"{API_URL}/health" and last_status == 503:
        raise RuntimeError(
            "FastAPI 60 soniyada FAQ manbasini o‘qiy olmadi. Sozlamalarni tekshiring."
        )
    raise RuntimeError(f"{name} 60 soniyada tayyor bo‘lmadi ({url}).")


def stop(process: subprocess.Popen) -> None:
    if os.name == "nt":
        if process.poll() is None:
            subprocess.run(
                ["taskkill.exe", "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
    else:
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGTERM)

    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            process.kill()
        else:
            with suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def interrupt(_signum: int, _frame: object) -> None:
    raise KeyboardInterrupt


def main() -> int:
    servers: list[tuple[str, subprocess.Popen]] = []
    if os.name == "nt":
        signal.signal(signal.SIGBREAK, interrupt)

    try:
        require_free_port(API_PORT)
        require_free_port(WEB_PORT)
        uv = require_command("uv")
        node = require_command("node")
        npm = require_command("npm.cmd" if os.name == "nt" else "npm")
        install_dependencies(uv, node, npm)

        api = launch(
            [
                uv,
                "run",
                "--no-sync",
                "uvicorn",
                "app.main:create_app",
                "--factory",
                "--host",
                HOST,
                "--port",
                str(API_PORT),
            ],
            PROJECT_ROOT,
        )
        servers.append(("FastAPI", api))
        wait_until_ready("FastAPI", api, f"{API_URL}/health")

        web = launch(
            [node, str(NEXT_CLI), "dev", "--hostname", HOST, "--port", str(WEB_PORT)],
            FRONTEND_ROOT,
            {**os.environ, "CHATBOT_API_URL": API_URL},
        )
        servers.append(("Next.js", web))
        wait_until_ready("Next.js", web, WEB_URL)

        print(f"Chat tayyor: {WEB_URL}", flush=True)
        print(f"Swagger UI: {API_URL}/docs. To‘xtatish uchun Ctrl+C.", flush=True)
        while True:
            for name, process in servers:
                if process.poll() is not None:
                    raise RuntimeError(f"{name} to‘xtadi (chiqish kodi: {process.returncode}).")
            time.sleep(0.4)
    except KeyboardInterrupt:
        print("\nServislar to‘xtatilmoqda.", flush=True)
        return 0
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"Ishga tushirishda xato: {exc}", flush=True)
        return 1
    finally:
        for _, process in reversed(servers):
            stop(process)


if __name__ == "__main__":
    raise SystemExit(main())
