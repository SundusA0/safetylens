# Azure Blob Storage release check with Azurite

This local integration test uses the Azure SDK for Python and Microsoft's
[Azurite emulator](https://github.com/Azure/Azurite). It tests concurrent
updates to a deployment check result. It requires no cloud credentials and
makes no deployment to Azure.

From the repository root, start the [local dashboard](../../dashboard/README.md).
In another terminal, use Python 3.11+ and Node.js 24 on Linux or macOS.

```bash
(
  set -eu
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  python -m venv "$work/venv"
  "$work/venv/bin/python" -m pip install -r ops/azure/requirements.txt
  npm install --prefix "$work" --ignore-scripts --no-audit --no-fund azurite@3.38.0
  "$work/venv/bin/python" ops/azure/check.py --base-url http://127.0.0.1:8000 \
    --azurite "$work/node_modules/.bin/azurite-blob"
)
```

1. Verify the local API reports healthy and the archived cohort totals match.
   An unexpected status, redirect or mismatch stops the check before any write.
2. Start an isolated, in-memory Blob service on loopback with a one-time key.
   The only payloads are synthetic status flags. No API responses are copied.
3. Write a pending receipt, then update it conditionally using its current ETag.
   Simulate a delayed worker retrying with the stale ETag. Expect HTTP 412.
4. Download the final receipt and check exact bytes. Delete the temporary
   container and shut down Azurite. Any failed check exits nonzero.

The test runs independently of the dashboard. It does not change the API or
rely on a live storage account, Azure identity configuration or network access
after installation.

## Optional Azure Blob Storage read

Append `--check-public-read` to the Python check command to run the same
size-bounded, ETag-conditional JSON reader against
[Microsoft's public .NET release index](https://dotnetcli.blob.core.windows.net/dotnet/release-metadata/releases-index.json).
This is a transport test with a public JSON fixture. It verifies the version
and byte count returned by the service. No SafetyLens data is sent and
no credentials are needed. All writes and stale-write tests stay in Azurite.
The live read is opt-in so upstream availability does not affect CI.

To test the reader's failure cases, install pytest in the same environment
and run `python -m pytest -q tests/test_release_receipt.py`.
