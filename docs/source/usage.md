# Usage

Each section has a runnable script in `examples/`. Every script takes the path of
a [config file](configuration.md):

```bash
python examples/check_connectivity.py my_config.json
```

Make sure the PACS is running before you start.

## Check connectivity

{py:func}`pypacs.verify_connectivity` sends a DICOM C-ECHO to the PACS and returns
`"success"` or `"error"`.

```python
status = pypacs.verify_connectivity("192.0.2.10", "4242")
```

Example: `examples/check_connectivity.py`.

## Query metadata

{py:func}`pypacs.get_metadata` sends a DICOM C-FIND query and returns the
**metadata**: a dict whose `"status"` is `"success"` or `"error"` and whose
`"data"` is a list of studies, each with a `"series"` list. Every tag is stored
as `{"tag": ..., "value": ..., "label": ...}`.

The query is a dict of options and **filter tags**. The calling AE title goes in it
as `"aet"`:

```python
query_settings = {
    "aet": "<CALLING_AE_TITLE>",
    "PatientID": "<PatientID prefix>*",   # wildcards: * and ?
    "Modality": "MR",
}
metadata = pypacs.get_metadata("192.0.2.10", "4242", "<CALLED_AE_TITLE>", query_settings)
```

### Filter tags

Any DICOM keyword can be a filter tag, e.g. `PatientID`, `PatientName`, `StudyDate`,
`Modality`, `StudyInstanceUID`, `SeriesInstanceUID`, `Manufacturer`. pypacs also
returns every filter tag in the results, so you don't need to list it twice.

### Returning extra tags

To return tags without filtering on them, list them, comma separated, in
`QueryReturnTags`:

```python
query_settings = {
    "aet": "<CALLING_AE_TITLE>",
    "PatientID": "<PatientID prefix>*",
    "QueryReturnTags": "Manufacturer,ManufacturerModelName",
}
```

Every query returns the **standard tags** ({py:data}`pypacs.pypacs.STANDARD_TAGS`).
Any other tag is an **extra tag**.

### Query levels

A query runs in two passes: one STUDY-level C-FIND, then one SERIES-level C-FIND per
study found.

- The STUDY-level query sends only {py:data}`pypacs.pypacs.STUDY_LEVEL_TAGS`.
- Extra tags, and the few standard tags Orthanc does not index (`PatientAge`,
  `PerformedStationAETitle`, `AcquisitionProtocolName`,
  `AcquisitionProtocolDescription`), are sent **only** in the SERIES-level query.
  They are matched per series and appear on each series, not on the study.

Asking Orthanc for an unindexed tag at study level makes it read one file per study,
which can take long enough for the connection to be aborted. Querying those tags per
series avoids that (see `docs/adr/0001-extra-tags-at-series-level.md`).

Set `"StudyOnly": True` to skip the SERIES pass. The STUDY-level query then sends
every requested tag and the results have no series.

### Build a report

{py:func}`pypacs.create_custom_report` turns metadata into a **report** nested
patient → study → series, holding only tag values:

```python
report = pypacs.create_custom_report(metadata)
# {"<PatientID>": {"PatientName": ..., ...,
#                  "study": {"<StudyInstanceUID>": {"StudyDate": ..., ...,
#                                                   "series": {"<SeriesInstanceUID>": {...}}}}}}
```

The default fields are:

| Level | Fields |
|---|---|
| patient | `PatientName`, `PatientID`, `PatientBirthDate`, `PatientAge`, `PatientSex` |
| study | `StudyInstanceUID`, `StudyDate`, `ModalitiesInStudy`, `StudyDescription` |
| series | `SeriesDate`, `Modality`, `SeriesDescription`, `SeriesInstanceUID`, `NumberOfSeriesRelatedInstances` |

The **requested tags** (every tag in `QueryReturnTags` and every filter tag) are
added to the series fields. Pass `fields={"patient": [...], "study": [...],
"series": [...]}` to choose the fields yourself. That replaces the defaults, and
requested tags are no longer added.

Patient and study fields missing from a study record, such as extra tags that were
only queried per series, are taken from the study's first series.

### Extra conditions

{py:func}`pypacs.filter_by_extra_conditions` filters metadata after the query, in
Python. It currently supports only `NumberOfSeriesRelatedInstances`:

```python
extra_query = [{"tag": "NumberOfSeriesRelatedInstances", "operator": ">", "value": 100}]
metadata = pypacs.filter_by_extra_conditions(metadata, extra_query)
```

The operators are `>`, `>=`, `==`, `<`, `<=` and `!=`. Series that fail the
condition are removed, and so are studies left with no series.
{py:func}`pypacs.get_total_num_of_slices` sums `NumberOfSeriesRelatedInstances`
over all series.

### Save

{py:func}`pypacs.save_metadata` writes metadata, or a report, to a JSON file and
creates its parent folder if needed.

Example: `examples/query_and_save_metadata.py`. Edit `QUERY_SETTINGS` and
`REPORT_FIELDS` at the top of the script. It saves the report to
`examples/out/metadata.json`.

:::{warning}
Query results contain patient data. Don't commit them, or share them outside
approved storage.
:::

## Retrieve series

{py:func}`pypacs.move_files` asks the PACS to send one series (DICOM C-MOVE) to the
**receiver**, which is the DICOM node listening under your calling AE title
(see [AE titles](configuration.md#ae-titles)).

1. **Run a receiver.** For example, with DCMTK's `storescp`, in the folder that
   should receive the files:

   ```bash
   storescp -v <port> -aet <CALLING_AE_TITLE> -tos 3 -dhl -ss dcm -tn
   ```

   Ports below 1024 need root. Use a higher port to run without `sudo`.

2. **Register the receiver in the PACS**: its AE title (the calling AE title),
   hostname/IP and port. In DCM4CHEE, for example: *AE Management* → *New AET*,
   fill these in, click *Echo* to check, then *Create*.

3. **Retrieve:**

   ```python
   pypacs.move_files("192.0.2.10", "4242", "<CALLED_AE_TITLE>", "<CALLING_AE_TITLE>",
                     {"StudyInstanceUID": "<StudyInstanceUID>",
                      "SeriesInstanceUID": "<SeriesInstanceUID>"})
   ```

   Both UIDs are required. Get them from a query.

Example: `examples/download_files.py`. Set `QUERY_SETTINGS` at the top of the script.
