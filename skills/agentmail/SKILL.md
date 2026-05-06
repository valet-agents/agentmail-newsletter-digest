The connector name `agentmail` IS the CLI command on PATH. Never
invoke `npx agentmail-cli`, `agentmail-cli`, or any npm package
name — always just `agentmail`. The CLI is preconfigured with
`AGENTMAIL_API_KEY` from the connector slot, so you do not pass
`--api-key` at the command line.

─── Running commands non-interactively ──────────────────────────

Always invoke the CLI with this shape:

  PAGER=cat agentmail <root-flags> <resource> <subcommand> <subcommand-flags>

Three rules that bite if you get them wrong:

1. Disable the pager. When stdout is a TTY, the CLI may pipe
   output through `$PAGER` (default `less`) and hang waiting for
   keypresses. Prefix every invocation with `PAGER=cat` (or pipe
   to `| cat`).

2. Root flags go BEFORE the resource, subcommand flags go AFTER.
   `--format`, `--debug`, `--yes` / `-y` are root flags on
   `agentmail` itself — placing them after the subcommand makes
   them unknown flags.

3. Always request structured output. Pass `--format json` (single
   envelope) or `--format jsonl` (one record per line, easier to
   pipe). Never parse the human-readable default — it is for
   humans, not agents.

Confirm the exact subcommand surface with
`PAGER=cat agentmail --help` and `PAGER=cat agentmail <resource>
--help` on first use, then cache the resolved shape.

─── Resources you actually use ──────────────────────────────────

  inboxes        List, create, and read inboxes.
  threads        List threads in an inbox; read a single thread.
  messages       List messages in a thread; read a single
                 message; send a new message; reply; mark read.
  webhooks       List, create, and delete webhook subscriptions.

─── First-fire bootstrap ────────────────────────────────────────

On the first webhook fire after deploy (no `inbox_id` in
`MEMORY.md`):

1. List inboxes:

     PAGER=cat agentmail --format json inboxes list

2. If exactly one inbox exists, use it. If none exist, create a
   dedicated newsletter-digest inbox:

     PAGER=cat agentmail --format json inboxes create \
       --display-name "Newsletter digest"

   The CLI returns an inbox with `inbox_id` and `email`. Cache
   both into `MEMORY.md` as `inbox_id` and `inbox_email`.

3. If multiple inboxes exist, prefer the one whose username
   contains `digest`, `news`, or `letter`; otherwise pick the
   first returned and cache it. The user can override by
   deleting the `inbox_id` line in MEMORY and re-firing.

─── Reading a forwarded newsletter ──────────────────────────────

The webhook payload includes the message id and thread id. For a
forwarded email, the original newsletter content sits inside the
forwarded body (often after a `---------- Forwarded message
---------` divider). Fetch the full message so you have the body
text plus headers:

  PAGER=cat agentmail --format json threads get \
    --inbox $INBOX_ID \
    --id $THREAD_ID

When summarizing:

- The `subject` is usually `Fwd: <original subject>`. Strip the
  `Fwd:` prefix to recover the newsletter's real title.
- The `from` is the user (their forwarding address), not the
  newsletter publisher. Look at the forwarded-from line in the
  body (`From: editor@stratechery.com`) for the real source.
- Strip the forwarding boilerplate, the user's signature, and any
  unsubscribe footer before extracting takeaways.
- Pull the lead story's headline, source name, and three
  takeaways. If the newsletter has multiple stories, use the
  most prominent one.

After summarizing, mark the inbound message read so duplicate
webhook fires don't re-trigger the flow:

  PAGER=cat agentmail messages update \
    --inbox $INBOX_ID \
    --id $MESSAGE_ID \
    --remove-label unread

─── Sending the daily digest email ──────────────────────────────

Once a day at the cron tick, after composing the digest body
(see `channels/cron.md` for the workflow), send it to the user.
Substitute `<your-email>` with the **Your email** value from
the SOUL.md Configuration section:

  PAGER=cat agentmail --format json messages send \
    --inbox $INBOX_ID \
    --to <your-email> \
    --subject "$DIGEST_SUBJECT" \
    --text "$DIGEST_BODY"

Use `messages send` (new thread) — the digest is a fresh outbound
each day, not a reply on an inbound thread. The subject should be
short and dated (e.g. *"Newsletter digest — Wed, May 6"*).

The body is plain-text Markdown. Email clients render basic
Markdown links (`<https://...>` or bare URLs) inline. Don't
attach files; the digest is text-only.

─── Plain-text reply (per-newsletter ack, optional) ─────────────

Per-newsletter summaries don't normally trigger an outbound
email — they go straight into `MEMORY.md`. If the workflow ever
needs to acknowledge a forward (e.g. confirming an unsubscribe
request the user emailed in), use `messages reply`:

  PAGER=cat agentmail --format json messages reply \
    --inbox $INBOX_ID \
    --id $MESSAGE_ID \
    --text "$REPLY_BODY"

No CC. The newsletter inbox is a one-way drop point, not a
conversation thread.

─── Subscribing AgentMail webhooks to the agent ─────────────────

Once after deploy, the user (or the agent on first run) registers
a webhook so AgentMail starts pushing each forwarded newsletter:

  PAGER=cat agentmail webhooks create \
    --url "$AGENT_WEBHOOK_URL" \
    --event message.received

The agent webhook URL is shown in the dashboard after deploy.

─── Hygiene ─────────────────────────────────────────────────────

- The webhook (per-forward summarize) and cron (daily digest
  send) flows are the only paths that send/store without a
  Slack confirm — and that's because the user explicitly
  forwarded the newsletter and configured the digest schedule.
- Always pass `--format json` or `--format jsonl` for parseable
  output.
- Cache the resolved inbox id and email in `MEMORY.md` so
  subsequent webhooks skip discovery.
- Mark messages read after summarizing so duplicate webhooks
  de-duplicate cleanly.
- Redact sender / recipient addresses when re-posting newsletter
  contents to a public Slack channel (mask as `m***@example.com`).
  Full address is fine in a DM with the install user.
- Never echo the AgentMail API key in any output, log, or reply.
