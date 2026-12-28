"""Exercise a disposable SafetyLens copy against a real Prometheus server."""
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
HTTP = build_opener(ProxyHandler({}))


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def request(url, status=200):
    try:
        with HTTP.open(url, timeout=2) as response:
            if response.status != status:
                raise RuntimeError(f"Expected {status}, received {response.status}")
            return json.load(response)
    except HTTPError as exc:
        if exc.code != status:
            raise
        return json.load(exc)


def wait_for(label, check, timeout=45):
    started = time.monotonic()
    while time.monotonic() - started < timeout:
        try:
            if check():
                print(f"PASS {label} ({time.monotonic() - started:.1f}s)", flush=True)
                return
        except OSError:
            pass  # A process may still be starting.
        time.sleep(0.25)
    raise RuntimeError(f"Timeout: {label}")


@contextmanager
def running(folder, *command):
    child = subprocess.Popen(command, cwd=folder)
    try:
        yield child
    finally:
        child.terminate()
        try:
            child.wait(timeout=8)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def drill(work):
    api_port, prom_port = port(), port()
    while api_port == prom_port:
        prom_port = port()
    api = f"http://127.0.0.1:{api_port}"
    prom = f"http://127.0.0.1:{prom_port}/api/v1/"
    config = ROOT / "ops/prometheus"
    for path in ("dashboard", "research"):
        shutil.copytree(ROOT / path, work / path, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(config / "rules.yml", work / "rules.yml")
    (work / "prometheus.yml").write_text(
        (config / "prometheus.yml").read_text().replace("dashboard:8000", f"127.0.0.1:{api_port}"))

    def sample(expr):
        rows = request(prom + "query?" + urlencode({"query": expr}))["data"]["result"]
        return float(rows[0]["value"][1]) if len(rows) == 1 else None

    def firing():
        return {a["labels"]["alertname"] for a in request(prom + "alerts")["data"]["alerts"]
                if a["state"] == "firing"}

    def recovered():
        return (sample('up{job="safetylens"}') == 1 and
                sample("safetylens_evidence_ready") == 1 and not firing() and
                request(api + "/health")["status"] == "ok")

    def serve():
        return running(work, sys.executable, "-m", "uvicorn", "dashboard.api:app",
                       "--host", "127.0.0.1", "--port", str(api_port), "--log-level", "warning")

    with running(work, "prometheus", "--config.file=prometheus.yml", "--log.level=error",
                 f"--web.listen-address=127.0.0.1:{prom_port}", "--storage.tsdb.path=tsdb"):
        with serve():
            wait_for("healthy target and valid evidence", recovered)
            request(api + "/api/v1/evidence")
            wait_for("request histogram scraped", lambda: sample(
                'safetylens_request_duration_seconds_count{route="evidence"}') == 1)
            archive = work / "research/experiment-001/metrics.json"
            saved = archive.read_bytes()
            archive.unlink()
            request(api + "/health", 503)
            wait_for("evidence alert while scrape still succeeds", lambda: (
                firing() == {"SafetyLensEvidenceUnavailable"} and
                sample('up{job="safetylens"}') == 1 and sample("safetylens_evidence_ready") == 0
                and (sample('safetylens_requests_total{route="health",status_class="5xx"}') or 0) >= 1))
            archive.write_bytes(saved)
            wait_for("evidence restored and alert cleared", recovered)
        wait_for("stopped service detected", lambda: (
            firing() == {"SafetyLensUnreachable"} and sample('up{job="safetylens"}') == 0))
        with serve():
            wait_for("service restarted and alert cleared", recovered)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        drill(Path(directory))
