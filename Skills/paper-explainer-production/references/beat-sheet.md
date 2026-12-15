# Beat-sheet contract

Read the runnable source in scripts/director.py, visuals.py, sound.py and qa.py alongside the templates. All source times and event offsets are seconds, and output runs at 30 fps. The editor authors the sheet after reviewing the original. No project-specific path belongs inside this package.

```json
{
  "inventory": "intake/inventory.json",
  "beats": [
    {"section":"hook","source":"screen1","in":42,"out":45,"why":"The exported page is already visible.","label":"Exported page"},
    {"section":"body","source":"screen1","in":15,"out":20,"why":"The export menu opens and PDF becomes selected.","label":"Select PDF","position":"top-left","start_view":[0.5,0.5,1],"end_view":[0.68,0.48,1.26],"events":[{"at":1.23,"kind":"click","native":true,"evidence":"The click is audible as the menu opens."}]},
    {"section":"cta","source":"screen1","in":43,"out":47,"why":"The page is visible and the viewer can repeat the export.","cta":"Try exporting your own page"}
  ]
}
```

Use inventory to inherit input paths and transcripts. Alternatively supply `sources` as an object mapping IDs to paths relative to board.json. Beat source/in/out form the primary visual. Optional `crop:[x,y,w,h]` selects a normalized source rectangle before fitting. Use the same four fields on `other` for a paired layout, inset, or montage. Add `left_label/right_label` to distinguish comparison panels. Use a crop on portrait proof embedded in a screen player. Ensure redactable material is excluded throughout each selected window; use a locally redacted source as input when needed.

A beat defaults to its own native audio. Set `audio:null` for silence or supply `audio:{"source":"voice1","in":2.1,"out":5.7}` to replace it. Narration sets the beat's duration. Picture timestamps are scaled to fill that duration. Keep native tutorial motion close to real time. Split unusually different source/voice lengths around the matching action. External VO replaces the native track of that beat; do not mark a native effect audible if you replaced it. Quantization is nearest frame per beat. Place pauses at natural phrase boundaries. Preserve breaths that carry phrasing.

`captions` is none, paper, upper or lower. If omitted, none. For a spoken beat, timings come from the inventory for its designated audio window. To override use `words:[{"at":0.20,"end":0.57,"text":"export"}]`; times are relative to the output beat. Keep word spans ordered and nonoverlapping. Paper fills the screen during each word; reserve for standalone spoken bridges. Screen-only footage should use visible labels, not synthetic word timings.

`start_view/end_view` are [centerX,centerY,zoom] in normalized *fitted 16:9 canvas* space. Valid normalized centers are 0–1 and zoom is 1–1.9. Camera works on plain screen, camera and pill shots. Other templates place the original source in dedicated regions. Position (top-left, top-right, bottom-left or bottom-right) selects a pill or inset corner. `metric`, `label`, `resource`, `question` and `cta` contain exact, brief, source-backed copy. Keep copy to one readable line; break up long ideas into separate beats. Put a real offer or next action in every CTA. Full mode requires ordered hook/body/CTA. The two partial modes accept either a full board or just their section.

`events` specifies an output-relative time, action kind, evidence, optional exact `asset` and optional `native:true`; see sound-direction.md. A source action at t maps to (t−sourceIn) × outputDuration / visualWindowDuration. Account for montage split or inset timings. Event placement rounds to the nearest output frame. Use only supported field names. Read the generated decisions and cue ledger during review.

For a silent walkthrough, set instruction to the short imperative the viewer needs on each body beat, such as “Choose PDF in the export menu.” It renders regardless of the chosen body template. Keep the lower margin clear.
