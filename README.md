<p align="center">
  <img src="https://agentmail.to/favicon.ico" alt="AgentMail" height="64" />
</p>

# AgentMail Newsletter Digest

A dedicated inbox you forward newsletters to. Each one summarized. Every morning, the top 5–8 items ranked against your interests — emailed back in one digest.

## Prerequisites
- An [AgentMail](https://agentmail.to) account (mint an API key in the dashboard)
- A Slack workspace where you can install the agent's bot and invite it to one channel
- The ability to subscribe an AgentMail webhook to a public URL (the agent's webhook URL is provisioned automatically — you'll paste it into one CLI command after deploy)
- Edit the Configuration section at the top of `SOUL.md` to set your email, interests, wake time, and timezone before clicking deploy.

<table>
  <tr>
    <td><strong>CHANNELS</strong></td>
    <td><code>slack</code> · <code>webhook</code> · <code>cron</code></td>
  </tr>
  <tr>
    <td><strong>CONNECTORS</strong></td>
    <td><code>agentmail</code></td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <br />
      <a href="https://valet.dev/deploy?from=github.com/valet-agents/agentmail-newsletter-digest">
        <img src="https://raw.githubusercontent.com/valet-agents/agentmail-newsletter-digest/main/.github/deploy-button.svg" alt="Deploy Agent →" height="40" />
      </a>
      <br /><br />
    </td>
  </tr>
</table>

## How it works

1. AgentMail fires a webhook on every `message.received` event in the agent's dedicated newsletter inbox.
2. For each forwarded newsletter, the agent reads the body, extracts a title + source + 1–3 takeaways + canonical link, and stores the summary in `MEMORY.md`. No outbound reply.
3. Once a day at the configured wake time, the cron channel fires. The agent collects every undigested item since the last send, dedupes overlapping stories, ranks them against your stated interests, and emails the top 5–8 to you via the AgentMail CLI.
4. Anytime, @mention the agent's Slack bot to ask *"what did I miss this week?"*, *"what's been hot in AI lately?"*, or to update your interests / resend a past digest.

## Credits

Ported from the original [AgentMail Newsletter Digest](https://github.com/agentmail-to/agentmail-newsletter-digest) template by AgentMail. The Valet port replaces the polling loop and JSON cache with webhook + cron channels and `MEMORY.md`-backed persistence; the CLI helper at `skills/digest/digest_helpers.py` vendors the upstream `is_digest_due` function verbatim. MIT-licensed.
