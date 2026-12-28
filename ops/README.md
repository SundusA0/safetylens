# SafetyLens reliability drill

Can the research API return usable evidence even when the web process is up?
This local drill checks two different failures. A missing input should return a
generic 503 on evidence routes, while Prometheus must still be able to scrape
the reason for the failure. A stopped process should instead cause scrape failure.

| Condition | Scrape (`up`) | `safetylens_evidence_ready` | Expected alert |
| --- | --- | --- | --- |
| API and six inputs healthy | 1 | 1 | None |
| API reachable, required file missing | 1 | 0 | SafetyLensEvidenceUnavailable |
| Readiness metric missing from reachable target | 1 | absent | SafetyLensEvidenceUnavailable |
| Dashboard stopped | 0 | absent | SafetyLensUnreachable |

## Run the containers

From the repository root, use Docker Engine with Compose v2 and free ports 8000 and 9090.

```sh
docker compose up --build -d --wait
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/api/v1/evidence > /dev/null
curl -fsS http://127.0.0.1:8000/metrics
```

Open [the dashboard](http://127.0.0.1:8000), [Prometheus](http://127.0.0.1:9090)
and [alerts](http://127.0.0.1:9090/alerts). Port mappings bind to loopback.
Only the dashboard code, static assets and six aggregate inputs enter the
application image alongside runtime dependencies. It runs as UID 10001 with
a read-only filesystem. Use a single worker so the process-local metrics
represent the whole service. Keep both services local.

- Check `up{job="safetylens"}` against `safetylens_evidence_ready`.
- Count errors by endpoint with `sum by (route) (increase(safetylens_requests_total{status_class="5xx"}[5m]))`.
- With sufficient traffic, inspect latency using `histogram_quantile(0.95, sum by (le, route) (rate(safetylens_request_duration_seconds_bucket[5m])))`.

The readiness gauge runs the same aggregate checks as the API on every scrape.
The request counter and latency histogram cover GET requests to health,
evidence and both export routes. Static files, query strings, raw paths,
identifiers and the metrics endpoint are excluded.

## Exercise the alerts

For a manual outage, stop just the local dashboard with `docker compose stop dashboard`.
Watch the unreachable alert go from pending to firing. Run `docker compose start dashboard`
and verify both signals return to 1 and the alert clears. When done, run
`docker compose down -v` to discard this stack and its temporary metrics.

For both failure modes, install [Prometheus and promtool](https://prometheus.io/download/)
(tested with 3.17.0) on PATH, then use Python 3.12 in a virtual environment.

```sh
python -m pip install -r dashboard/requirements-tested.txt
python -m pytest -q tests/test_dashboard.py tests/test_monitoring.py
promtool check config ops/prometheus/prometheus.yml
promtool test rules ops/prometheus/rules.test.yml
python ops/drill.py
```

The drill starts a fresh Prometheus process and API on ephemeral loopback ports.
It observes a request histogram, removes one file in a temporary copy,
checks that the API returns 503, verifies the alert, restores the copy,
then stops and restarts the API. It requires both alerts to clear after recovery.
It leaves the repository and any running Compose stack alone.

## Response notes

1. For failed scrapes, inspect `docker compose ps` and `docker compose logs dashboard`.
   Confirm the target address and service port before restarting the process.
2. For failed readiness, check the six inputs listed in
   [the evidence loader](../dashboard/evidence.py) and run `python tools/check_release.py`
   from a full checkout. Rebuild from a verified revision. Never edit a frozen
   result to make an alert clear.
3. Confirm HTTP 200 from health and evidence, both signals at 1, and no active
   alert. Record the failure, recovery and any missing detection in the review.

The two-second interval and ten-second hold are for a short exercise. Alerts
are evaluated locally. No notification channel or production uptime is implied.

## Release receipt

The optional [Azure SDK check](azure/README.md) tests conditional updates in
Azurite and supports a separate read-only check against a public Azure blob.
The dashboard itself makes no external requests.
