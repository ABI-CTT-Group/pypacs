import asyncio
import os
import pypx
import json
from collections import OrderedDict

from pydicom.datadict import tag_for_keyword
from pypx.find import Find


#: Tags every query returns: pypx's default query tags (pypx/find.py Find.query).
STANDARD_TAGS = [
    'AccessionNumber', 'PatientID', 'PatientName',
    'PatientBirthDate', 'PatientAge', 'PatientSex',
    'StudyDate', 'StudyDescription', 'StudyInstanceUID',
    'Modality', 'ModalitiesInStudy', 'PerformedStationAETitle',
    'NumberOfPatientRelatedInstances', 'NumberOfPatientRelatedStudies',
    'NumberOfPatientRelatedSeries', 'NumberOfStudyRelatedInstances',
    'NumberOfStudyRelatedSeries', 'NumberOfSeriesRelatedInstances',
    'InstanceNumber', 'SeriesDate', 'SeriesDescription',
    'SeriesInstanceUID', 'ProtocolName',
    'AcquisitionProtocolDescription', 'AcquisitionProtocolName',
]

# Standard tags Orthanc does not index: asking for them at STUDY level makes
# it read a file per study, which can take long enough for the association
# to be aborted. They are queried at SERIES level instead.
_UNINDEXED_STUDY_TAGS = {
    'PatientAge', 'PerformedStationAETitle',
    'AcquisitionProtocolName', 'AcquisitionProtocolDescription',
}
#: Tags sent in the STUDY-level query: STANDARD_TAGS minus the tags Orthanc
#: does not index. All other tags are queried at SERIES level only.
STUDY_LEVEL_TAGS = [t for t in STANDARD_TAGS if t not in _UNINDEXED_STUDY_TAGS]


class _SeriesExtraTagsFind(Find):
    """pypx Find whose STUDY-level query sends only STUDY_LEVEL_TAGS.

    Extra tags (QueryReturnTags) and the unindexed standard tags are then
    queried only in the per-study SERIES-level query. With StudyOnly there is
    no SERIES pass, so the STUDY query is left as pypx builds it.
    """

    def query(self, opt={}):
        if opt.get("QueryRetrieveLevel") != "STUDY" or self.arg.get("StudyOnly"):
            return super().query(opt)
        tags = self.arg.get("QueryReturnTags")
        self.arg["QueryReturnTags"] = ",".join(STUDY_LEVEL_TAGS)
        try:
            return super().query(opt)
        finally:
            self.arg["QueryReturnTags"] = tags


def verify_connectivity(server_ip, server_port):
    """
    Check that the PACS answers a DICOM C-ECHO (runs DCMTK's echoscu)

    The echo uses pypx's default AE titles, not the caller's: a PACS that
    rejects unknown AE titles may fail this check.

    :param server_ip: IP address of the target PACS
    :type server_ip: string
    :param server_port: port number of the target PACS
    :type server_port: string

    :return: connectivity status, "success" or "error"
    :rtype: string
    """
    pacs_settings = {
        'executable': '/usr/bin/echoscu',
        'serverIP': str(server_ip),
        'serverPort': str(server_port)
    }
    output = pypx.echo(pacs_settings)
    print(output)
    return output['status']


def get_metadata(server_ip, server_port, aec, query_settings):

    """
    Query the PACS for metadata (DICOM C-FIND, runs DCMTK's findscu)

    :param server_ip: IP address of the target PACS
    :type server_ip: string
    :param server_port: port number of the target PACS
    :type server_port: string
    :param aec: the called AE title
    :type aec: string
    :param query_settings: query. 'aet' is the calling AE title (required).
        Any DICOM keyword is used as a filter and returned (e.g.
        {'Manufacturer': 'SIEMENS'}); 'QueryReturnTags' (comma separated) adds
        tags to return. Unless 'StudyOnly' is True, the STUDY-level query sends
        only STUDY_LEVEL_TAGS; all other tags are queried (and filtered) at
        SERIES level only.
    :type query_settings: dict

    :return: metadata: 'status' ("success" or "error"), 'data' (list of
        studies, each with a 'series' list; each tag is a dict with a 'value')
        and 'requested_tags' (the QueryReturnTags and filter tags)
    :rtype: dict
    """
    pacs_settings = {
        'executable': '/usr/bin/findscu',
        'serverIP': str(server_ip),
        'serverPort': str(server_port),
        'aec': aec
    }

    # Added pypx v3.12.6 expected defaults that are not auto-populated
    default_kwargs = {
        'StudyOnly': False,
        'QueryReturnTags': '',
        'AccessionNumber': '',
        'PatientID': '',
        'PatientName': '',
        'PatientSex': '',
        'StudyDate': '',
        'ModalitiesInStudy': '',
        'Modality': '',
        'PerformedStationAETitle': '',
        'StudyDescription': '',
        'SeriesDescription': '',
        'SeriesInstanceUID': '',
        'StudyInstanceUID': '',
        'ProtocolName': '',
        'AcquisitionProtocolName': '',
        'AcquisitionProtocolDescription': '',
        'withFeedBack': False,
        'then': '',
        'thenArgs': '',
        'intraSeriesRetrieveDelay': '0',
        'move': False,
        'json': False,
        'verbosity': 1
    }

    output_settings = {
        'printReport': 'json',
        'colorize': 'dark'
    }

    # Extra tags: those listed in QueryReturnTags, plus any DICOM keyword used
    # as a filter in query_settings (e.g. 'Manufacturer': 'SIEMENS'), so a
    # filter tag does not have to be listed twice.
    return_tags = [t.strip() for t in query_settings.get('QueryReturnTags', '').split(',')
                   if t.strip()]
    filter_tags = [k for k in query_settings
                   if k != 'QueryRetrieveLevel' and tag_for_keyword(k) is not None]
    extra_tags = [t for t in dict.fromkeys(return_tags + filter_tags)
                  if t not in STANDARD_TAGS]

    # Extra tags are merged with the standard tags so that essential tags
    # (e.g. StudyInstanceUID) are never dropped. Unless StudyOnly is set, they
    # are sent only in the SERIES-level query (see _SeriesExtraTagsFind).
    if return_tags or extra_tags:
        query_settings = {**query_settings,
                          'QueryReturnTags': ','.join(STANDARD_TAGS + extra_tags)}

    opt = {**default_kwargs, **pacs_settings, **query_settings, **output_settings}
    metadata = asyncio.run(_SeriesExtraTagsFind(opt).run(opt))
    # Tags the caller asked for; create_custom_report adds them to its
    # default fields.
    metadata['requested_tags'] = list(dict.fromkeys(return_tags + filter_tags))

    return metadata


def save_metadata(metadata, save_path):
    """
    Write metadata (or a report) to a JSON file

    :param metadata: metadata or report
    :type metadata: dict
    :param save_path: path to the target file. Its parent folder is created if
        it does not exist (one level only), so the path must include a folder.
    :type save_path: string
    """
    dir_path = os.path.dirname(save_path)
    if not os.path.exists(dir_path):
        os.mkdir(dir_path)

    with open(save_path, "w") as write_file:
        json.dump(metadata, write_file, indent=4)


def move_files(server_ip, server_port, aec, aet, query_settings):
    """
    Retrieve a series (DICOM C-MOVE, runs DCMTK's movescu) to the receiver

    The PACS sends the series to the AE title ``aet``: a receiver must be
    listening under that AE title and be registered in the PACS.

    :param server_ip: IP address of the target PACS
    :type server_ip: string
    :param server_port: port number of the target PACS
    :type server_port: string
    :param aec: the called AE title (the PACS)
    :type aec: string
    :param aet: the calling AE title, also the move destination (the receiver)
    :type aet: string
    :param query_settings: the series to retrieve: 'StudyInstanceUID' and
        'SeriesInstanceUID' are both required
    :type query_settings: dict
    """
    pacs_settings = {
        'executable': '/usr/bin/movescu',
        'serverIP': str(server_ip),
        'serverPort': str(server_port),
        'aec': str(aec),
        'aet': str(aet)
    }

    opt = {**pacs_settings, **query_settings}
    output = pypx.move(opt)
    print(output)


def get_total_num_of_slices(metadata):
    """
    Calculate the total number of slices

    :param metadata: metadata
    :type metadata: dict
    :return: sum of NumberOfSeriesRelatedInstances over all series
    :rtype: int
    """
    num_of_slices = 0
    studies = metadata['data']
    for study in studies:
        series = study['series']
        for s in series:
            num_of_slices = num_of_slices + int(s['NumberOfSeriesRelatedInstances']['value'])
    return num_of_slices


def filter_by_extra_conditions(metadata, extra_query):
    """
    Filter metadata by extra conditions, after the query

    Series that fail a condition are removed, then studies left with no
    series. Only the tag NumberOfSeriesRelatedInstances is supported; other
    tags are ignored.

    :param metadata: metadata
    :type metadata: dict
    :param extra_query: conditions, e.g.
        [{'tag': 'NumberOfSeriesRelatedInstances', 'operator': '>', 'value': 100}].
        Operators: '>', '>=', '==', '<', '<=', '!='.
    :type extra_query: list

    :return: the filtered metadata (also modified in place)
    :rtype: dict
    """
    studies = metadata['data']

    for item in extra_query:
        tag = item.get('tag')
        operator = item.get('operator')
        value = item.get('value')

        if tag == "NumberOfSeriesRelatedInstances":
            for study_idx, study in enumerate(studies):
                if "series" in study:
                    if operator == ">":
                        series = [s for s in study["series"] if int(s[tag]["value"]) > value]
                    elif operator == ">=":
                        series = [s for s in study["series"] if int(s[tag]["value"]) >= value]
                    elif operator == "==":
                        series = [s for s in study["series"] if int(s[tag]["value"]) == value]
                    elif operator == "<":
                        series = [s for s in study["series"] if int(s[tag]["value"]) < value]
                    elif operator == "<=":
                        series = [s for s in study["series"] if int(s[tag]["value"]) <= value]
                    elif operator == "!=":
                        series = [s for s in study["series"] if int(s[tag]["value"]) != value]
                    else:
                        series = study["series"]
                    study["series"] = series
                    studies[study_idx] = study
            # delete studies if length of series == 0
            studies = [study for study in studies if len(study["series"]) > 0]
            metadata['data'] = studies
    return metadata


def create_custom_report(metadata, fields=None, custom_fields=None):
    """
    Create a report from metadata: patient -> study -> series, tag values only

    :param metadata: metadata
    :type metadata: dict
    :param fields: fields for different query levels (patient, study or series)
    :type fields: dict
    :param custom_fields: currently unused. Intended for fields not provided by
        the metadata directly, which would need to be calculated or queried
        separately.
    :type custom_fields: list

    With the default fields, the tags the query asked for (QueryReturnTags
    and filter tags, recorded by get_metadata in metadata['requested_tags'])
    are added to the series fields unless the report already includes them.

    :return: report, keyed by PatientID, then StudyInstanceUID, then
        SeriesInstanceUID
    :rtype: OrderedDict
    """
    # TODO. the fields in the report are customisable by providing/modifying the variable "fields"
    if fields is None:
        fields = {
            "patient":
                ["PatientName", "PatientID", "PatientBirthDate", "PatientAge", "PatientSex"],
            "study":
                ["StudyInstanceUID", "StudyDate", "ModalitiesInStudy", "StudyDescription"],
            "series":
                ["SeriesDate", "Modality", "SeriesDescription", "SeriesInstanceUID", "NumberOfSeriesRelatedInstances"]
        }
        default_tags = [t for level in fields.values() for t in level]
        fields["series"] += [t for t in metadata.get("requested_tags", [])
                             if t not in default_tags]

    report = OrderedDict()

    studies = metadata['data']
    for study in studies:
        # get patient id
        patient_id = study["PatientID"]["value"]
        if not (patient_id in report):
            report[patient_id] = OrderedDict()
            report[patient_id]["study"] = OrderedDict()

        # get study id
        study_id = study["StudyInstanceUID"]["value"]
        if not (patient_id in report[patient_id]["study"]):
            report[patient_id]["study"][study_id] = OrderedDict()

        for key in study:
            # get patient info
            if key in fields["patient"]:
                report[patient_id][key] = study[key]["value"]
            # get study info
            if key in fields["study"]:
                report[patient_id]["study"][study_id][key] = study[key]["value"]

        # Extra tags are only queried at SERIES level, so patient/study fields
        # missing from the study record are taken from its first series.
        if study.get("series"):
            first_series = study["series"][0]
            for key in fields["patient"]:
                if key not in study and key in first_series:
                    report[patient_id][key] = first_series[key]["value"]
            for key in fields["study"]:
                if key not in study and key in first_series:
                    report[patient_id]["study"][study_id][key] = first_series[key]["value"]

        if "series" in study:
            report[patient_id]["study"][study_id]["series"] = OrderedDict()
            for series in study["series"]:
                # get series id
                series_id = series["SeriesInstanceUID"]["value"]
                if not (series_id in report[patient_id]["study"][study_id]["series"]):
                    report[patient_id]["study"][study_id]["series"][series_id] = OrderedDict()

                for key_in_series in series:
                    # get series info
                    if key_in_series in fields["series"]:
                        report[patient_id]["study"][study_id]["series"][series_id][key_in_series] = \
                            series[key_in_series]["value"]

    # reorder
    for patient_id in report:
        report[patient_id].move_to_end("study")

    return report
