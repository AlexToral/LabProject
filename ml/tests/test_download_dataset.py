import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import download_dataset as dd  # noqa: E402


class FakeR2:
    """Cliente mínimo con la misma interfaz que boto3 para list y download."""

    def __init__(self, objects: dict[str, bytes]):
        self.objects = objects
        self.downloads: list[str] = []

    def get_paginator(self, name):
        assert name == "list_objects_v2"
        return self

    def paginate(self, Bucket, Prefix):
        when = datetime(2026, 1, 1, tzinfo=timezone.utc)
        contents = [
            {"Key": k, "Size": len(v), "ETag": f'"{hash(v) & 0xFFFF:x}"', "LastModified": when}
            for k, v in self.objects.items()
            if k.startswith(Prefix)
        ]
        yield {"Contents": contents}

    def download_file(self, bucket, key, filename):
        self.downloads.append(key)
        Path(filename).write_bytes(self.objects[key])


def test_downloads_preserving_structure_and_strips_prefix(tmp_path):
    client = FakeR2({"ds/a.png": b"aaa", "ds/sub/b.png": b"bb", "ds/": b"", "other/c": b"c"})

    stats = dd.sync(client, "bucket", "ds/", tmp_path)

    assert (tmp_path / "a.png").read_bytes() == b"aaa"
    assert (tmp_path / "sub" / "b.png").read_bytes() == b"bb"
    assert not (tmp_path / "other").exists()
    assert stats["downloaded"] == 2 and stats["failed"] == 0
    manifest = (tmp_path / dd.MANIFEST_FILE).read_text().splitlines()
    assert manifest[0] == "path,size,etag,last_modified"
    assert [row.split(",")[0] for row in manifest[1:]] == ["a.png", "sub/b.png"]


def test_second_run_only_downloads_changed_objects(tmp_path):
    client = FakeR2({"a": b"one", "b": b"two"})
    dd.sync(client, "bucket", "", tmp_path)

    client.objects["b"] = b"two-changed"
    client.downloads.clear()
    stats = dd.sync(client, "bucket", "", tmp_path)

    assert client.downloads == ["b"]
    assert stats["skipped"] == 1
    assert (tmp_path / "b").read_bytes() == b"two-changed"


def test_dry_run_writes_nothing(tmp_path):
    client = FakeR2({"a": b"one"})

    stats = dd.sync(client, "bucket", "", tmp_path, dry_run=True)

    assert stats["downloaded"] == 1
    assert client.downloads == []
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("key", ["../evil", "a/../../evil", "/abs/../../evil", "C:/evil"])
def test_rejects_keys_that_escape_destination(tmp_path, key):
    with pytest.raises(ValueError):
        dd.local_path_for(key, "", tmp_path)


def test_unsafe_key_is_reported_and_others_still_download(tmp_path):
    client = FakeR2({"ok.png": b"x", "../evil": b"y"})

    stats = dd.sync(client, "bucket", "", tmp_path)

    assert stats == {"total": 2, "downloaded": 1, "skipped": 0, "failed": 1, "bytes": 2}
    assert not (tmp_path.parent / "evil").exists()


def test_missing_env_vars_exit_with_code_2(monkeypatch, capsys):
    monkeypatch.setattr(dd, "load_dotenv", lambda path: None)
    for name in dd.REQUIRED_VARS:
        monkeypatch.delenv(name, raising=False)

    assert dd.main([]) == 2
    assert "R2_BUCKET" in capsys.readouterr().err
