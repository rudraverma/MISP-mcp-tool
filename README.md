<p align="center">
  <img src="https://media.cyberhawkthreatintel.com/general/1771234479938-y9566.png" alt="CyberHawk Threat Intel" width="160"/>
</p>

<h1 align="center">MISP MCP Server</h1>

<p align="center">
  <strong>By <a href="https://www.cyberhawkthreatintel.com">CyberHawk Threat Intel</a></strong> · Rudra Verma | Senior Cyber Security Architect
</p>

<p align="center">
  <a href="https://github.com/rudraverma/misp-mcp/blob/main/LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"/>
  </a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/MCP-1.0%2B-0066cc" alt="MCP 1.0+"/>
  <img src="https://img.shields.io/badge/MISP-2.5-green" alt="MISP 2.5"/>
  <img src="https://img.shields.io/badge/Tools-41-orange" alt="41 Tools"/>
  <img src="https://img.shields.io/badge/Platform-Claude%20Code%20%7C%20Claude%20Desktop-black" alt="Claude Code"/>
</p>

---

## What This Is

A **full-control MCP (Model Context Protocol) server** that gives Claude 41 live tools to manage any MISP instance — Docker, bare metal, VM, Azure, or any cloud deployment. No manual API calls, no guesswork.

It ships **with the complete MISP Admin Skill baked in** — so Claude also has deep knowledge of every MISP topic (installation, configuration, feeds, connectors, sync, troubleshooting) as a fallback when operating offline or answering how-to questions.

**Two modes in one package:**
- **Live MCP mode** — 41 tools talking directly to your MISP via REST API
- **Knowledge mode** — 7 reference files covering every MISP admin topic

---

## 41 Tools

### Events (8)
| Tool | What it does |
|---|---|
| `misp_list_events` | List events with org/tag/date filters |
| `misp_get_event` | Full event details — attributes, objects, tags |
| `misp_create_event` | Create event with distribution/threat level/analysis |
| `misp_update_event` | Edit event metadata |
| `misp_delete_event` | Delete event |
| `misp_publish_event` | Publish + trigger alerts |
| `misp_unpublish_event` | Revert to draft |
| `misp_search_events` | Full-text restSearch across all events |

### Attributes / IOCs (6)
| Tool | What it does |
|---|---|
| `misp_add_attribute` | Add IOC (ip-dst, domain, sha256, url, email, mutex, etc.) |
| `misp_get_attribute` | Get attribute by ID |
| `misp_update_attribute` | Edit value, comment, IDS flag |
| `misp_delete_attribute` | Remove attribute |
| `misp_search_attributes` | Search IOCs across all events by type/value/tag/timestamp |
| `misp_add_sighting` | Confirm IOC was observed in the wild |

### MISP Objects (2)
| Tool | What it does |
|---|---|
| `misp_add_object` | Add structured object (file, domain-ip, email, network-traffic) |
| `misp_search_objects` | Search objects by event or template type |

### Tags (3)
| Tool | What it does |
|---|---|
| `misp_list_tags` | List all tags (TLP, galaxy, taxonomy, custom) |
| `misp_tag_event` | Apply tag to event |
| `misp_tag_attribute` | Apply tag to attribute |

### Feeds (6)
| Tool | What it does |
|---|---|
| `misp_list_feeds` | List all configured feeds |
| `misp_get_feed` | Feed details by ID |
| `misp_add_feed` | Add new feed (URLhaus, Feodo, CIRCL, custom) |
| `misp_toggle_feed` | Enable or disable a feed |
| `misp_cache_feeds` | Trigger Redis cache for IOC correlation |
| `misp_fetch_feed` | Import feed data as MISP events |

### Users & Organisations (4)
| Tool | What it does |
|---|---|
| `misp_list_users` | List all users |
| `misp_create_user` | Create user with role assignment |
| `misp_list_organisations` | List all orgs |
| `misp_add_organisation` | Add new organisation |

### Admin & Diagnostics (4)
| Tool | What it does |
|---|---|
| `misp_get_diagnostics` | Full health check (workers, version) |
| `misp_restart_workers` | Restart CakeResque queues |
| `misp_get_worker_status` | Live worker queue status |
| `misp_get_server_settings` | Read server config (filterable by key) |

### Sync & Sharing (5)
| Tool | What it does |
|---|---|
| `misp_list_sync_servers` | List sync server connections |
| `misp_add_sync_server` | Add remote MISP instance |
| `misp_test_sync_server` | Test sync server connectivity |
| `misp_push_to_server` | Push events to remote MISP |
| `misp_pull_from_server` | Pull events from remote MISP |

### IOC Intelligence (3)
| Tool | What it does |
|---|---|
| `misp_search_ioc` | Universal IOC lookup — IP/domain/hash/URL/email across all events |
| `misp_check_warninglist` | Check values against warninglists (false-positive filter) |
| `misp_export_event` | Export event as JSON/STIX2/CSV/YARA/Suricata/RPZ |

---

## Prerequisites

- Python 3.10 or higher
- A running MISP instance (any deployment — see [supported deployments](#supported-misp-deployments))
- A MISP API key with appropriate permissions

---

## Installation

### Option 1 — Install from PyPI (when published)

```bash
pip install misp-mcp
```

### Option 2 — Install directly from GitHub

```bash
pip install git+https://github.com/rudraverma/misp-mcp.git
```

### Option 3 — Install locally (development)

```bash
git clone https://github.com/rudraverma/misp-mcp.git
cd misp-mcp
pip install -e .
```

### Option 4 — Run without installing (uvx)

```bash
uvx --from git+https://github.com/rudraverma/misp-mcp.git misp-mcp
```

---

## Configuration

Create a `.env` file (or set environment variables in your MCP config):

```bash
# Copy the template
cp .env.example .env
```

Edit `.env`:

```env
MISP_URL=https://your-misp.example.com
MISP_API_KEY=your_api_key_here
MISP_VERIFY_SSL=false
```

**Getting your MISP API key:**
1. Log in to MISP
2. Click your username → **My Profile**
3. Click **Auth keys** tab
4. Click **+ Add authentication key**
5. Copy the key (shown once only)

---

## Claude Desktop Integration

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS)
or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "misp-mcp": {
      "command": "misp-mcp",
      "env": {
        "MISP_URL": "https://your-misp.example.com",
        "MISP_API_KEY": "your_api_key_here",
        "MISP_VERIFY_SSL": "false"
      }
    }
  }
}
```

Restart Claude Desktop. The 41 MISP tools will be available immediately.

---

## Claude Code Integration

Add to your Claude Code MCP config (`.claude/mcp.json` in your project, or global config):

```json
{
  "mcpServers": {
    "misp-mcp": {
      "command": "misp-mcp",
      "env": {
        "MISP_URL": "https://your-misp.example.com",
        "MISP_API_KEY": "your_api_key_here",
        "MISP_VERIFY_SSL": "false"
      }
    }
  }
}
```

Or using the Claude Code CLI:

```bash
claude mcp add misp-mcp misp-mcp \
  -e MISP_URL=https://your-misp.example.com \
  -e MISP_API_KEY=your_api_key_here \
  -e MISP_VERIFY_SSL=false
```

---

## Skill Installation (Knowledge Base)

Install the bundled knowledge skill alongside the MCP server for full coverage including installation guides, connector docs, and troubleshooting references:

```bash
# macOS / Linux
mkdir -p ~/.claude/skills/misp-mcp
cp SKILL.md ~/.claude/skills/misp-mcp/
cp -r references/ ~/.claude/skills/misp-mcp/

# Windows (PowerShell)
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills\misp-mcp"
Copy-Item SKILL.md "$env:USERPROFILE\.claude\skills\misp-mcp\"
Copy-Item -Recurse references\ "$env:USERPROFILE\.claude\skills\misp-mcp\"
```

The skill activates automatically on any MISP-related question.

---

## Supported MISP Deployments

This MCP server connects via MISP's REST API — it works identically regardless of how MISP is running:

| Deployment | Connection |
|---|---|
| Docker (`misp-docker`) | Set `MISP_URL` to `http://localhost` or your Docker host |
| Ubuntu bare metal | Set `MISP_URL` to your server's FQDN or IP |
| VM / OVA | Set `MISP_URL` to the VM IP or hostname |
| Azure VM | Set `MISP_URL` to the public IP or Azure DNS name |
| Any cloud (AWS, GCP) | Set `MISP_URL` to the instance's public/private endpoint |
| Behind reverse proxy (nginx) | Use the proxy's FQDN with HTTPS |

For instances with self-signed SSL certificates (common in Docker/internal deployments), set `MISP_VERIFY_SSL=false`.

---

## Example Prompts

**Threat Hunting:**
```
Search MISP for the IP 185.220.101.1 and tell me all associated campaigns.

Look up SHA256 abc123def456 in MISP and show me the full event context.
```

**Event Management:**
```
Create a MISP event for a new phishing campaign targeting finance sector.
Set it to medium threat, add these IOCs: IP 1.2.3.4, domain evil-site.com, 
sha256 abc123, tag it tlp:amber and publish it.

Search for all published events tagged tlp:red from the last 30 days.
```

**Feed Management:**
```
Add the URLhaus MISP feed and cache it immediately.

List all my enabled feeds and tell me which ones haven't been cached recently.

My feed shows fetch failed — check the feed status and diagnose the issue.
```

**Connectors:**
```
Push all published MISP events with tlp:green to my Sentinel workspace.

Export event 4521 as STIX 2.1 for import into my SIEM.
```

**Admin / Troubleshooting:**
```
Workers stopped running — check the status, restart them, and confirm they're back.

Run a full MISP health check and tell me what's wrong.

Show me the current server settings for Redis and baseurl.
```

**Sync:**
```
Add partner-org's MISP at https://partner-misp.example.com as a sync server,
test the connection, then do a full pull to get their latest events.
```

---

## Skill Knowledge Coverage

When the MCP server is connected, Claude uses live tools. When offline or for knowledge questions, the bundled reference files answer:

| Reference File | Covers |
|---|---|
| `references/installation.md` | Docker setup, Ubuntu 24.04 installer, VM/OVA, Ansible/Puppet |
| `references/configuration.md` | config.php, workers, Redis, MariaDB, GPG, SSL, LDAP/OIDC |
| `references/feeds.md` | Feed types, 20+ default feeds, custom feed publishing, cron scheduling |
| `references/events-api.md` | All attribute types, PyMISP library, full REST API, STIX export |
| `references/connectors.md` | Sentinel, Palo Alto EDL, FortiGate, Splunk, Elastic, QRadar, ZeroMQ |
| `references/sync-sharing.md` | Server sync, sharing groups, distribution levels, CIRCL/ISAC communities |
| `references/troubleshooting.md` | Worker restart, Redis errors, feed failures, diagnostics, rebuild procedure |

---

## Contributing

Pull requests are welcome. For major additions, open an issue first.

1. Fork the repo
2. Edit `src/misp_mcp/server.py` for new tools or `references/*.md` for knowledge updates
3. Keep API calls traceable to official MISP REST API documentation
4. Submit a PR with description of what changed and why

---

## License

MIT — see [LICENSE](LICENSE)

---

## Connect with CyberHawk

<p align="center">
  <a href="https://www.cyberhawkthreatintel.com">
    <img src="https://media.cyberhawkthreatintel.com/general/1771234479938-y9566.png" alt="CyberHawk Logo" width="120"/>
  </a>
</p>

<p align="center">
  <strong>🦅 Sign up FREE → <a href="https://www.cyberhawkthreatintel.com">cyberhawkthreatintel.com</a></strong>
</p>

<p align="center">
  <a href="https://youtube.com/@cyberhawkconsultancy">YouTube @cyberhawkconsultancy</a> ·
  <a href="https://youtube.com/@cyberhawkk">YouTube @cyberhawkk</a> ·
  <a href="https://tiktok.com/@cyberhawkthreatintel">TikTok</a> ·
  <a href="https://x.com/cyberhawkintel">X @cyberhawkintel</a> ·
  <a href="https://t.me/cyberhawkthreatintel">Telegram</a>
</p>

<p align="center">
  <em>Rudra Verma | Senior Security Architect | CyberHawk Consultancy</em><br/>
  <em>Authorized security research & penetration testing only. Unauthorized use is illegal.</em>
</p>

<p align="center">
  #cyberhawkthreatintel &nbsp;#cyberhawkconsultancy &nbsp;#cyberhawkk &nbsp;#cybersecurity &nbsp;#threatintel &nbsp;#misp &nbsp;#infosec &nbsp;#blueteam &nbsp;#siem &nbsp;#soc &nbsp;#mcp
</p>
