# PACS background

A **PACS** (Picture Archiving and Communication System) stores medical images and
serves them over the DICOM network protocol. pypacs uses three DICOM services:

| Service | What it does | pypacs function | DCMTK tool |
|---|---|---|---|
| C-ECHO | Check that a DICOM node answers | `verify_connectivity` | `echoscu` |
| C-FIND | Query for patients, studies, series | `get_metadata` | `findscu` |
| C-MOVE | Ask a PACS to send images to a receiver | `move_files` | `movescu` |

Open-source PACS include [Orthanc](https://www.orthanc-server.com/),
[dcm4chee](https://www.dcm4che.org/) and, for testing, DCMTK's `dcmqrscp`.

## DCMTK tools for testing

[DCMTK](https://support.dcmtk.org/docs/index.html) (DICOM ToolKit) is a set of
libraries and command-line tools that implement the DICOM standard. Besides the
tools pypacs calls, a few are useful for setting up a test environment. None of
them needs `sudo` if you use a port above 1024.

### storescp: receive files

[`storescp`](https://support.dcmtk.org/docs/storescp.html) is a storage service
provider (SCP). It listens on a port and writes the DICOM files it receives to the
current folder, which makes it a simple **receiver** for retrieved series:

```bash
cd <folder for received files>
storescp -v <port> -aet <AE_TITLE>
```

### storescu: send files

[`storescu`](https://support.dcmtk.org/docs/storescu.html) is a storage service user
(SCU). It sends DICOM files to a DICOM node:

```bash
# send every file in a study folder
storescu -v <host> <port> -aec <CALLED_AE_TITLE> -aet <CALLING_AE_TITLE> --scan-directories <StudyFolder>

# send a single file
storescu -v <host> <port> -aec <CALLED_AE_TITLE> -aet <CALLING_AE_TITLE> <file.dcm>
```

### dcmqrscp: a minimal test PACS

[`dcmqrscp`](https://support.dcmtk.org/docs/dcmqrscp.html) is an image archive
that provides storage, query and retrieve, unlike `storescp`, which only stores.
It's enough to run pypacs against without a full PACS.

1. Start from the example config `resources/dcmqrscp_conf`. Set `NetworkTCPPort`,
   and the AE title and storage folder in `AETable`. Add each receiver you want to
   retrieve to under `HostTable`.
2. Start it:

   ```bash
   dcmqrscp -d -c resources/dcmqrscp_conf
   ```

3. Load a study into it with `storescu`. The AE titles must match the config:

   ```bash
   storescu -v <host> <port> -aec <CALLED_AE_TITLE> -aet <CALLING_AE_TITLE> --scan-directories <StudyFolder>
   ```
