"""
Offline tests for the scripts in examples/: each takes the PACS config path
as a command-line argument and passes the config values to pypacs.
All PACS calls are replaced by fakes.
"""

import importlib.util
import json
import os

import pytest

EXAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "examples")


def load_example(name):
    path = os.path.join(EXAMPLES_DIR, name + ".py")
    spec = importlib.util.spec_from_file_location("example_" + name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def config(tmp_path):
    path = tmp_path / "pacs.json"
    path.write_text(json.dumps({
        "server_ip": "pacs.example", "server_port": "4242",
        "aec": "ORTHANC", "aet": "MYAET",
    }))
    return str(path)


@pytest.fixture
def calls():
    return []


def fake(calls, name, result=None):
    def _fake(*args, **kwargs):
        calls.append((name, args, kwargs))
        return result
    return _fake


@pytest.mark.parametrize("name", ["check_connectivity", "download_files",
                                  "query_and_save_metadata"])
def test_config_path_is_required(name):
    with pytest.raises(SystemExit) as exc:
        load_example(name).main([])
    assert exc.value.code == 2  # argparse usage error


# ── check_connectivity ────────────────────────────────────────────────
def test_check_connectivity_uses_config(monkeypatch, config, calls):
    ex = load_example("check_connectivity")
    monkeypatch.setattr(ex.pypacs, "verify_connectivity",
                        fake(calls, "echo", "success"), raising=False)
    ex.main([config])
    assert calls == [("echo", ("pacs.example", "4242"), {})]


def test_check_connectivity_exits_on_failure(monkeypatch, config, calls):
    ex = load_example("check_connectivity")
    monkeypatch.setattr(ex.pypacs, "verify_connectivity",
                        fake(calls, "echo", "error"), raising=False)
    with pytest.raises(SystemExit) as exc:
        ex.main([config])
    assert exc.value.code == 1


# ── download_files ────────────────────────────────────────────────────
def test_download_files_refuses_empty_uids(monkeypatch, config, calls):
    ex = load_example("download_files")
    monkeypatch.setattr(ex.pypacs, "move_files", fake(calls, "move"), raising=False)
    with pytest.raises(SystemExit) as exc:
        ex.main([config])
    assert exc.value.code == 1
    assert calls == []


def test_download_files_uses_config_and_query(monkeypatch, config, calls):
    ex = load_example("download_files")
    monkeypatch.setattr(ex.pypacs, "move_files", fake(calls, "move"), raising=False)
    query = {"StudyInstanceUID": "1.2.3", "SeriesInstanceUID": "1.2.3.4"}
    monkeypatch.setattr(ex, "QUERY_SETTINGS", query)
    ex.main([config])
    assert calls == [("move", (), {
        "server_ip": "pacs.example", "server_port": "4242",
        "aec": "ORTHANC", "aet": "MYAET", "query_settings": query,
    })]


# ── query_and_save_metadata ───────────────────────────────────────────
METADATA = {"status": "success", "data": [{
    "PatientID": {"value": "P1"}, "StudyInstanceUID": {"value": "1.2.3"},
    "series": [{"SeriesInstanceUID": {"value": "1.2.3.4"}}],
}]}


def patch_query(monkeypatch, ex, calls, echo="success", metadata=METADATA):
    monkeypatch.setattr(ex.pypacs, "verify_connectivity", fake(calls, "echo", echo), raising=False)
    monkeypatch.setattr(ex.pypacs, "get_metadata", fake(calls, "find", metadata), raising=False)
    monkeypatch.setattr(ex.pypacs, "create_custom_report", fake(calls, "report", {"P1": {}}), raising=False)
    monkeypatch.setattr(ex.pypacs, "save_metadata", fake(calls, "save"), raising=False)


def test_query_uses_config_and_injects_aet(monkeypatch, config, calls):
    ex = load_example("query_and_save_metadata")
    patch_query(monkeypatch, ex, calls)
    monkeypatch.setattr(ex, "QUERY_SETTINGS", {"PatientID": "P*"})
    ex.main([config])
    names = [c[0] for c in calls]
    assert names == ["echo", "find", "report", "save"]
    find_args = calls[1][1]
    assert find_args == ("pacs.example", "4242", "ORTHANC", {"PatientID": "P*", "aet": "MYAET"})
    save_path = calls[3][1][1]
    assert os.path.basename(save_path) == "metadata.json"


def test_query_exits_when_unreachable(monkeypatch, config, calls):
    ex = load_example("query_and_save_metadata")
    patch_query(monkeypatch, ex, calls, echo="error")
    with pytest.raises(SystemExit) as exc:
        ex.main([config])
    assert exc.value.code == 1
    assert [c[0] for c in calls] == ["echo"]


def test_query_exits_on_find_error(monkeypatch, config, calls):
    ex = load_example("query_and_save_metadata")
    patch_query(monkeypatch, ex, calls, metadata={"status": "error", "data": "E: boom"})
    with pytest.raises(SystemExit) as exc:
        ex.main([config])
    assert exc.value.code == 1
    assert "save" not in [c[0] for c in calls]
