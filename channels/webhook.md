# AgentMail Webhook (`message.received`)

The webhook payload is appended directly after these instructions
in the user message. Parse it inline — do not refetch the message
via the API. The payload is a JSON object with at least
`event_type: "message.received"` and `message: { ... }`.

## Quick Filter — Exit Early If Not Relevant

Before doing anything else, check whether this event is worth
acting on. **Stop immediately and take no action** if ANY of
these are true:

- `event_type` is anything other than `message.received`.
- `message.from` matches the agent's own inbox address (echo /
  loop guard — sent mail occasionally re-fires).
- The message has a `subtype` indicating a system event,
  channel-join/leave, or any non-empty `subtype` that isn't a
  real user message.
- The message has an out-of-office indicator (the
  `Auto-Submitted: auto-replied` header, or a body matching the
  OOO regex below).
- The message is a delivery-failure bounce (`mailer-daemon@`,
  `postmaster@`, or `Subject: Undelivered Mail Returned to
  Sender`).
- The body, after stripping forwarding boilerplate, signature,
  and unsubscribe footer, is empty or contains no newsletter
  content (a one-line forward, a thank-you, an "fyi" with
  nothing attached).
- A summary for `message.message_id` already exists in
  `MEMORY.md` `newsletters` (this webhook is a duplicate fire).

If you are unsure whether the message is a real newsletter
forward, err on the side of NOT summarizing. It's better to miss
one and let the user @mention "what came in today?" than to
write a summary of a transactional receipt.

OOO regex (case-insensitive, match anywhere in the body):
`out of (the )?office|on vacation|away from email|out until|annual leave`.

## Steps

1. Apply the Quick Filter. If the message fails any check, stop.
2. Resolve the inbox: read `MEMORY.md` `inbox_id`. If unset, run
   the agentmail discovery flow (see `skills/agentmail/SKILL.md`)
   and cache `inbox_id` and `inbox_email`.
3. Fetch the full message via `agentmail threads get` so you
   have the full forwarded body. Strip:
   - the `---------- Forwarded message ----------` divider and
     anything above it;
   - the user's signature block at the bottom;
   - any `Unsubscribe | Manage preferences | View in browser`
     footer;
   - tracking-pixel URLs (e.g. links to `link.<domain>` or
     `track.<domain>`).
4. Follow SOUL Webhook Workflow Phase 3 (summarize): pull
   `source`, `title`, `takeaways` (1–3), `link`.
5. Write the summary to `MEMORY.md` `newsletters` keyed by
   `message.message_id`, with `digested: false` and
   `received_at: <iso>`. Do not append a new block per fire —
   update in place.
6. Mark the inbound AgentMail message read so duplicate webhook
   fires don't re-trigger the flow.
7. **No outbound reply.** The cron channel is the only path that
   emails the user.

## What NOT to do

- Do not refetch the message body once you've parsed the
  payload — it's already in there.
- Do not list the entire inbox; only the message / thread for
  this event.
- Do not send a status update to Slack on every webhook fire.
  Slack visibility is on-demand: the user @mentions the bot
  when they want to see what's been coming in.
- Do not send the daily digest from the webhook handler. Only
  the cron channel sends.
- Do not retry on transient failures inside the webhook handler.
  The next webhook (or the user's "what came in today?" check)
  is the recovery.
- Do not echo the AgentMail API key, the webhook URL, or any
  other secret in logs or replies.
