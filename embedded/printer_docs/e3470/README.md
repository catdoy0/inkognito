# Canon PIXMA E3470 (CUPS `E3400 series`)

CUPS exposes this printer through the Canon E3400 series IPP Everywhere queue.

## Observed setup

- Queue: `Canon_E3400_series_`
- Device URI:
  `ipp://Canon%20E3400%20series%20(USB)._ipp._tcp.local/`
- Connection: USB through `ipp-usb`
- Driver: `E3400 series - IPP Everywhere`

Relevant `lpoptions -p Canon_E3400_series_ -l` options:

```text
PageSize/Media Size: 3.5x5 3.5x5.Borderless 4x6 4x6.Borderless 5x5 5x5.Borderless 5x7 5x7.Borderless *A4 A5 B5 Legal Letter Custom.WIDTHxHEIGHT
ColorModel/Output Mode: *RGB Gray
cupsPrintQuality/cupsPrintQuality: Draft *Normal High
```

## Kiosk option mapping

The kiosk loads these mappings from `options.json` in this directory:

- Always send `fit-to-page=true`
- `color_mode=COLOR` -> `ColorModel=RGB`
- `color_mode=BLACK_AND_WHITE` -> `ColorModel=Gray`
- `cupsPrintQuality=Normal`
- `copies` is sent from each manifest file entry

The manifest `paper_size` is ignored and no `PageSize` option is sent. Printing
always uses the printer queue's loaded/default paper (currently A4) and scales
the document to fit. Sending `PageSize=Custom.8.5x11in` while A4 paper is loaded
caused the printer to stop the job with `other-error` / `processing-stopped`.

## Observed job 7 (CUPS test page)

```text
job-state = 9 (completed)
job-state-reasons = job-completed-successfully
job-state-message = Unable to detect print-quality, using 'normal'!
```

The `print-quality` message did not block printing; the job completed.

## Observed job 9 (printer stopped on custom Letter size)

Sending `PageSize=Custom.8.5x11in` while A4 paper was loaded left the printer
stopped and the CUPS job stuck in `processing` with zero sheets printed. CUPS
still exposed the generic IPP error attributes without any Canon-specific
driver:

```text
job-state = 5 (processing)
job-printer-state-reasons = marker-supply-low-warning, other-error
job-printer-state-message = Unable to add document to print job.
job-media-sheets-completed = 0
```

After pressing OK on the printer, CUPS reported the job as `COMPLETED` with
`0` sheets and the same `Unable to add document to print job.` message. The
kiosk now treats fatal CUPS/IPP reasons, stopped jobs, zero-sheet completions,
and timeouts as failures, cancels stuck jobs, reports `FAILED`, and transitions
to `State.ERROR`.
