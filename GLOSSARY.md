# pypacs

Python access to a PACS: check connectivity, query metadata, and retrieve series.

## Network

**PACS**:
The image archive pypacs queries and retrieves from (e.g. DCM4CHEE, Orthanc).
_Avoid_: server, sender

**Called AE title**:
The AE title of the PACS.
_Avoid_: AEC, server AET

**Calling AE title**:
The AE title pypacs presents to the PACS; also the move destination when retrieving.
_Avoid_: AET, local AE, my AE

**Receiver**:
The DICOM node that listens under the calling AE title and stores retrieved files.
_Avoid_: download folder, DICOM node, local PACS

**Connectivity check**:
A DICOM C-ECHO to the PACS.
_Avoid_: ping

## Query

**Query level**:
The DICOM level (patient, study, series) at which a tag is matched and returned.

**Filter tag**:
A DICOM keyword given a value in a query; the PACS matches on it and returns it.
_Avoid_: condition, criteria

**Standard tags**:
The fixed set of tags every query returns.

**Extra tags**:
Tags returned beyond the standard tags; matched only at series level.

**Requested tags**:
The tags a caller names in a query, both return tags and filter tags.

**Extra condition**:
A filter pypacs applies to metadata after the query, rather than one the PACS applies.
_Avoid_: filter (unqualified), extra query

## Results and retrieval

**Metadata**:
The raw result of a query: studies, each with their series.
_Avoid_: query result, report

**Report**:
The patient → study → series summary built from metadata.
_Avoid_: metadata

**Retrieve**:
Ask the PACS to send a series to the receiver (DICOM C-MOVE).
_Avoid_: download, move files
