---
name: misp-mcp
version: 2.0.0
description: |
  Full-control MISP skill + MCP server. Covers every MISP admin task: create/search/manage
  events and attributes, add feeds, configure sync servers, run diagnostics, restart workers,
  IOC hunting, tag management, STIX export, and more — on any deployment (Docker, VM, Azure, bare metal).

  ALWAYS use this skill when the user asks about:
  - Creating, editing, publishing, searching, or deleting MISP events
  - Adding or searching IOC attributes (IP, domain, hash, URL, email)
  - Installing, enabling, caching, or scheduling MISP feeds
  - Connecting to Microsoft Sentinel, Palo Alto, FortiGate, Splunk, or any SIEM/firewall
  - Troubleshooting workers, Redis, feeds, API errors, or diagnostics
  - Setting up MISP via Docker, Ubuntu, VM, or OVA
  - Syncing events between MISP instances or joining communities
  - Any live MISP operation when the misp-mcp MCP server is connected

  When the misp-mcp MCP server IS connected: use the live MCP tools below for all
  operations — they talk directly to the configured MISP instance.
  When MCP is NOT connected: answer from the reference files in references/.
---

# MISP MCP — Full Control

This is both a **live MCP server** (41 tools for direct MISP control) and a **knowledge skill**
(7 reference files covering every MISP admin topic). You get both in one package.

---

## When to Use MCP Tools vs Reference Files

| Situation | Action |
|---|---|
| User asks to DO something in MISP (create event, add feed, search IOC, restart workers) | Use MCP tools → real-time MISP operation |
| User asks HOW to do something (install MISP, configure Sentinel connector) | Read the relevant reference file |
| User reports an error or asks to diagnose something | Use `misp_get_diagnostics` + `misp_get_worker_status`, then read `references/troubleshooting.md` if needed |
| User asks about feeds (what feeds to add, how feeds work) | Use `misp_list_feeds` for live state + `references/feeds.md` for knowledge |

---

## MCP Tools Reference (41 tools)

### Events
| Tool | Description |
|---|---|
| `misp_list_events` | List events with optional org/tag/date filters |
| `misp_get_event` | Get full event by ID or UUID (all attributes, objects, tags) |
| `misp_create_event` | Create new event with title, distribution, threat level, analysis |
| `misp_update_event` | Update event metadata (title, distribution, threat level) |
| `misp_delete_event` | Delete event permanently |
| `misp_publish_event` | Publish event (shares it + triggers email alerts) |
| `misp_unpublish_event` | Revert event to draft state |
| `misp_search_events` | Full-text search: query + tag + date + org + published filters |

### Attributes
| Tool | Description |
|---|---|
| `misp_add_attribute` | Add IOC to event (ip-dst, domain, sha256, url, email, etc.) |
| `misp_get_attribute` | Get attribute by ID |
| `misp_update_attribute` | Update value, comment, IDS flag, or correlation setting |
| `misp_delete_attribute` | Delete attribute by ID |
| `misp_search_attributes` | Search IOCs across all events (value/type/category/tag/timestamp) |
| `misp_add_sighting` | Confirm IOC was seen — sighting, false positive, or expiration |

### MISP Objects
| Tool | Description |
|---|---|
| `misp_add_object` | Add structured object (file/domain-ip/email/network-traffic/url) |
| `misp_search_objects` | Search objects by event or template name |

### Tags
| Tool | Description |
|---|---|
| `misp_list_tags` | List all tags with optional search filter |
| `misp_tag_event` | Apply tag to event (tlp:red, APT28, galaxy tags) |
| `misp_tag_attribute` | Apply tag to specific attribute |

### Feeds
| Tool | Description |
|---|---|
| `misp_list_feeds` | List all configured feeds (URL, format, enabled status) |
| `misp_get_feed` | Get full feed details by ID |
| `misp_add_feed` | Add new feed (URLhaus, Feodo, CIRCL, custom) |
| `misp_toggle_feed` | Enable or disable a feed |
| `misp_cache_feeds` | Trigger Redis caching for correlation (all or specific feed) |
| `misp_fetch_feed` | Import feed data as MISP events |

### Users & Organisations
| Tool | Description |
|---|---|
| `misp_list_users` | List all users (requires admin role) |
| `misp_create_user` | Create user with role assignment |
| `misp_list_organisations` | List all organisations |
| `misp_add_organisation` | Add organisation with sector/nationality |

### Admin & Diagnostics
| Tool | Description |
|---|---|
| `misp_get_diagnostics` | Full health check (workers, version, connectivity) |
| `misp_restart_workers` | Restart CakeResque worker queues |
| `misp_get_worker_status` | Live worker queue status |
| `misp_get_server_settings` | Read server config (optionally filter by key) |

### Sync & Sharing
| Tool | Description |
|---|---|
| `misp_list_sync_servers` | List configured sync server connections |
| `misp_add_sync_server` | Add remote MISP instance for threat sharing |
| `misp_test_sync_server` | Test sync server connectivity |
| `misp_push_to_server` | Push events to remote MISP (full or incremental) |
| `misp_pull_from_server` | Pull events from remote MISP (full or incremental) |

### IOC Intelligence
| Tool | Description |
|---|---|
| `misp_search_ioc` | Universal IOC lookup: IP/domain/hash/URL/email across all events |
| `misp_check_warninglist` | Check values against warninglists (false-positive filter) |
| `misp_export_event` | Export event as JSON/STIX2/CSV/YARA/Suricata/RPZ |

---

## Reference Files (Knowledge Base)

When the user needs explanations, how-to guides, or configuration details, read the relevant file:

| File | When to Read |
|---|---|
| `references/installation.md` | Installing MISP via Docker, Ubuntu 24.04 bare metal, VM/OVA, Ansible |
| `references/configuration.md` | config.php, workers, Redis, MariaDB, GPG, SSL, email, LDAP/OIDC |
| `references/feeds.md` | Feed types explained, 20+ default feeds, custom feed creation, scheduling |
| `references/events-api.md` | Attribute types reference, PyMISP library, full REST API, STIX export |
| `references/connectors.md` | Sentinel, Palo Alto, FortiGate, Splunk, Elastic, QRadar, ZeroMQ |
| `references/sync-sharing.md` | Server sync setup, sharing groups, distribution levels, communities |
| `references/troubleshooting.md` | Worker restart, Redis errors, feed failures, diagnostics, rebuild |

---

## Common Workflows

**Threat hunt on an IP address:**
→ `misp_search_ioc(value="1.2.3.4")` — returns all matching events with full context

**Add and cache URLhaus feed:**
→ `misp_add_feed(name="URLhaus", url="https://urlhaus.abuse.ch/downloads/misp/", source_format="misp")`
→ `misp_cache_feeds()` — cache all feeds immediately

**Create a campaign event with IOCs:**
→ `misp_create_event(title="Phishing campaign — Finance sector")` → get event ID
→ `misp_add_attribute(event_id=ID, attr_type="ip-dst", value="1.2.3.4")`
→ `misp_add_attribute(event_id=ID, attr_type="sha256", value="abc123...")`
→ `misp_tag_event(event_id=ID, tag="tlp:amber")`
→ `misp_publish_event(event_id=ID)`

**Workers not running (feed jobs stuck):**
→ `misp_get_diagnostics()` — confirm workers are down
→ `misp_restart_workers()` — restart all queues
→ `misp_get_worker_status()` — verify ~21 processes running

**Export for SIEM:**
→ `misp_export_event(event_id=ID, format="stix2")` — ready for Sentinel/Splunk import

**Check IOC before acting (reduce false positives):**
→ `misp_check_warninglist(values="1.2.3.4,evil.com")` — verify not on known-safe list
→ `misp_search_ioc(value="evil.com")` — check MISP for prior intel
