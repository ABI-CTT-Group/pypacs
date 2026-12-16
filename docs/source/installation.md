# Installation

## Prerequisites

- Python 3.8 or later
- [DCMTK](https://dicom.offis.de/dcmtk.php.en). pypx runs its tools (`echoscu`,
  `findscu`, `movescu`) from `/usr/bin`, which is where the Debian/Ubuntu package
  installs them:

  ```bash
  sudo apt-get update
  sudo apt-get install -y dcmtk
  ```

## Install pypacs

pypacs is not published on PyPI. Install it from a clone, in a virtual environment:

```bash
git clone https://github.com/ABI-CTT-Group/pypacs.git
cd pypacs

python3 -m venv .venv
source .venv/bin/activate

pip install -e .            # pypacs and its dependencies (pypx, pydicom, pandas)
pip install -e .[test]      # optional: also install pytest
```

:::{note}
The repository root contains an `__init__.py`, so a Python session started *in the
repository root* imports that folder as `pypacs` instead of the installed package.
Run your own scripts from another folder, or run them as files (e.g.
`python examples/check_connectivity.py ...`), which is how the examples work.
:::

## Build these docs

```bash
pip install -r docs/requirements.txt
sphinx-build -W -b html docs/source docs/build/html
```

Open `docs/build/html/index.html` in a browser.
