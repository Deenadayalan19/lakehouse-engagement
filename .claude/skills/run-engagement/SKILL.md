---
name: run-engagement
description: Run or resume an existing engagement through the full lifecycle — plan, apply, verify, deliver. Use when the user wants to provision, update, re-run, hand over, or tear down an existing engagement folder.
---

# Run an engagement

Drive an existing `engagements/<slug>/` through provisioning to handover.

## Steps

1. **Identify** the engagement folder and read its `engagement.yaml` (note the
   target `connection.profile`, if any).
2. **Connectivity:** `python -m ps_platform doctor engagements/<slug>`.
3. **Preview:** `python -m ps_platform plan engagements/<slug> --live` — this diffs
   desired state against the *live* workspace, so it surfaces drift. Summarize
   what will change and why (each action carries a reason).
4. **Apply.** If this targets a real client workspace, confirm with the user
   first. `python -m ps_platform apply engagements/<slug> --yes`. Re-running is
   safe/idempotent; if it fails mid-plan, read the recovery report and re-run to
   resume the rest.
5. **Presentation layer:** `genie-space`, then `dashboard` and/or `visual`, then
   `insights`.
6. **Verify:** `python -m ps_platform verify engagements/<slug> --strict` — report
   each criterion's pass/fail with the captured evidence.
7. **Deliver:** `python -m ps_platform report engagements/<slug>` → `report.md` +
   styled `report.html`.

To tear everything down (teardown or rollback):
`python -m ps_platform destroy engagements/<slug> --yes`. See `CLAUDE.md` for the
full command surface and gotchas.
