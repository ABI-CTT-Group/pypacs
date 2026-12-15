"""
Offline tests for which tags get_metadata sends in each C-FIND pass.

findscu is never run: asyncio.create_subprocess_shell is replaced by a fake
that records each command and returns findscu-style output.
"""

import asyncio
import re

import pytest

# The repo root has an __init__.py, so under pytest the top-level name
# `pypacs` is the repo root; the API lives one level down.
from pypacs import pypacs

STUDY_OUTPUT = "\n".join([
    "I: ---------------------------",
    "I: Find Response: 1 (Pending)",
    "I: (0010,0020) LO [P1 ]                                    #   2, 1 PatientID",
    "I: (0020,000d) UI [1.2.3]                                  #   6, 1 StudyInstanceUID",
    "I: ",
])

SERIES_OUTPUT = "\n".join([
    "I: ---------------------------",
    "I: Find Response: 1 (Pending)",
    "I: (0020,000d) UI [1.2.3]                                  #   6, 1 StudyInstanceUID",
    "I: (0020,000e) UI [1.2.3.4]                                #   8, 1 SeriesInstanceUID",
    "I: ",
])


class _FakeProcess:
    def __init__(self, stdout):
        self.stdout = stdout
        self.returncode = 0

    async def communicate(self):
        return self.stdout.encode(), b""


@pytest.fixture
def run_query(monkeypatch):
    """Run get_metadata with a fake findscu; return (study_cmds, series_cmds)."""

    def _run(query_settings):
        commands = []

        async def fake_shell(cmd, stdout=None, stderr=None):
            commands.append(cmd)
            is_study = '"QueryRetrieveLevel=STUDY"' in cmd
            return _FakeProcess(STUDY_OUTPUT if is_study else SERIES_OUTPUT)

        monkeypatch.setattr(asyncio, "create_subprocess_shell", fake_shell)
        pypacs.get_metadata("localhost", "4242", "ORTHANC", dict(query_settings))
        study = [c for c in commands if '"QueryRetrieveLevel=STUDY"' in c]
        series = [c for c in commands if '"QueryRetrieveLevel=SERIES"' in c]
        return study, series

    return _run


def keys(cmd):
    """DICOM keywords passed with -k, with or without a value."""
    return set(re.findall(r'-k "?([A-Za-z]+)', cmd))


def filters(cmd):
    """-k "Keyword=value" pairs."""
    return dict(re.findall(r'-k "([A-Za-z]+)=([^"]*)"', cmd))


EXTRA = {"PatientID": "P*", "QueryReturnTags": "Manufacturer,ManufacturerModelName"}


def test_extra_tags_not_sent_at_study_level(run_query):
    study, _ = run_query(EXTRA)
    assert len(study) == 1
    assert not {"Manufacturer", "ManufacturerModelName"} & keys(study[0])


def test_extra_tags_sent_at_series_level(run_query):
    _, series = run_query(EXTRA)
    assert len(series) == 1
    assert {"Manufacturer", "ManufacturerModelName", "SeriesInstanceUID"} <= keys(series[0])


def test_study_command_unchanged_by_extra_tags(run_query):
    with_extra, _ = run_query(EXTRA)
    without_extra, _ = run_query({"PatientID": "P*"})
    assert with_extra == without_extra


def test_filter_on_any_dicom_keyword(run_query):
    study, series = run_query({"PatientID": "P*", "Manufacturer": "SIEMENS"})
    assert filters(series[0])["Manufacturer"] == "SIEMENS"
    assert "Manufacturer" not in keys(study[0])


def test_study_only_keeps_extra_tags_at_study_level(run_query):
    study, series = run_query({**EXTRA, "StudyOnly": True, "StationName": "MR1"})
    assert series == []
    assert {"Manufacturer", "ManufacturerModelName"} <= keys(study[0])
    assert UNINDEXED <= keys(study[0])
    assert filters(study[0])["StationName"] == "MR1"


# Standard tags Orthanc does not index: at STUDY level it reads a file per study.
UNINDEXED = {"PatientAge", "PerformedStationAETitle",
             "AcquisitionProtocolName", "AcquisitionProtocolDescription"}


@pytest.mark.parametrize("settings", [EXTRA, {"PatientID": "P*"}])
def test_unindexed_tags_not_sent_at_study_level(run_query, settings):
    study, _ = run_query(settings)
    assert not UNINDEXED & keys(study[0])


@pytest.mark.parametrize("settings", [EXTRA, {"PatientID": "P*"}])
def test_unindexed_tags_sent_at_series_level(run_query, settings):
    _, series = run_query(settings)
    assert UNINDEXED <= keys(series[0])


def test_standard_filter_still_sent_at_study_level(run_query):
    study, _ = run_query(EXTRA)
    assert filters(study[0])["PatientID"] == "P*"
    assert {"StudyInstanceUID", "StudyDate", "PatientName"} <= keys(study[0])


def test_non_dicom_keys_not_sent_as_tags(run_query):
    study, series = run_query({**EXTRA, "aet": "LOCALHOST", "StationName": "MR1"})
    for cmd in study + series:
        assert not {"aet", "StudyOnly", "QueryReturnTags", "verbosity"} & keys(cmd)


def test_requested_tags_recorded_in_result(monkeypatch):
    async def fake_shell(cmd, stdout=None, stderr=None):
        is_study = '"QueryRetrieveLevel=STUDY"' in cmd
        return _FakeProcess(STUDY_OUTPUT if is_study else SERIES_OUTPUT)

    monkeypatch.setattr(asyncio, "create_subprocess_shell", fake_shell)
    metadata = pypacs.get_metadata("localhost", "4242", "ORTHANC", {
        "PatientID": "P*", "AccessionNumber": "A1", "aet": "LOCALHOST",
        "QueryReturnTags": "Manufacturer,ProtocolName,Manufacturer",
    })
    assert metadata["requested_tags"] == [
        "Manufacturer", "ProtocolName", "PatientID", "AccessionNumber"]
