# Extra tags are queried at series level only

A query sends extra tags, and the standard tags that Orthanc does not index
(`PatientAge`, `PerformedStationAETitle`, `AcquisitionProtocolName`,
`AcquisitionProtocolDescription`), only in the per-study SERIES-level C-FIND,
never in the STUDY-level one. Asking Orthanc for an unindexed tag at study level
makes it read one file per study, which can take long enough for the association
to be aborted. The cost is one SERIES-level C-FIND per study, and in the report,
patient and study fields missing from the study record are taken from the study's
first series. Setting `StudyOnly` opts out: the STUDY-level query is then sent as
pypx builds it.
