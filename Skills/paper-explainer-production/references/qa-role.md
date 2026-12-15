# Paper explainer QA

The only required input is a finished video. Write qa.md and verdict.json in the assigned review folder. Preserve the video. Use the shared brief and any neutral sources supplied by the coordinator. Compare the video SHA-256 to the assigned digest before inspection.

## Inspect the whole export

1. Resolve the package root from the coordinator’s assignment. Use Python 3, NumPy, Pillow, ffprobe and FFmpeg with loudnorm. Run the command below. Supply a fresh temporary sheets directory and a fresh working report. On a rerun, keep previously annotated findings until the replacement is complete.
   ```sh
   python3 "$SKILL/scripts/audit.py" "$VIDEO" --report "$WORK/scan.md" --sheets "$WORK/all-frames"
   ```
2. Read the draft, including coverage, decode errors and track selection. The scanner measures every presentation frame of the primary video and the complete duration of each audio program. It preserves variable-frame-rate timing. The draft groups runs of similar frames and highlights single-frame interruptions, quiet passages, long display intervals and delivery measurements. An interval on a whole-program measurement gives its scope. Avoid locating a peak at the interval start without measuring its actual position.
3. Inspect **all sheets**, sequentially, and play the complete export with sound. Maintain a coverage ledger of contiguous reviewed intervals. For long videos work in consecutive batches. Sheets show every frame in presentation order. Their thumbnails are an index; use native-resolution crops or full frames for small text, cursor placement and single-frame defects. To extract any inclusive range:
   ```sh
   python3 "$SKILL/scripts/inspect_frames.py" "$VIDEO" 120 125 "$WORK/detail-120"
   ```
   Inspect the frames before, during and after each suspected mistake. Check every cut, caption change, active-control change, zoom start/settle and sound accent. A frame-level decoder inspection does not establish that every word or pixel was visually legible. Record which semantic passes actually occurred.
4. Use [the editorial criteria](editorial-review.md) for the hook, body, CTA, captions, motion and mix. At each confirmed defect identify the **earliest affected frame and the first restored frame**. Verify sound issues by listening in context. If playback or audio perception is unavailable, complete the measurable work, mark the affected review partial, and identify outstanding intervals. Never claim to have listened from a meter reading.
5. Write the final report in the format below. Resolve machine candidates individually or group identical intentional holds with their timestamps. Keep unconfirmed cues separate. Preserve frame accuracy when a scene is dark or the timing is variable. Do not manufacture a required minimum number of findings.

## Markdown report

- **Verdict and coverage.** Use *Needs edits*, *Pass* or *Partial review*. Include file name, duration, frame count analyzed/expected, reviewed intervals for motion and listening, and which audio programs were reviewed. If defects coexist with a coverage gap, say both. *Pass* requires complete applicable review with no outstanding release-blocking findings.
- **Priority fixes.** Lead with up to three edits that most affect comprehension or technical delivery. Link them to finding IDs.
- **Chronological edit list.** Columns: ID, start–end (HH:MM:SS.mmm), frame range (zero-based, inclusive), severity, category, observed evidence/viewer impact, and exact fix. Use Critical for undecodable/unusable output, Major for wrong or missing teaching information or obscured speech, Minor for distracting polish. An aesthetic option belongs under suggestions. For audio-only issues use their measured time precision and “audio” in the frame column.
- **Checks and uncertainties.** Mark each relevant area reviewed, issue found, inapplicable or unverified. Include only useful measurements and remaining follow-ups. State whether freeze/black/silence candidates were intentional, with representative times and ranges. Leave a clean report when no confirmed mistakes are present. Omit temporary contact sheets from delivery unless requested.

## JSON verdict

Hash the video you reviewed and the final Markdown report. Use this structure with actual values.

```json
{
  "candidate_sha256": "<SHA-256 of the frozen candidate>",
  "report_sha256": "<SHA-256 of qa.md>",
  "verdict": "needs_edits",
  "coverage": { "video": "complete", "audio": "complete", "editorial": "complete" },
  "findings": [
    {
      "id": "Q01",
      "start_sec": 12.4,
      "end_sec": 12.433,
      "severity": "major",
      "blocking": true,
      "evidence": "One black frame interrupts the export menu.",
      "fix": "Remove the black frame and verify the surrounding cut."
    }
  ]
}
```

Use verdict pass, needs_edits or partial. Coverage values are complete or partial. Use audio not_applicable only for verified intentionally silent delivery. A pass requires complete applicable coverage and zero blockers. Severity is critical, major or minor. Set critical findings as blocking. Times are seconds on the reviewed artifact. The finding above is illustrative. Return both report paths to the coordinator.
