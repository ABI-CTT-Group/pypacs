"""
Check that a PACS is reachable (DICOM C-ECHO).

Connection settings are read from a JSON config file; see
``resources/conf_template.json`` for a template.

Usage:
    python examples/check_connectivity.py path/to/config.json
"""

import argparse
import json
import sys

import pypacs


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

    print(f"Checking connectivity to {server_ip}:{server_port} …")
    status = pypacs.verify_connectivity(server_ip, server_port)
    print(f"Connectivity status: {status}")
    if status != "success":
        sys.exit(1)

    print("DONE")


if __name__ == "__main__":
    main()
