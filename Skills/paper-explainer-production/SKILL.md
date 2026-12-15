---
name: paper-explainer-production
description: Produce a screen-recorded explainer from raw footage, with a separate editor and independent QA reviewer. Render a hook, walkthrough and CTA, review the exact export, and revise through a coordinator before delivery.
---

# Paper Explainer Production

The agent receiving the user's request is the **coordinator**. Create a separate **editor agent** and **QA agent** in fresh contexts. Launch the editor first. Launch QA once the first export is frozen. Reuse these roles for revisions. The coordinator is the sole messenger and the sole publisher of an approved file.

1. Build a short brief from the user's footage, intended audience, factual claims, style references, narration and delivery requirements. Resolve this package's actual directory. Give each role the same brief and only the artifacts it needs. Follow [the handoff protocol](references/handoff.md) for role messages and access boundaries.
2. Ask the editor to follow [editor instructions](references/editor-role.md). Accept the rendered candidate and local render checks. Freeze the candidate with scripts/gate.py freeze into the next numbered review round.
3. Give QA the frozen MP4, its SHA-256, the brief and any neutral reference media needed for comparison. Ask it to follow [QA instructions](references/qa-role.md). Keep editor drafts, render assessment, explanations and revision history out of the QA packet.
4. Validate the QA report and JSON verdict with scripts/gate.py check. When it requests edits, relay the confirmed finding IDs, time ranges, evidence and acceptance checks to the editor. The editor creates a new candidate. Freeze and submit it for full review. QA reviews the replacement before checking its own previous findings. Allow two revisions by default. Stop earlier if progress is blocked, or continue if the user explicitly requests more rounds.
5. Publish the exact approved bytes with scripts/gate.py deliver. Return the video and QA report. If a pass is missing, provide the latest candidate as a draft, the review status and remaining items. Use the user's requested naming convention and keep earlier versions separate.

Keep editor and QA contexts separate. Prevent direct messaging where the host supports it, and direct both roles to report only to the coordinator. Use filesystem allowlists or separate workspaces when supported. With shared storage, role instructions and limited handoffs establish procedural separation. Report that limitation and only claim filesystem isolation when enforced. On a host with no way to run a second independent context, the editor may produce a draft. Report independent QA as pending.

Use Python 3 with NumPy, Pillow, FFmpeg and ffprobe. Editing also uses libx264, libass and the perspective filter. A reasoning agent plans the edit and applies findings. The scripts render, measure and bind approval to the exact video. They cannot independently certify what an agent watched or how the host isolated it.
