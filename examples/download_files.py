"""
Retrieve a DICOM series from a PACS to a receiver (DICOM C-MOVE).

Connection settings are read from a JSON config file; see
``resources/conf_template.json`` for a template. ``aet`` in the config is the
calling AE title, which is also the move destination: the PACS sends the
series to the receiver listening under that AE title. Set the series to
retrieve in QUERY_SETTINGS below.

Usage:
    python examples/download_files.py path/to/config.json

Before retrieving:
    1. Make sure both the PACS and the receiver are running. To run a
       receiver on your own machine with DCMTK's storescp:
        a. Install DCMTK if needed:  sudo apt-get install -y dcmtk
        b. Create a folder for the received files and open a terminal in it.
        c. Run:  storescp -v <port> -aet <aet> -tos 3 -dhl -ss dcm -tn
    2. Register the receiver (AE title, hostname/IP and port) in the
       PACS. In DCM4CHEE, for example: 'AE Management' tab → 'New AET', enter
       the AE title, hostname and port, click 'Echo' to check connectivity,
       then 'Create'.
"""

import argparse
import json
import sys

import pypacs

# ── Series to retrieve: StudyInstanceUID and SeriesInstanceUID are required ──
QUERY_SETTINGS = {
    "StudyInstanceUID": "",
    "SeriesInstanceUID": "",
}


def load_config(conf_path):
    """Load PACS connection config from a JSON file."""
    with open(conf_path) as f:
        return json.load(f)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("config", help="path to the PACS config JSON file")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)

    missing = [k for k in ("StudyInstanceUID", "SeriesInstanceUID") if not QUERY_SETTINGS.get(k)]
    if missing:
        print(f"ERROR: set {', '.join(missing)} in QUERY_SETTINGS before running.")
        sys.exit(1)

    pypacs.move_files(server_ip=cfg["server_ip"], server_port=cfg["server_port"],
                      aec=cfg["aec"], aet=cfg.get("aet"), query_settings=QUERY_SETTINGS)

    print("DONE")


if __name__ == "__main__":
    main()
