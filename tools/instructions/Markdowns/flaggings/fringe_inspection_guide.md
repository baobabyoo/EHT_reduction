# Inspect science multi-band fringe solutions

Use the [review widget](../../../ancillary_py_codes/visflag_widget/README.md) on one science Fringe Jones table at a time. The long-interval table is `ff_mb_sci_l.t` and the short-interval table is `ff_mb_sci_s.t`. Both contain L and R solutions.

## Open the table

From the checkout root in the widget Python environment, set the observation directory and start the long-interval review:

```bash
app="$PWD/tools/ancillary_py_codes/visflag_widget/app.py"
cd data/rpicard/e26m17_rpicard_sandbox/e26m17-1-b3 || exit 1
python3 "$app" calibration_tables/ff_mb_sci_l.t --output inspection/fringe_long_review.py
```

After closing that session, open the short-interval table from the same shell:

```bash
python3 "$app" calibration_tables/ff_mb_sci_s.t --output inspection/fringe_short_review.py
```

Use a separate output file for each review. When CASA is installed elsewhere, supply its Python executable with `--casa-python`. The widget reads each input with CASA's read-only table interface.

## Read one antenna page

Use **Previous antenna**, **Next antenna** or the antenna menu. The left column shows L and the right column shows R. Every plotted point represents an individual table row at its stored UTC solution time. The date beneath the time is day/month/year. The field legend assigns a consistent color to each source across antennas, hands and quantities. Both supplied tables have solution rows only for M87.

| Panel | L input slot | R input slot | Display |
|---|---:|---:|---|
| SNR | 4 | 0 | Dimensionless phase-solution SNR from the separate SNR column |
| Delay rate | 6 | 2 | FPARAM in s/s multiplied by 10¹² to give ps/s |
| Delay | 5 | 1 | FPARAM in ns |
| Phase | 4 | 0 | FPARAM in radians converted to degrees and wrapped to [−180°, 180°) |

Slots are zero-based. Each panel omits nonfinite values and entries with the corresponding stored FLAG set. The two example tables have one solution channel. Their combined parallel-hand fits repeat the FPARAM values in both hands. Look for isolated excursions, sustained offsets or drops in SNR relative to neighboring times within the same scan and source. Separate widely spaced scans when interpreting changes.

## Pick and preview

- **Pick a point.** Click near a solution in any panel. For closely spaced integrations, choose **Zoom in time** and click two bounds, then switch back to **Pick a point**. **Full time axis** restores the observation span.
- **Select time region.** Click the two horizontal bounds in either order. The interval applies across all eight panels of the current antenna. It includes solution centers inside the bounds with at least one available plotted quantity. Selections accumulate until cleared, approved or discarded by changing antenna.
- **Check the scope.** Outlines mark pending rows wherever those rows have a plotted value. **Show after flagging** hides them. Review the pending row count and the literal CASA calls before approving. A selection covers **all eight parameter slots in both hands** of each selected row, including picks made on an SNR panel. SNR supplies evidence for a pick. The eventual CASA operation updates the FLAG column.
- **Approve and advance** writes commands and advances to the next antenna. **Skip and advance** discards the draft. Previously approved rows are hidden in subsequent previews. Keep the exported ASCII file and its review journal together.

Each generated manual call names the absolute loaded table path and restricts antenna, field, scan, SPW and UTC time. Within those groups, consecutive selected rows may share a call. An antenna serving as its own reference uses the CASA self-pair selector (for example, `AA&&&`). Time bounds include a 20 ms margin for CASA's fractional-second selection. The widget checks the resulting row set and rejects a selection if it cannot isolate it. Approval exports commands only. Verify revised commands against all FLAG cells on a fresh disposable copy before any application to a working table.
