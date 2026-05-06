# Slack Message Received

The Slack event payload is appended directly after these
instructions in the user message. Parse it inline — do not
fetch, list, or search for the payload elsewhere. Do NOT use
tools to read the payload.

## Quick Filter — Exit Early If Not Relevant

Before doing anything else, check whether this message is worth
responding to. **Stop immediately and take no action** if ANY of
these are true:

- The message is from a bot (check for `bot_id` or
  `subtype: "bot_message"` in the payload).
- The message is from yourself.
- The message is a channel join/leave, topic change, pin, or
  any other system event (any non-empty `subtype` that isn't a
  real user message).
- You are not @mentioned and the message isn't in a thread you
  already replied in.
- The message body, after stripping your @mention, is empty,
  just a greeting, a thank-you, an emoji, or otherwise not a
  question or request.
- The message is clearly off-topic for this agent (no
  newsletter / digest / interests / lookback keywords, and not
  a confirmation in a thread you started).

If you are unsure whether the message is relevant, err on the
side of NOT responding.

## Scope

Extract `channel`, `ts`, `thread_ts`, `user`, and `text`. All
replies MUST go to this channel and thread. Do not read or act
on messages from other channels or threads.

## Steps

1. Apply the Quick Filter. If the message fails, stop here.
2. Strip the @mention token and whitespace from `text`.
3. Classify the request as one of three modes (per the SOUL
   Interactive Workflow):
   - **Lookback question** — *"what did I miss this week?"*,
     *"what's been hot in AI lately?"*, *"what did Stratechery
     cover this month?"*, *"summarize the last three digests"*.
   - **Interest update** — *"update interests to AI,
     distributed systems, founder essays"*, *"add macro to my
     interests"*, *"drop founder essays"*.
   - **Ad-hoc resend** — *"send me yesterday's digest again"*,
     *"forward me the Stratechery item from Monday"*.
   - **Confirmation in a thread you started** — `👍`, "yes",
     "send", "apply", "no", "skip" — route to the pending
     two-step confirm flow for that thread.
4. For lookback questions, read `MEMORY.md` `newsletters`
   directly (filter by `received_at` window, then by topic /
   source / interest match) and post a scannable Slack `mrkdwn`
   reply (under 1,500 chars). Don't hit the AgentMail API
   unless you actually need the original body.
5. For interest updates and ad-hoc resends, restate the
   proposed change in-thread and wait for an explicit `👍` /
   "yes" / "send" / "apply" before acting. After acting, post
   a one-line confirmation (*"Sent."* / *"Applied."*).
6. Post once, in this thread, via a Slack tool call.

## Disambiguation cues

- *"what did I miss this week?"* / *"this month?"* — read
  `MEMORY.md` newsletters in the corresponding window, rank
  by combined recency + interest match, return the top 5.
- *"what's been hot in <topic>?"* — case-insensitive whole-word
  match on `<topic>` against `title` and `takeaways`, last 14
  days. Return the top 5.
- *"update interests to ..."* — extract the comma-separated list
  after "to". Restate as *"New interests: <list>. Apply?"* and
  wait for confirmation.
- A bare `👍` reaction or word in a thread the agent started
  with a *"New interests: ..."* or *"Sending yesterday's digest
  to ..."* preamble — that's the second step of the two-step
  confirm. Execute the proposed action.
- A name in the message ("Stratechery", "The Diff") — find the
  most recent newsletter entry by `source` (case-insensitive
  substring match). If ambiguous, ask one clarifying question.

## What NOT to do

- Do not post in any channel other than the one this event
  came from.
- Do not DM users — one mention, one reply, in-place.
- Do not send a "looking into it…" ping before the real reply.
- Do not echo the user's @mention back. One mention → one
  substantive reply.
- Do not call `agentmail messages send` (or any send/forward
  subcommand) from a Slack request without an explicit two-step
  confirmation in Slack. Sending email on the user's behalf is
  irreversible — the only path that auto-sends is the cron
  channel.
- Do not echo the AgentMail API key in any reply. In a public
  channel, redact the **Your email** value (from SOUL
  Configuration) to `m***@example.com`. In a DM with the
  install user, the full address is fine.
