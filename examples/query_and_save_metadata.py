"""
Query a PACS for metadata (DICOM C-FIND) and save a report as JSON.

Connection settings are read from a JSON config file; see
``resources/conf_template.json`` for a template. Set the query in
QUERY_SETTINGS below; the calling AE title (``aet``) comes from the config.
The report is saved to ``examples/out/metadata.json``.

Usage:
    python examples/query_and_save_metadata.py path/to/config.json
"""

import argparse
import json
import os
import sys

import pypacs

# ── Query ─────────────────────────────────────────────────────────────
# Any DICOM keyword can be used as a filter (wildcards allowed), e.g.
# PatientID, PatientName, Modality, StudyDate, StudyInstanceUID,
# SeriesInstanceUID. Default: all patients.
QUERY_SETTINGS = {
    "PatientID": "*",
}

# More examples:
# QUERY_SETTINGS = {"PatientID": "<PatientID>", "Modality": "MR"}
# QUERY_SETTINGS = {"StudyInstanceUID": "<StudyInstanceUID>"}
# QUERY_SETTINGS = {"SeriesInstanceUID": "<SeriesInstanceUID>"}
#
# Return extra tags: list them in QueryReturnTags (comma separated).
# They are queried per study, at SERIES level.
# QUERY_SETTINGS = {
#     "PatientID": "<PatientID prefix>*",
#     "QueryReturnTags": "Manufacturer,ManufacturerModelName",
# }
#
# Filter on any DICOM tag, at series, study or patient level; the tag is
# also returned. Tags outside the standard set are matched at SERIES level.
# QUERY_SETTINGS = {
#     "PatientID": "<PatientID prefix>*",
#     "Manufacturer": "SIEMENS",   # series level
#     "StudyID": "1",              # study level
#     "PatientWeight": "70",       # patient level
# }

# ── Report fields (None = pypacs defaults) ────────────────────────────
# The defaults also include every tag in QueryReturnTags and every filter
# tag (as series fields). Listing fields here replaces the defaults.
# Patient/study fields missing from the study record are taken from the
# study's first series.
REPORT_FIELDS = None
# REPORT_FIELDS = {
#     "patient": ["PatientName", "PatientID", "PatientBirthDate", "PatientAge", "PatientSex"],
#     "study": ["StudyInstanceUID", "StudyDate", "ModalitiesInStudy", "StudyDescription"],
#     "series": ["SeriesDate", "Modality", "SeriesDescription", "SeriesInstanceUID",
#                "NumberOfSeriesRelatedInstances", "Manufacturer", "ManufacturerModelName"],
# }

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "metadata.json")


def load_config(conf_path):
    """Load PACS connection config from a JSON file."""
    with open(conf_path) as f:
        return json.load(f)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("config", help="path to the PACS config JSON file")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    server_ip = cfg["server_ip"]
    server_port = cfg["server_port"]
    aec = cfg["aec"]
    aet = cfg.get("aet")

    # ── Step 1: Verify connectivity (DICOM C-ECHO) ────────────────────
    print(f"Checking connectivity to {server_ip}:{server_port} …")
    status = pypacs.verify_connectivity(server_ip, server_port)
    print(f"Connectivity status: {status}")
    if status != "success":
        print("ERROR: Cannot reach PACS server. Aborting.")
        sys.exit(1)

    # ── Step 2: Query (DICOM C-FIND) ──────────────────────────────────
    query_settings = {**QUERY_SETTINGS, "aet": aet}
    print(f"Querying PACS (aec={aec}, aet={aet}) with: {query_settings}")
    metadata = pypacs.get_metadata(server_ip, server_port, aec, query_settings)

    if metadata.get("status") == "error":
        print(metadata.get("data"))
        print("ERROR: C-FIND query failed. Please check your AET/AEC configuration and PACS logs.")
        sys.exit(1)

    studies = metadata["data"]
    num_series = sum(len(study.get("series", [])) for study in studies)
    print(f"Found {len(studies)} studies, {num_series} series")

    # Optional: extra conditions, applied after the query, e.g.
    # extra_query = [
    #     {'tag': 'NumberOfSeriesRelatedInstances', 'operator': '>', 'value': 100},
    # ]
    # metadata = pypacs.filter_by_extra_conditions(metadata, extra_query)

    # ── Step 3: Build report and save ─────────────────────────────────
    report = pypacs.create_custom_report(metadata, fields=REPORT_FIELDS)
    pypacs.save_metadata(report, SAVE_PATH)
    print(f"Report saved to {SAVE_PATH}")

    print("DONE")


if __name__ == "__main__":
    main()
