# Daily Digest Cron

The cron channel fires once per cron tick (every day at the
configured local time). It composes and emails the daily
newsletter digest.

## Quick Filter — Decide Whether To Fire

Decide whether the digest is due on this tick by shelling out to
the vendored helper:

    python3 skills/digest/digest_helpers.py is-due \
      --wake-time "<Wake time from SOUL Configuration>" \
      --last-sent "<last_digest_sent from MEMORY.md>" \
      --tz "<Timezone from SOUL Configuration>"

Inputs:

- `--wake-time` — read **Wake time** from the Configuration
  section at the top of `SOUL.md`. The `valet.yaml` cron
  expression is `0 8 * * *` by default; **Wake time** lets the
  user shift the actual send time by editing SOUL.md and
  redeploying (useful when the runtime is in UTC but the user
  is in PT).
- `--last-sent` — read `last_digest_sent` from `MEMORY.md`.
  Omit the flag if never sent.
- `--tz` — read **Timezone** from the SOUL Configuration
  section.

Exit 0 = due, exit 1 = not due (already sent today, or before
the wake time on this tick). If not due, **stop silently** —
the cron will fire again tomorrow.

## Steps

1. Run the `is-due` check above. Stop if exit 1.
2. Resolve the inbox: read `inbox_id` and `inbox_email` from
   `MEMORY.md`, and **Your email** from the SOUL Configuration
   section. If `inbox_id` is unset, run the agentmail discovery
   flow (see `skills/agentmail/SKILL.md`) and cache.
3. Collect undigested items: read `MEMORY.md` `newsletters`
   and select every entry where `digested: false` AND
   `received_at` is at or after `last_digest_sent` (or any
   time, if never sent).
4. If the result is empty, stop silently. Don't send an empty
   digest.
5. Dedupe + rank per SOUL Cron Workflow Phase 3: dedupe by
   `link`, then by title similarity; rank by relevance to the
   **Your interests** value in SOUL Configuration plus
   source-frequency boost. Pick the top items per **Digest
   size** in SOUL Configuration (default 5–8, or fewer if the
   candidate pool is smaller).
6. Compose the digest body in plain-text Markdown per the
   shape in SOUL Cron Workflow Phase 4. Cap each item at 60
   words; cap the whole digest at 800 words.
7. Send via `agentmail messages send` to the **Your email**
   value from SOUL Configuration. Subject:
   *"Newsletter digest — <Day, Mon DD>"* in the user's local
   date. See `skills/agentmail/SKILL.md` for the exact CLI
   shape.
8. After a successful send:
   - Flip `digested: true` on every item that went into the
     digest (keyed by message_id). Items that didn't make the
     top 5–8 stay `digested: false` and roll into tomorrow.
   - Bump `last_digest_sent` in `MEMORY.md` to the moment the
     send succeeded (UTC ISO).
9. **Do not post a Slack confirmation on a successful send.**
   The user wakes up to the digest in their inbox; Slack
   chatter would be noise.

## What NOT to do

- Do not flip `digested: true` if the AgentMail send call
  failed. The next cron tick must pick the items up again.
- Do not pad the digest. If only one item remains after
  dedupe, send a one-item digest. The user trusts the agent
  to be honest about volume.
- Do not include unsubscribe footers, banners, signatures
  beyond *"— Your newsletter agent"*, or "powered by" lines.
- Do not include the AgentMail API key, the inbox id, or any
  other internal identifier in the digest body.
- Do not send more than one digest per local calendar day.
  The `is-due` helper enforces this — never bypass it with a
  manual override unless the user explicitly asks for a resend
  via Slack (see SOUL Interactive Workflow → Ad-hoc resend).
