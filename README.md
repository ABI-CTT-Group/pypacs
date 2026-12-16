# pypacs

A Python package for working with a PACS: check connectivity, query metadata by any
DICOM tag, and retrieve series. It wraps [pypx](https://pypi.org/project/pypx/) and
the [DCMTK](https://dicom.offis.de/dcmtk.php.en) command-line tools.

**Documentation: https://abi-ctt-group.github.io/pypacs/**

## Install

```bash
sudo apt-get install -y dcmtk          # DCMTK tools, used by pypx

git clone https://github.com/ABI-CTT-Group/pypacs.git
cd pypacs
python3 -m venv .venv && source .venv/bin/activate
pip install -e .                       # or: pip install -e .[test]
```

## Quickstart

Copy `resources/conf_template.json`, fill in the PACS address and both AE titles,
then run an example:

```bash
python examples/check_connectivity.py my_config.json        # C-ECHO
python examples/query_and_save_metadata.py my_config.json   # C-FIND, saves a report
python examples/download_files.py my_config.json            # C-MOVE one series to a receiver
```

| Function | What it does |
|---|---|
| `verify_connectivity` | Check that the PACS answers (C-ECHO) |
| `get_metadata` | Query by any DICOM tag and return extra tags (C-FIND) |
| `create_custom_report` / `save_metadata` | Summarise metadata as patient → study → series and save it as JSON |
| `filter_by_extra_conditions` | Filter metadata after the query |
| `move_files` | Retrieve a series to a receiver (C-MOVE) |

See the [usage guide](https://abi-ctt-group.github.io/pypacs/usage.html) for details,
and [GLOSSARY.md](GLOSSARY.md) for the terms used.
