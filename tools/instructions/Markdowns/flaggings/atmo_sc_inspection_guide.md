# Inspect atmospheric phase self-calibration with visflag_widget

Open `calibration_tables/atmo_sc.t` to inspect the atmospheric phase correction fitted for each antenna. The widget reads the scalar CASA T Jones table and exports reviewed selections to a separate ASCII file.

## Open a review

Start at the checkout root in the [widget Python environment](../../../ancillary_py_codes/visflag_widget/README.md#install-elsewhere). Keep the same shell for these examples. If your CASA installation is elsewhere, add `--casa-python` followed by the path to its Python executable.

```bash
app="$PWD/tools/ancillary_py_codes/visflag_widget/app.py"
cd data/rpicard/e26m17_rpicard_sandbox/e26m17-1-b3 || exit 1
python3 "$app" calibration_tables/atmo_sc.t --output inspection/atmo_manual_review.py
```

For a proposed queue, substitute your proposal filename below. Use one literal CASA `flagdata(...)` call per line. Open each session separately.

```bash
python3 "$app" calibration_tables/atmo_sc.t \
  --commands inspection/atmo_proposed.py --output inspection/atmo_approved.py
```

To examine all antennas with the approved calls suggested on their matching pages, open the nonempty first-pass output in a second session. Review and approve the selections you want to keep.

```bash
python3 "$app" calibration_tables/atmo_sc.t --examine \
  --commands inspection/atmo_approved.py --output inspection/atmo_examined.py
```

## Read one antenna page

Use **Previous antenna**, **Next antenna** or the antenna menu during an all-antenna review. Both panels plot the argument of the complex gain (`CPARAM`) in degrees against the stored UTC solution time. Read the time above the date (DD/MM/YYYY). L appears on the left and R on the right. The supported table has one gain and one solution channel per row. Both hands share that gain, so their traces coincide. Flagged, zero and nonfinite gains have no plotted phase.

The legend maps source to color across antenna pages. The sandbox table has solutions for M87 only. Compare adjacent integrations within the same source and scan. Phase wraps at ±180°, so a change from +179° to −179° spans only 2°. Zoom in before interpreting a discontinuity or a cluster of points separated by a scan gap. The plotted phase is the fitted correction; a large correction alone does not establish a bad solution.

## Select, preview and export

1. For an isolated point, use **Zoom in time** and click the two time bounds if needed. Switch to **Pick a point** and click the solution in either panel. **Full time axis** restores the original span.
2. For an interval, choose **Select time region** and click its two time bounds. The widget adds all visible, usable solution centers within those bounds on the current antenna, including any other source or SPW in that interval. Successive picks accumulate. Each selected row represents one shared gain.
3. Inspect the outlined points, pending row count and **Proposed CASA commands**. Check the absolute `vis` path ends at the intended `calibration_tables/atmo_sc.t`. Check the antenna, field ID, scan, SPW and UTC time limits for every call. Toggle **Show after flagging** to see what remains in both panels. Use **Clear selection** to start the draft again.
4. **Approve and advance** saves the calls and moves on. **Skip and advance** discards the draft. Keep the ASCII output and its companion `.review.json` journal together to resume the session. Approval writes the review files. Applying the commands in CASA is a separate operation.

If checking an export on a disposable copy, open that copy as the widget input so the exported absolute paths point to it. Compare the full before/after `FLAG` arrays against the intended rows. Keep the original table read-only during inspection.
