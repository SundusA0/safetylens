"""Fail closed when a release check is stale, malformed or misdirected."""
from types import SimpleNamespace

import pytest

pytest.importorskip("azure.storage.blob")
from azure.core import MatchConditions

from ops.azure.check import check_api, read_snapshot


@pytest.mark.parametrize("url", ["https://example.net:8000", "http://localhost:8000",
                                 "http://127.0.0.1:0", "http://127.0.0.1:65536",
                                 "http://127.0.0.1:8000/api"])
def test_only_numeric_loopback_is_allowed(url):
    with pytest.raises(ValueError):
        check_api(url)


class Blob:
    def __init__(self, data=b'{}', version="v1", size=2):
        self.data = data
        self.properties = SimpleNamespace(etag=version)
        self.size = size

    def get_blob_properties(self):
        return SimpleNamespace(etag="v1", size=self.size)

    def download_blob(self, **kwargs):
        assert kwargs == dict(offset=0, length=self.size, etag="v1",
                              match_condition=MatchConditions.IfNotModified)
        return self

    def readall(self):
        return self.data


def test_consistent_snapshot():
    assert read_snapshot(Blob()) == b'{}'


@pytest.mark.parametrize("blob", [Blob(size=0), Blob(size=262145), Blob(version="v2"),
                                  Blob(data=b"{"), Blob(data=b"[]"), Blob(data=b"xx")])
def test_unusable_snapshot(blob):
    with pytest.raises((RuntimeError, ValueError)):
        read_snapshot(blob)
