# pypacs

[pypacs](https://github.com/ABI-CTT-Group/pypacs) is a Python package for working
with a PACS (Picture Archiving and Communication System): check that it is reachable,
query it for metadata, and retrieve series from it. It wraps
[pypx](https://pypi.org/project/pypx/), which drives the
[DCMTK](https://dicom.offis.de/dcmtk.php.en) command-line tools.

## Quickstart

Install pypacs and DCMTK (see [Installation](installation.md)), write a
[config file](configuration.md), then:

```python
import json
import pypacs

cfg = json.load(open("my_config.json"))

pypacs.verify_connectivity(cfg["server_ip"], cfg["server_port"])   # "success" or "error"

metadata = pypacs.get_metadata(
    cfg["server_ip"], cfg["server_port"], cfg["aec"],
    {"PatientID": "<PatientID>", "Modality": "MR", "aet": cfg["aet"]},
)
report = pypacs.create_custom_report(metadata)
pypacs.save_metadata(report, "out/report.json")
```

[Usage](usage.md) explains each step, and the `examples/` folder has a runnable
script for each one.

```{toctree}
:maxdepth: 2
:caption: Contents

installation
configuration
usage
pacs-background
glossary
api
```
