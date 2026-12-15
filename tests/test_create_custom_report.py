# The repo root has an __init__.py, so under pytest the top-level name
# `pypacs` is the repo root; the API lives one level down.
from pypacs import pypacs


def _tag(label, value):
    return {"tag": "", "value": value, "label": label}


def _metadata(study_extra=None):
    study = {
        "PatientID": _tag("PatientID", "P1"),
        "StudyInstanceUID": _tag("StudyInstanceUID", "1.2.3"),
        "series": [
            {
                "SeriesInstanceUID": _tag("SeriesInstanceUID", "1.2.3.4"),
                "StudyID": _tag("StudyID", "from-series"),
                "PatientWeight": _tag("PatientWeight", "70"),
            },
            {
                "SeriesInstanceUID": _tag("SeriesInstanceUID", "1.2.3.5"),
                "StudyID": _tag("StudyID", "second-series"),
                "PatientWeight": _tag("PatientWeight", "99"),
            },
        ],
    }
    study.update(study_extra or {})
    return {"data": [study]}


FIELDS = {
    "patient": ["PatientID", "PatientWeight"],
    "study": ["StudyInstanceUID", "StudyID"],
    "series": ["SeriesInstanceUID"],
}


def test_study_field_filled_from_first_series():
    report = pypacs.create_custom_report(_metadata(), fields=FIELDS)
    assert report["P1"]["PatientWeight"] == "70"
    assert report["P1"]["study"]["1.2.3"]["StudyID"] == "from-series"


def test_study_field_not_overwritten_by_series():
    metadata = _metadata({"StudyID": _tag("StudyID", "from-study")})
    report = pypacs.create_custom_report(metadata, fields=FIELDS)
    assert report["P1"]["study"]["1.2.3"]["StudyID"] == "from-study"


def _series_with_requested_tags():
    metadata = _metadata()
    for i, series in enumerate(metadata["data"][0]["series"]):
        series["Manufacturer"] = _tag("Manufacturer", f"maker-{i}")
        series["ProtocolName"] = _tag("ProtocolName", f"protocol-{i}")
        series["PatientID"] = _tag("PatientID", "P1")
    metadata["requested_tags"] = ["Manufacturer", "ProtocolName", "PatientID"]
    return metadata


def test_default_report_includes_requested_tags():
    report = pypacs.create_custom_report(_series_with_requested_tags())
    series = report["P1"]["study"]["1.2.3"]["series"]
    assert series["1.2.3.4"]["Manufacturer"] == "maker-0"
    assert series["1.2.3.4"]["ProtocolName"] == "protocol-0"
    assert series["1.2.3.5"]["Manufacturer"] == "maker-1"


def test_requested_tag_already_in_report_not_added_to_series():
    report = pypacs.create_custom_report(_series_with_requested_tags())
    assert report["P1"]["PatientID"] == "P1"
    assert "PatientID" not in report["P1"]["study"]["1.2.3"]["series"]["1.2.3.4"]


def test_explicit_fields_ignore_requested_tags():
    report = pypacs.create_custom_report(_series_with_requested_tags(), fields=FIELDS)
    assert set(report["P1"]["study"]["1.2.3"]["series"]["1.2.3.4"]) == {"SeriesInstanceUID"}


def test_default_report_without_requested_tags_unchanged():
    report = pypacs.create_custom_report(_metadata())
    assert set(report["P1"]["study"]["1.2.3"]["series"]["1.2.3.4"]) == {"SeriesInstanceUID"}
