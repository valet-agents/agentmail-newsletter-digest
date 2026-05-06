This folder contains the source for a Skilled Agent originally built for the Valet runtime. Changes should follow the Skilled Agent open standard.

Ported from the upstream [AgentMail Newsletter Digest](https://github.com/agentmail-to/agentmail-newsletter-digest) (MIT). Same product idea — forward newsletters in, get a daily digest out — re-architected on top of the Valet platform: webhooks instead of a 30s polling loop, a cron channel for the daily fire, `MEMORY.md` instead of `newsletter_cache.json`, Slack as the operator console, dashboard slots instead of `.env` editing.

## Setup

### Connectors

- **agentmail**: The AgentMail CLI, preconfigured with the API key from the connector slot. The connector name `agentmail` IS the CLI command on PATH — invoke it as `agentmail`, never as `npx agentmail-cli` or any npm package name. The agent uses it to list/create the dedicated newsletter inbox, fetch each forwarded message, send the daily digest as a new message, and (when explicitly asked from Slack) resend a past digest. See `skills/agentmail/SKILL.md` for invocation patterns.

The cron's "is the digest due now?" check is delegated to `skills/digest/digest_helpers.py` — a stdlib-only Python helper that vendors the upstream `is_digest_due` function verbatim. It runs as `python3 skills/digest/digest_helpers.py is-due --wake-time 08:00 --last-sent <iso> --tz America/Los_Angeles` and exits 0 if the digest is due, 1 otherwise. Requires `python3` on the agent runtime — no `pip install` needed.

### Channels

- **slack** (slack): The agent's per-agent Slack bot — your console for the digest. Listens for @mentions and replies in-thread. Three modes: lookback questions ("what did I miss this week?"), interest updates ("update interests to AI, distributed systems"), and ad-hoc resends ("send me yesterday's digest again"). All sends and interest changes require an explicit two-step confirm. Slack writes use the auto-injected outbound Slack connector.
- **webhook** (webhook): The generic webhook channel. AgentMail pushes each `message.received` event to the agent's webhook URL, and the agent's per-forward summarize flow runs on receipt — see `channels/webhook.md`. The webhook handler never sends an outbound email; that's the cron channel's job.
- **cron** (cron): Fires once per day at the configured local time (`0 8 * * *` by default, in `valet.yaml`). The handler runs the `is-due` helper, collects undigested items from `MEMORY.md`, dedupes + ranks against `user_interests`, composes a 5–8 item Markdown digest, and sends it via `agentmail messages send` — see `channels/cron.md`.

### Secrets

- **AGENTMAIL_API_KEY** — required, sourced from the AgentMail dashboard at agentmail.to. The connector slot collects it during the dashboard setup flow.

The Slack bot is provisioned via OAuth in the dashboard, so no other secrets are required. `user_email`, `user_interests`, `wake_time`, and `timezone` live in `MEMORY.md` and are seeded on first run (via the dashboard prompts or the first Slack interaction).

### External Setup

1. Sign up for AgentMail at agentmail.to and mint an API key (Settings → API Keys). Paste it into the `AGENTMAIL_API_KEY` slot during deploy. The agent creates its own dedicated newsletter inbox the first time the webhook fires — you don't need to create one upfront.
2. Install the agent's Slack bot from the dashboard. Invite it to one channel where you want a window into the digest. Lookback questions, interest updates, and ad-hoc resends all happen via @mention in that channel.
3. After deploy, copy the agent's webhook URL from the dashboard, then run this once from your terminal (with your AgentMail API key in the environment):

   ```sh
   PAGER=cat agentmail webhooks create \
     --url "<agent-webhook-url>" \
     --event message.received
   ```

   AgentMail starts pushing each forwarded newsletter to the agent in real time. Test by forwarding a real newsletter to the agent's inbox address (you can find it in `MEMORY.md` after the first webhook fires, or via `agentmail inboxes list`).

4. Set up auto-forwarding from your real inbox to the agent's address (Gmail: Settings → Filters → Forward). One-shot forwards work too — the agent treats every inbound the same way.

5. Tell the agent your interests. The first time you @mention the bot, it'll ask. Or @mention with *"update interests to AI, distributed systems, founder essays"* — the agent stores them in `MEMORY.md` after a two-step confirm.

6. (Optional) Adjust the cron expression and timezone in `valet.yaml` to match your wake time. The default is `0 8 * * *` UTC. If you want the digest at 8am Pacific, switch `timezone: UTC` to `timezone: America/Los_Angeles` (the Valet runtime supports IANA timezones in the cron block) and redeploy.

## Customizing

- **Change the wake time without redeploying**: `MEMORY.md` `wake_time` (HH:MM) overrides the default `08:00`. The cron tick still fires per `valet.yaml`'s expression, but the `is-due` helper compares wall-clock time against `wake_time` in the user's `timezone` to decide whether to send.
- **Change the digest length**: SOUL Cron Workflow Phase 4 caps each item at 60 words and the whole digest at 800 words. Drop to 40 / 600 for a tighter voice, raise for a more conversational one.
- **Tighten or loosen the OOO regex**: the *Quick Filter* in `channels/webhook.md` ignores out-of-office bounces. Add patterns for languages or templates your inbox sees regularly.
- **Adjust the dedupe heuristic**: SOUL Cron Workflow Phase 3 dedupes by `link` first, then by title-similarity (case-insensitive substring on the first 6+ words). Tighten to "exact title match" if you want less aggressive collapsing, or add a topic-cluster step if you forward many newsletters in the same niche.
- **Pin a specific inbox**: if your AgentMail account already has multiple inboxes and you don't want auto-creation, set the `INBOX_ID` env var on the agent (or pre-populate `MEMORY.md` `inbox_id`). The first-fire bootstrap in `skills/agentmail/SKILL.md` will skip discovery.
- **Drop Slack entirely**: this template defaults to a Slack-as-console UX. If you want a purely email-driven agent (no Slack at all), remove the `slack` channel from `valet.yaml`, drop `channels/slack.md`, and trim the *Interactive Workflow* section from `SOUL.md`. The webhook + cron flows run unchanged.
