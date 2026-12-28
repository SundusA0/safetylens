FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY dashboard/requirements-tested.txt /tmp/constraints.txt
RUN python -m pip install --no-cache-dir -c /tmp/constraints.txt fastapi uvicorn prometheus-client
COPY dashboard/__init__.py dashboard/api.py dashboard/evidence.py dashboard/monitoring.py dashboard/report.py ./dashboard/
COPY dashboard/static/ ./dashboard/static/
COPY research/experiment-001/metrics.json research/experiment-001/audit.json ./research/experiment-001/
COPY research/experiment-002/integrity_audit.json ./research/experiment-002/
COPY research/experiment-003/manual.json ./research/experiment-003/
COPY research/experiment-004/calibration.json ./research/experiment-004/
COPY research/experiment-006/warehouse_audit.json ./research/experiment-006/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=3 --start-period=10s \
  CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]
CMD ["python", "-m", "uvicorn", "dashboard.api:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
