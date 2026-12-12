# Wazuh SIEM & n8n SOAR Integration — SSH Brute-Force Detection & Enrichment

An automated threat detection and SOAR incident response pipeline connecting **Wazuh SIEM** (v4.9.2 single-node Docker deployment on Pop!_OS) with **n8n** workflow automation to detect SSH brute-force attacks (Rule `5712`), enrich source IP intelligence via `ipapi.co`, and post structured alert embeds to Discord.

## Architecture & Data Flow

```text
Pop!_OS Host (Docker Compose)
├── Wazuh Single-Node (Manager, Indexer, Dashboard)
│     ├── Wazuh Agent 001 (pop-os / 127.0.0.1)  ──► monitors /var/log/auth.log & /var/log/syslog
│     └── Wazuh Agent 002 (DESKTOP-1E22NPC / 192.168.122.171, Windows 10)
│           └── Attack simulation (SSH brute-force against port 22)
│
└── integrations/custom-n8n.py (POST JSON alert)
      └──► n8n SOAR (http://n8n:5678/webhook/wazuh-ssh-alerts)
            ├── Webhook Node (POST ingestion)
            ├── IF Filter Node (rule.id == 5712)
            ├── Set Node (src_ip, target_user, alert_level, description, timestamp)
            ├── HTTP Request Node (https://ipapi.co/{ip}/json/)
            └── Discord SOC Alert Node (embedded incident card)
```

1. **Telemetry & Detection:** Failed SSH login attempts are collected by Wazuh agents and evaluated by the manager, triggering **Rule `5712`** (Level 10) on SSH brute-force activity.
2. **Custom Wazuh Integrator:** `/var/ossec/integrations/custom-n8n` (backed by `integrations/custom-n8n.py`) forwards JSON alerts over the internal Docker network to n8n and logs delivery results to `/var/ossec/logs/integrations-n8n.log`.
3. **SOAR Filtering & Enrichment:** n8n filters for `rule.id == 5712`, extracts key fields (`src_ip`, `target_user`, `alert_level`, `description`, `timestamp`), queries `ipapi.co` for geolocation/ISP details (falling back to `8.8.8.8` when `src_ip` is `127.0.0.1`), and dispatches an embedded alert to Discord.

## Repository Contents

* `integrations/custom-n8n.py` — Custom Wazuh integrator script that sends alert JSON payloads to n8n and records status logs.
* `wazuh/integration-snippet.xml` — `<integration>` configuration block for `/var/ossec/etc/ossec.conf`.
* `n8n/wazuh-ssh-bruteforce-discord.json` — Sanitized n8n workflow (webhook trigger, Rule `5712` filter, field extraction, `ipapi.co` lookup, and Discord webhook node).
* `assets/` — Verification screenshots from testing.

## Setup & Configuration

### 1. Wazuh Integration
1. Add the `<integration>` block from `wazuh/integration-snippet.xml` inside `<ossec_config>` in `/var/ossec/etc/ossec.conf`.
2. Install `integrations/custom-n8n.py` to `/var/ossec/integrations/custom-n8n` and ensure it is executable (`chmod 750 /var/ossec/integrations/custom-n8n`).
3. Restart the Wazuh Manager so the integration takes effect.

### 2. n8n Workflow Import
1. Import `n8n/wazuh-ssh-bruteforce-discord.json` into n8n.
2. In the **Discord SOC Alert** HTTP Request node, replace `PASTE_YOUR_DISCORD_WEBHOOK_URL_HERE` with your own Discord webhook URL.
3. Activate the workflow so `POST /webhook/wazuh-ssh-alerts` is live.

## Verification & Proof of Work

* **Active Agents (`pop-os` & `DESKTOP-1E22NPC`):** Verified connected agents reporting to the Wazuh manager.
  ![Wazuh Active Agents](assets/wazuh-agents-active.png)
* **Rule `5712` Brute-Force Detections:** Verified SSH brute-force events (Level 10) appearing in Wazuh Threat Hunting / Events.
  ![Wazuh Rule 5712 Events](assets/wazuh-rule-5712-events.png)
* **n8n SOAR Workflow:** Verified webhook ingestion, Rule `5712` filtering, field extraction, `ipapi.co` enrichment, and Discord alert execution.
  ![n8n SOAR Workflow](assets/n8n-soar-workflow.png)
* **Discord Incident Alert:** Verified real-time alert delivery to the SOC Discord channel with target user, severity, source IP, location, ISP/organization, and timestamp.
  ![Discord Brute-Force Alert](assets/discord-brute-force-alert.png)

## Validation Summary

* **SSH Brute-Force Simulation (Rule `5712`):** Triggered and confirmed end-to-end delivery from Wazuh detection through n8n enrichment to Discord.
* **Isolated Failed Logins & Routine Telemetry (e.g., Rule `5710` & baseline host logs):** Filtered out without flooding the alert channel.

## Future Improvements

* Add Wazuh Active Response (`firewall-drop`) for automated host-level blocking on confirmed brute-force events.
* Enrich source IPs with additional threat intelligence sources (such as AbuseIPDB or VirusTotal).
* Harden webhook ingress with authentication or reverse-proxy TLS/mTLS.