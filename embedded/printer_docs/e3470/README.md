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

- Manifest `paper_size.width_in` / `height_in` -> `PageSize=Custom.{width}x{height}in`
- Always send `fit-to-page=true`
- `color_mode=COLOR` -> `ColorModel=RGB`
- `color_mode=BLACK_AND_WHITE` -> `ColorModel=Gray`
- `cupsPrintQuality=Normal`
- `copies` is sent from each manifest file entry

Paper size is not preflighted or rejected when the physically loaded paper differs
from the requested paper size. CUPS receives the requested width/height and
`fit-to-page`, and the printer/driver handles the rest. If width/height is
missing or invalid, the kiosk omits `PageSize` and still prints with the queue
default and `fit-to-page`.

## Observed job 7 (CUPS test page)

```text
job-state = 9 (completed)
job-state-reasons = job-completed-successfully
job-state-message = Unable to detect print-quality, using 'normal'!
```

The `print-quality` message did not block printing; the job completed.
