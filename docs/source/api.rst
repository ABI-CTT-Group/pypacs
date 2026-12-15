======================
API and usage examples
======================

.. automodule:: pypacs

You can find the example scripts from the *examples/* folder. Each script takes the path of a PACS
config file (see ``resources/conf_template.json``), e.g. ``python examples/check_connectivity.py my_config.json``.

Make sure the PACS system you want to interact with is running before moving forward.

Check connectivity
------------------

Check your access to a PACS. If failed, check if the status of your PACS.

.. automethod:: pypacs::verify_connectivity

.. note::

   Usage example: see ``examples/check_connectivity.py``.

Query and save metadata
-----------------------

.. automethod:: pypacs::get_metadata

.. automethod:: pypacs::create_custom_report

.. automethod:: pypacs::save_metadata

.. note::

   Usage example:

   The example script ``examples/query_and_save_metadata.py`` shows you how to query by any DICOM tag and return extra tags. The metadata will be saved in ``<pypacs>/examples/out/metadata.json``
   Change the ``QUERY_SETTINGS`` variable at the top of the script to make your own query, and ``REPORT_FIELDS`` to choose the report fields.

   The same script also shows (commented out) how to filter the results further with ``filter_by_extra_conditions``, e.g. ``NumberOfSeriesRelatedInstances > 100``.

Download files
--------------

.. automethod:: pypacs::move_files

.. note::

   Usage example:

   With ``download_files.py``, you can download the images to a dicom node (a folder).
   Please update the ``QUERY_SETTINGS`` variable at the top of the script.
   This is a dictionary variable and you need to provide values for the keys ``StudyInstanceUID`` and ``SeriesInstanceUID``.

You can download the images to the mounted eResearch drive on either eResearch VM or on your local machine.


