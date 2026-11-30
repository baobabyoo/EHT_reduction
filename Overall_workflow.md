# EHT reduction workflow

## 1. PolConvert

1. **Processing.** Run PolConvert with the default parameters to convert the polarization basis of the correlated data.
2. **Preliminary assessment.** Use Codex to inspect the PolConvert products and prepare an initial report.
3. **Human validation.** Review the conversion results and the actions proposed by Codex. If the results need correction, troubleshoot, rerun PolConvert, and review the updated products. Once accepted, use Codex to document resolved issues and remaining limitations in `<track-band>_polconvert_report.pdf` (for example, `e26m17-b3_polconvert_report.pdf`). Proceed to rPICARD.

## 2. rPICARD

1. **Delay and complex passband calibration.** Run rPICARD until (including) the step to create single-band delay and complex passband calibration table.
2. **Assessment of delay and complex passband calibration table (Codex assisted).** 
     - Use Codex to prepare an initial PDF report for the delay table, complex passband tables. For flag proposals, Codex will follow [Codex delay and passband inspection](tools/instructions/Markdowns/flaggings/delaypassbandflag_guide.md#step-1-codex-flagging) for calibration-table entries. See if Codex was triggered to recommend re-running rPICARD, and if so, what was the reason for trigger.
     - Inspect Codex's flagging to the delay and passband tables. Approve/reject Codex's flagging and ingest the flaggings of a human analyzer using the visflag_widget tool.
     - Re-run rPICARD if neccessary, and perform another Codex assisted preliminary assessment after re-running. Otherwise, proceed to inspect and flag complex visibilities.
3. **Preliminary visibility flagging (Codex assisted).** Use Codex to prepare an initial report for the complex visibilities of the target source. Codex will follow [Codex visibility inspection](tools/instructions/Markdowns/flaggings/visflag_guide.md#step-1-codex-flagging) for the target visibilities. See if Codex was triggered to recommend re-running rPICARD, and if so, what was the reason for trigger.
4. **Human validation of visibility flagging.** 
   - **If calibration needs correction**, after incorporating the necessary flags, make necessary edits to the data calibration scripts, and then loop back to Step 2.1 to re-run rPICARD until (including) the step to create single-band delay and complex passband calibration table.
   - **Before further calibrations**, follow the [two-pass visibility flag review](tools/instructions/Markdowns/flaggings/visflag_guide.md#step-2-human-flagging). First review the proposed ASCII flag commands in the widget. Then open the approved list with `--examine` to inspect all available data and export the final selections. Widget approval writes commands to a file. If flags are needed, verify their scan and SPW/channel selections against the intended measurement set (MS), apply the agreed commands, and check the affected data before and after flagging. If no additional flags are needed, record that decision. Rerun rPICARD if the flags can improve the quality of data calibration.
4. **Run remaining calibration steps.** Run rPICARD, from the step immediately after the creation of single-band delay and complex passband calibration table to (including) the last step.
5. **Human assessment of fringe-fitting solutions.** Use Codex to prepare an initial report on the long-interval (`ff_mb_sci_l.t`) and short-interval (`ff_mb_sci_s.t`) science fringe solutions, following the [fringe inspection guide](tools/instructions/Markdowns/flaggings/fringe_inspection_guide.md). See if Codex was triggered to recommend re-running rPICARD, and if so, what was the reason for trigger. If a human analyzer decide to re-run rPICARD, then loop back to Step 4. Otherwise, use the visflag_widget to review the Codex-proposed ASCII flag commands for these two table, and ingest additional flags proposed by the human analyzer.
6. **Human assessment of atmospheric phase self-calibration solutions.** Use Codex to prepare an initial report for `atmo_sc.t` using the [atmospheric phase inspection guide](tools/instructions/Markdowns/flaggings/atmo_sc_inspection_guide.md). See if Codex was triggered to recommend re-running rPICARD, and if so, what was the reason for trigger. If a human analyzer decide to re-run rPICARD, then loop back to Step 4. Otherwise, use the visflag_widget to review the Codex-proposed ASCII flag commands for the atmospheric phase self-calibration table, and ingest additional flags proposed by the human analyzer.
7. **Final visibility flagging (optional).** A human analyzer can do this as needed, potentially, with some assistant of Codex.
8. **Before imaging**, use Codex to summarize resolved issues and remaining limitations in `<track-band>_rpicard_report.pdf` (for example, `e26m17-b3_rpicard_report.pdf`). Identify the final flag list, whether its selections were applied and verified, and the exact dataset passed to imaging.

## 3. Imaging

1. **Perform imaging** using the dataset identified in the rPICARD report.
2. **Human validation.** Review the image and residuals for the intended science goal. If the evidence points to weighting or deconvolution, adjust the imaging settings and repeat imaging. If it points to a calibration or polarization-conversion problem, return to the relevant earlier stage and review its updated products. Once the human analyzer accepts the image, proceed to the final QA report.

## 4. Final report

With Codex's assistance, produce `<track-band>_QAfinal.pdf`. Summarize the main findings and remaining limitations from the PolConvert and rPICARD reports. Include the accepted image and identify its input dataset, restoring beam (major axis, minor axis, and position angle), and residual RMS with units.
