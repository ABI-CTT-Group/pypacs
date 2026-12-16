# Configuration

The example scripts read the PACS connection settings from a JSON file. Copy
`resources/conf_template.json` and fill it in:

```json
{
  "server_ip": "192.0.2.10",
  "server_port": "4242",
  "aec": "<CALLED_AE_TITLE>",
  "aet": "<CALLING_AE_TITLE>"
}
```

| Key | Meaning |
|---|---|
| `server_ip` | IP address or hostname of the PACS |
| `server_port` | DICOM port of the PACS |
| `aec` | **Called AE title**: the AE title of the PACS |
| `aet` | **Calling AE title**: the AE title pypacs presents to the PACS. Also the move destination when retrieving (see below) |

Set `aet` before you query or retrieve. The template's `null` is only a placeholder,
and pypx can't build the DICOM command without a calling AE title.

## AE titles

Every DICOM application on the network is identified by an **AE title**
(Application Entity title). Each request involves two of them:

- The **called AE title** (`aec`) names the PACS you are talking to.
- The **calling AE title** (`aet`) names you. Many PACS only answer AE titles they
  have been told about, so it usually has to be registered in the PACS.

When you **retrieve** a series, the PACS does not send the files back over the same
connection. It opens a new connection to the **move destination** and sends them
there. pypacs uses the calling AE title as the move destination, so:

1. A **receiver** (e.g. DCMTK's `storescp`) must be listening under the calling AE title.
2. The PACS must know that AE title's hostname/IP and port.

[Usage › Retrieve series](usage.md#retrieve-series) walks through both steps.

:::{note}
`verify_connectivity` does not use the config's AE titles. It sends a C-ECHO with
pypx's default AE titles (`CHRIS-AET` calling `CHRIS-AEC`). A PACS that rejects
unknown AE titles can therefore fail the connectivity check even when queries with
your own AE title work.
:::
