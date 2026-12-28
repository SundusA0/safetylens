"""Test SafetyLens release receipts against a private, ephemeral Azurite process."""
import argparse
import base64
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path

from azure.core import MatchConditions
from azure.core.exceptions import ResourceModifiedError
from azure.core.pipeline.transport import RequestsTransport
from azure.storage.blob import BlobClient, BlobServiceClient


def check_api(base_url):
    """Only read the loopback API. No redirects, credentials or forwarded content."""
    match = re.fullmatch(r"http://127\.0\.0\.1:([0-9]{1,5})/?", base_url)
    if not match or not 1 <= int(match[1]) <= 65535:
        raise ValueError("Expected http://127.0.0.1:PORT")

    def read(path):
        conn = HTTPConnection("127.0.0.1", int(match[1]), timeout=5)
        try:
            conn.request("GET", path)
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError(f"{path} returned HTTP {response.status}")
            return json.loads(response.read())
        finally:
            conn.close()

    if read("/health").get("status") != "ok":
        raise RuntimeError("Health check failed")
    cohort = read("/api/v1/evidence")["cohort"]
    if (cohort["articles"], cohort["report_links"]) != (65648, 256240):
        raise RuntimeError("Unexpected archived cohort")


@contextmanager
def emulator(executable):
    """Use a random account key and let the OS allocate an unused port."""
    binary = shutil.which(executable)
    if not binary:
        raise FileNotFoundError("Install azurite-blob or specify --azurite")
    key = base64.b64encode(secrets.token_bytes(64)).decode("ascii")
    env = {"PATH": os.environ["PATH"], "AZURITE_ACCOUNTS": f"safetylens:{key}"}
    command = [os.path.abspath(binary), "--blobHost", "127.0.0.1", "--blobPort", "0",
               "--inMemoryPersistence", "--disableTelemetry", "--silent"]
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "startup.log"
        with log.open("w") as output:
            proc = subprocess.Popen(command, cwd=tmp, env=env, stdout=output)
        try:
            deadline = time.monotonic() + 20
            while proc.poll() is None and time.monotonic() < deadline:
                match = re.search(r"listens on (http://127\.0\.0\.1:\d+)\s", log.read_text())
                if match:
                    yield match[1] + "/safetylens", key
                    return
                time.sleep(0.1)
            raise RuntimeError("Azurite failed to start within 20 seconds")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def read_snapshot(blob):
    """Only accept a small JSON document from the version we inspected."""
    props = blob.get_blob_properties()
    if not (0 < props.size <= 256 * 1024) or not props.etag:
        raise RuntimeError("Missing version or unexpected object size")
    reader = blob.download_blob(offset=0, length=props.size, etag=props.etag,
                                match_condition=MatchConditions.IfNotModified)
    data = reader.readall()
    if len(data) != props.size or reader.properties.etag != props.etag:
        raise RuntimeError("Snapshot changed during the read")
    if not isinstance(json.loads(data), dict):
        raise ValueError("Expected a JSON object")
    return data


def public_read():
    """Optional live SDK contract check. Only Microsoft's public fixture is read."""
    url = "https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/releases-index.json"
    with BlobClient.from_blob_url(url, credential=None, retry_total=0,
                                  connection_timeout=8, read_timeout=10) as blob:
        data = read_snapshot(blob)
        if not json.loads(data).get("releases-index"):
            raise RuntimeError("Public JSON fixture changed")
        print(f"PASS Azure Blob Storage public read ({len(data)} bytes, matching ETag).")


def verify_receipt(service):
    """A stale writer must not be able to replace the completed check."""
    container = service.create_container("release-checks")
    try:
        blob = container.get_blob_client("latest.json")
        initial = blob.upload_blob(b'{"status":"pending"}')
        condition = dict(overwrite=True, etag=initial["etag"],
                         match_condition=MatchConditions.IfNotModified)
        passed = b'{"health":"ok","cohort_check":"passed"}'
        blob.upload_blob(passed, **condition)
        try:
            blob.upload_blob(b'{"status":"stale"}', **condition)
        except ResourceModifiedError as exc:
            if exc.status_code != 412:
                raise
        else:
            raise RuntimeError("Stale write unexpectedly succeeded")
        if read_snapshot(blob) != passed:
            raise RuntimeError("Receipt changed after rejected write")
    finally:
        container.delete_container()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--azurite", default="azurite-blob")
    parser.add_argument("--check-public-read", action="store_true",
                        help="Also read public Microsoft release metadata from Azure Blob Storage")
    args = parser.parse_args()
    check_api(args.base_url)
    with emulator(args.azurite) as (url, key):
        with BlobServiceClient(url, credential=key, api_version="2023-11-03",
                               transport=RequestsTransport(use_env_settings=False),
                               retry_total=0, connection_timeout=5, read_timeout=5) as service:
            verify_receipt(service)
    print("PASS SafetyLens health and cohort checks. Azurite accepted an ETag update, "
          "rejected a stale write (HTTP 412) and returned the original receipt byte-for-byte.")

    if args.check_public_read:
        public_read()


if __name__ == "__main__":
    main()
