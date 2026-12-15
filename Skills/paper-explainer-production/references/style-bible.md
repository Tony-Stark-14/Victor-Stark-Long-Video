# Measured reference style bible

Four original tutorials, their four supplied hook extracts, full reference transcripts, cut maps, sampled frames and mixed audio were examined. Time is relative to each original. R1 and R3 are different stickman tutorials; R2 is the portrait quiz tutorial; R4 is the horror tutorial.

## Measured pacing and mix

| Reference | Hook extract | Opening 15 s mean block | Entire hook mean block | Remaining body mean block | Transient candidates per 10 s, opening / body | Full mix LUFS-I / dBTP |
|---|---:|---:|---:|---:|---:|---:|
| R1 | 126.6 s | 2.14 s | 4.37 s | 20.35 s | 7.7 / 2.9 | -9.6 / +1.9 |
| R2 | 193.3 s | 5.00 s | 4.83 s | 13.89 s | 5.0 / 2.2 | -10.0 / +2.2 |
| R3 | 123.1 s | 3.00 s | 5.35 s | 18.83 s | 5.0 / 1.4 | -9.6 / +2.2 |
| R4 | 74.7 s | 3.00 s | 5.33 s | 14.67 s | 5.0 / 2.9 | -9.7 / +2.1 |

The hook boundary is the supplied extract length. The body column includes the ending. These are mean lengths between substantial frame changes in the original 30 fps files. FFmpeg scene threshold 0.30 at 240 px width, grouping adjacent detections within 0.40 s and dropping detections within 0.25 s of each boundary. A moving screen can trigger several detections. A new word or a changing portrait can leave the overall composition intact. Use these values to judge the difference in pace. Let narration decide the cut.

The sound-density estimates use rea-video on the first 30 s and three 30 s body samples from each original audio track. Speech consonants and music can trigger the detector. The exact number of editorial SFX and original ducking depth cannot be recovered reliably from a mixed export. Exact original fonts and easing curves are also unverified.

## Reference differences

**R1.** A suited stickman gives way to a burgundy earnings card at 2.50 s. Cream word cards arrive at 5.97 s, a reaction at 8.07 s and channel thumbnails at 11.27 s. The dollar range belongs to this reference alone. At 187.72 s the dark chat holds steady. At 498.93 s a blue cursor points into a menu. At 561.17 s the portrait sits above a real timeline. The product stays centered in the closing preview. White and coral amounts, then outlined italic white words. White icon and coral stroke on wine-red proof cards.

**R2.** The channel grid arrives before 0.5 s. At 1.80 s the account header fills more of the frame. At 12.40 s two tall examples replace it, with countdown circles inside both. At 416.71 s the prompt is legible against dark UI. Finished portrait quiz cards alternate with Flow media and timeline views at 624.65, 763.13 and 901.70 s. The closing prompt resource precedes a comment card. A thin red annotation isolates the account name. Paired paper thumbnails share a baseline and equal widths. Yellow answer strips belong to the example clip.

**R3.** Two red-bordered tall samples and tiny channel labels appear at 0.5 s. At 3.80 s the channel replaces them. The crop moves into the header, then into the red-circled thumbnail evidence. At 10.90 s a single portrait takes over. At 157.31 s a real prompt document fills the screen. At 313.61 s the Flow settings control is isolated. At 352.69 s the generated portrait sits on cream. Timeline and prompt document return near the close. Small white source chips flank the paired samples. A hard red outline identifies the proof. Text inside a sample stays inside its portrait.

**R4.** One centered word opens the clip. The horror result appears at 0.90 s. At 7.77 s a charcoal card introduces the benefit. A red emphasis strip and compact red button appear before the cream captions return at 11.27 s. At 164.66 and 246.48 s narrow red rectangles isolate the selected lines of text. At 410.14 s words accompany dark Flow UI. The middle includes a separate gym-ad example. The original horror result returns at 1521.43 s. Strong contrast between warm paper, charcoal and a red accent. Tall samples sit between uninterrupted cream margins.

## Layout, type and motion

- Centered caption cards use bold italic uppercase sans serif, white fill and dark outline. The measured ink boxes in R1 at 6 and 7 s, R2 at 51.3 s, R3 at 20.1 s and R4 at 13 s are about 70–86 px high on a 1080 canvas. Their centers lie near x=960, y=544. Arial Bold Italic with a 5–7 px dark outline is a local approximation. Judge ink height on the rendered frame.
- On R4’s plain card at 11.5–14.27 s, visible word changes are roughly 0.10–0.53 s apart. R1 replaces “CREATING”, “SIMPLE”, “STICKMAN” and “ANIMATIONS” across 6–8 s. Sync short cards to spoken words. R2 holds channel evidence for seconds without large overlaid words. Give important controls this space.
- A 9:16 image fitted to the height of a 1920 × 1080 canvas occupies about 608 px of width. R3 and R4 use this central portrait composition. R3 also pairs two samples with a narrow gap. Use a verified player crop to isolate a portrait result on a cream field.
- Samples of the cream field range from RGB 208–219, 202–209, 166–178 in the measured reference regions. Outer edges darken substantially. R1 introduces deep burgundy and coral in the earnings card. R4 uses charcoal and a red strip for a selected phrase. Keep a bright accent for a single meaning at a time.
- R2 magnifies channel evidence by about 1.48× from 1 to 3 s and reduces it by 0.68× from 8 to 11.7 s. R3 pushes about 1.88× from 4.3 to 6.5 s. Body examples include R2 417→419 s at 1.18× and R3 313→315 s at 1.71×. R1 377→379 s and R4 163→165 s hold near 1.00×. These are local feature-scale ratios, measured from matching screen details. Anchor to the selected control before moving the crop.
- Preserve the contrast between proof labels and native UI. R3 uses a red circle on a metric and R4 a thin rectangle around the selected line. Use compact step labels in empty space. Restore context when the cursor changes tools.

## Endings and limits of inference

R1 shows a resource card around 1143 s and returns to the portrait story by 1169 s. R2 already shows closing word cards near 1276 s and plays the quiz itself around 1302–1315 s. R3 returns to its source document around 702 s and closes with the character result around 729–742 s. R4 shows a link callout around 1515 s, replays the horror result around 1541 s and closes with a subscribe strip around 1554 s. A CTA can precede a final result. Place the invitation where the narration makes it relevant.

The full-length study sampled opening, middle, late-body and ending frames in every original and analyzed spectral changes across the complete mixed audio. Detected visual boundaries at the documented threshold numbered 102, 137, 64 and 119 across approximately 19:45, 21:58, 12:24 and 25:57 respectively. Full-mix transients include narration and embedded media. The original mixes exceed 0 dBTP. Use the delivery target in sound-direction.md.

## Transfer to new footage

Borrow the order in which information becomes legible: outcome, credible evidence, reproducible action, confirmation, one invitation. Do not transfer reference channel names, earnings claims, example copy, logos or footage. Use the user's actual result. Paper, burgundy or charcoal establish hierarchy; a native control should remain identifiable without an effect. The measured reference figures describe the original footage. The 12 package templates and four palettes are new implementations, not claims about the original editing software.
