"""Regression tests for the API's failure and recovery boundary."""
import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient
from prometheus_client.parser import text_string_to_metric_families

from dashboard import monitoring
from dashboard.api import app


def samples(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    return [s for f in text_string_to_metric_families(response.text) for s in f.samples]


def value(client, metric, **labels):
    return next((s.value for s in samples(client)
                 if s.name == "safetylens_" + metric and s.labels == labels), 0)


def test_latency_and_count_ignore_scrapes_and_untrusted_inputs():
    with TestClient(app) as client:
        before = value(client, "requests_total", route="evidence", status_class="2xx")
        durations = value(client, "request_duration_seconds_count", route="evidence")
        assert client.get("/api/v1/evidence?note=never_export").status_code == 200
        assert client.get("/never_export").status_code == 404
        assert client.post("/api/v1/evidence").status_code == 405
        assert value(client, "requests_total", route="evidence", status_class="2xx") == before + 1
        assert value(client, "request_duration_seconds_count", route="evidence") == durations + 1
        for sample in samples(client):
            assert sample.name.startswith("safetylens_")
            assert sample.labels.get("route") in {None, *monitoring.ROUTES.values()}
            assert "never_export" not in repr(sample)


@pytest.mark.parametrize("error", [FileNotFoundError, ValueError, KeyError, TypeError, IndexError])
def test_bad_archive_is_unavailable_while_metrics_survive(monkeypatch, error):
    def broken():
        raise error("sensitive-path")

    with TestClient(app) as client:
        assert value(client, "evidence_ready") == 1
        failures = value(client, "requests_total", route="health", status_class="5xx")
        with monkeypatch.context() as m:
            m.setattr(monitoring, "load_evidence", broken)
            for path in monitoring.ROUTES:
                response = client.get(path)
                assert response.status_code == 503
                assert response.json() == {"detail": "Evidence unavailable"}
            response = client.get("/metrics")
            assert response.status_code == 200
            assert "safetylens_evidence_ready 0.0" in response.text
            assert "sensitive-path" not in response.text
            assert value(client, "requests_total", route="health", status_class="5xx") == failures + 1
        assert client.get("/health").status_code == 200
        assert value(client, "evidence_ready") == 1


def test_malformed_queue_is_an_evidence_failure_not_a_scrape_failure(tmp_path, monkeypatch):
    import json
    import shutil

    from dashboard.evidence import ROOT, SOURCES, load_evidence

    for relative in SOURCES.values():
        dest = tmp_path / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, dest)
    path = tmp_path / SOURCES["baseline"]
    payload = json.loads(path.read_text())
    payload["queue"] = []
    path.write_text(json.dumps(payload))
    monkeypatch.setattr(monitoring, "load_evidence", lambda: load_evidence(tmp_path))
    with TestClient(app) as client:
        assert client.get("/health").status_code == 503
        assert client.get("/api/v1/evidence").status_code == 503
        assert "safetylens_evidence_ready 0.0" in client.get("/metrics").text
