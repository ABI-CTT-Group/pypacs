# Known issues

Code bugs found during the documentation refresh (2026-12). They are documented
as current behaviour in the docs; none is fixed yet. Line numbers are as of
`upstream/master` @ `118fb04`. Remove an entry when its fix lands.

## 1. `aet: null` in the config crashes queries and breaks retrieval

- **Where:** `resources/conf_template.json:5` ships `"aet": null`. The examples pass
  it on unchanged (`examples/query_and_save_metadata.py:80,91`,
  `examples/download_files.py:57`).
- **What happens:**
  - Query: pypx sets its `aet` from the option even when it is `None`. Building
    the command (`" -aet " + self.aet` in `pypx/base.py`) then raises
    `TypeError: can only concatenate str (not "NoneType") to str`.
  - Retrieve: `move_files` does `str(aet)` (`pypacs/pypacs.py:213`), so the PACS
    is asked to move to the AE title `"None"`.
- **Repro:** `pypx.base.Base({'aet': None, 'aec': 'X', 'serverIP': '1', 'serverPort': '2'}).commandSuffix()`
- **Possible fix:** fail early with a clear error when `aet` is missing or empty,
  in the examples and/or in `get_metadata`/`move_files`, and make the template
  value an obvious placeholder.

## 2. `save_metadata` crashes on a bare filename and creates only one folder level

- **Where:** `pypacs/pypacs.py:171-183`
- **What happens:** `os.path.dirname("report.json")` is `""`, so the code calls
  `os.mkdir("")` and gets `FileNotFoundError`. With a nested missing path such as
  `out/a/report.json`, `os.mkdir` fails because `out/` doesn't exist.
- **Possible fix:** `if dir_path: os.makedirs(dir_path, exist_ok=True)`.

## 3. `verify_connectivity` ignores the caller's AE titles

- **Where:** `pypacs/pypacs.py:56-76`
- **What happens:** the function takes no `aec`/`aet` and passes none to
  `pypx.echo`, so the C-ECHO uses pypx's defaults (`CHRIS-AET` calling
  `CHRIS-AEC`). A PACS that rejects unknown AE titles fails the check even when
  queries with the real AE titles succeed. Also, the `'executable'` key it passes
  is ignored by pypx, which uses its own `echoscu` default (`/usr/bin/echoscu`).
- **Possible fix:** add optional `aec`/`aet` parameters and pass them through.
  Drop the unused `'executable'` key here and in `get_metadata`/`move_files`.

## 4. `create_custom_report(custom_fields=...)` is never used

- **Where:** `pypacs/pypacs.py:289`
- **What happens:** the parameter is accepted and documented as "currently
  unused". Passing it has no effect.
- **Possible fix:** implement it or remove it from the signature.

## 5. The empty root `__init__.py` shadows the installed package

- **Where:** `__init__.py` at the repository root (0 bytes). Also
  `examples/__init__.py`, `resources/__init__.py` and `tests/__init__.py`.
- **What happens:** a Python session started in the repository root resolves
  `import pypacs` to the repo folder, not the package, so
  `pypacs.verify_connectivity` raises `AttributeError`. The tests work around it
  with `from pypacs import pypacs` (see `tests/test_create_custom_report.py`).
  `docs/source/installation.md` warns about this.
- **Possible fix:** remove the root `__init__.py`, and adjust the tests' imports
  to `import pypacs`.

## 6. Package version doesn't match the release tags

- **Where:** `pyproject.toml:7` says `version = "0.1.0"`. The repo has tags
  `v1.0.0` and `v1.1.0`.
- **Possible fix:** bump the version when tagging, or derive it from git tags
  (e.g. `setuptools-scm`).
