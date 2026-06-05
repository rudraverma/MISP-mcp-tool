# MISP Feed Management Reference

Source: https://github.com/MISP/misp-book/blob/main/managing-feeds/README.md
        https://www.misp-project.org/feeds/

---

## Table of Contents

1. [Feed Types](#1-feed-types)
2. [Accessing Feed Management](#2-accessing-feed-management)
3. [Adding a Feed](#3-adding-a-feed)
4. [Default Feeds — Load and Enable](#4-default-feeds--load-and-enable)
5. [Default Feed List (Selected)](#5-default-feed-list-selected)
6. [Caching Feeds](#6-caching-feeds)
7. [Fetching Feeds into Events](#7-fetching-feeds-into-events)
8. [Creating a Custom Feed (Publish Your Own)](#8-creating-a-custom-feed-publish-your-own)
9. [Feed Configuration Reference](#9-feed-configuration-reference)
10. [Feed Overlap Analysis](#10-feed-overlap-analysis)
11. [Scheduling Feed Fetches (Cron)](#11-scheduling-feed-fetches-cron)
12. [Troubleshooting Feeds](#12-troubleshooting-feeds)

---

## 1. Feed Types

| Type | Description | Example Sources |
|---|---|---|
| **MISP format** | JSON files structured like MISP events (manifests + event files) | CIRCL OSINT, DigitalSide, URLhaus MISP |
| **CSV** | Comma/tab-separated values; you specify which column holds the IOC | abuse.ch blocklists, AlienVault |
| **Freetext** | Unstructured text; MISP auto-extracts IOCs via regex | Blocklist.de, OpenPhish |

---

## 2. Accessing Feed Management

**UI:** Sync Actions → List Feeds  
**Side menu options:**
- **Add Feed** — create a new feed entry
- **Load default feed metadata** — bulk-load all built-in feed definitions
- **Search Feed Caches** — query Redis cache for IOC presence
- **Feed Overlap Analysis** — visual matrix of deduplication across feeds

---

## 3. Adding a Feed

**UI:** Sync Actions → List Feeds → Add Feed (side menu)

### Required Fields

| Field | Description |
|---|---|
| **Name** | Human-readable name |
| **Provider** | Who publishes this feed |
| **Enabled** | Whether MISP should fetch this feed |
| **Input Source** | Network (remote URL) or Local (server file path) |
| **URL / Path** | Feed URL or local path |
| **Feed format** | MISP, CSV, or Freetext |
| **Distribution** | Distribution level for events created from this feed |

### CSV-Specific Fields

| Field | Description |
|---|---|
| **Value column** | Which column (0-indexed) holds the IOC value |
| **Delimiter** | Default: comma. Can be tab, semicolon, etc. |
| **Has header row** | Skip first row if it's a header |

### Optional Fields

| Field | Description |
|---|---|
| **Caching enabled** | Cache to Redis for correlation without creating events |
| **Auto publish** | Auto-publish events created from this feed |
| **Delta merge** | Keep only latest attributes; soft-delete old ones |
| **Filter rules** | Allow/block specific tags or organisations |
| **Tag** | Apply this tag to all events from this feed |
| **Override IDS flag** | Force IDS flag on all attributes |

### Example: Adding abuse.ch URLhaus MISP Feed

```
Name:         URLhaus MISP Feed
Provider:     abuse.ch
Enabled:      Yes
Caching:      Yes
Input Source: Network
URL:          https://urlhaus.abuse.ch/downloads/misp/
Feed format:  MISP
Distribution: Your organisation only
Tag:          tlp:white
```

---

## 4. Default Feeds — Load and Enable

MISP ships with 80+ pre-defined public feeds.

**Step 1 — Load metadata:**
```
Sync Actions → List Feeds → Load default feed metadata (side menu)
```
This reads `app/files/feed-metadata/defaults.json` and creates feed entries without modifying any you've customised.

**Step 2 — Enable specific feeds:**
- Tick "Enabled" column for each feed you want fetched
- Tick "Caching" for feeds you want cached (for correlation) without creating events
- Save

**Recommendation:** Enable caching on all feeds, but only enable full fetching for high-quality curated feeds. Caching allows IOC lookup/correlation without database bloat.

---

## 5. Default Feed List (Selected)

| Feed Name | Format | Provider | URL |
|---|---|---|---|
| CIRCL OSINT Feed | MISP | CIRCL | https://www.circl.lu/doc/misp/feed-osint |
| DigitalSide Threat-Intel | MISP | DigitalSide | https://osint.digitalside.it/Threat-Intel/digitalside-misp-feed/ |
| MalwareBazaar MISP | MISP | abuse.ch | https://bazaar.abuse.ch/downloads/misp/ |
| URLhaus MISP | MISP | abuse.ch | https://urlhaus.abuse.ch/downloads/misp/ |
| Threatfox MISP | MISP | abuse.ch | https://threatfox.abuse.ch/downloads/misp/ |
| Botvrij.eu | MISP | Botvrij | https://www.botvrij.eu/data/feed-osint |
| Infoblox TI | MISP | Infoblox | https://raw.githubusercontent.com/infobloxopen/threat-intelligence/main/indicators/misp |
| Feodo IP Blocklist | CSV | abuse.ch | https://feodotracker.abuse.ch/downloads/ipblocklist.csv |
| URLhaus CSV | CSV | abuse.ch | https://urlhaus.abuse.ch/downloads/csv_recent/ |
| Threatfox CSV | CSV | abuse.ch | https://threatfox.abuse.ch/export/csv/recent/ |
| AlienVault Reputation | CSV | AlienVault | https://reputation.alienvault.com/reputation.generic |
| Emerging Threats Compromised IPs | CSV | Proofpoint | https://rules.emergingthreats.net/blockrules/compromised-ips.txt |
| abuse.ch SSL Blacklist | CSV | abuse.ch | https://sslbl.abuse.ch/blacklist/sslblacklist.csv |
| DGA Feed (High Confidence) | CSV | Bambenek | https://osint.bambenekconsulting.com/feeds/dga-feed-high.csv |
| Blocklist.de | Freetext | blocklist.de | https://lists.blocklist.de/lists/all.txt |
| Greensnow | CSV | greensnow.co | https://blocklist.greensnow.co/greensnow.txt |
| PhishTank | CSV | PhishTank | https://data.phishtank.com/data/online-valid.csv |
| OpenPhish | Freetext | OpenPhish | https://raw.githubusercontent.com/openphish/public_feed/refs/heads/main/feed.txt |
| Tor ALL Nodes | CSV | dan.me.uk | https://www.dan.me.uk/torlist/ |
| Tor Exit Nodes | CSV | dan.me.uk | https://www.dan.me.uk/torlist/?exit |

Full list in MISP UI or at https://www.misp-project.org/feeds/

---

## 6. Caching Feeds

Caching downloads feed content to Redis for **correlation without creating database events**.

```
Sync Actions → List Feeds → Cache Feeds (side menu)
```

Options:
- **Cache all feeds** — both MISP and CSV/freetext
- **Cache MISP format feeds only**
- **Cache freetext/CSV feeds only**

**Check cache content:**
```
Sync Actions → List Feeds → Search Feed Caches (side menu)
```
Enter an IP/domain/hash to see which feeds contain it.

**Cache via API:**
```bash
curl -X GET -H "Authorization: YOUR_API_KEY" \
  https://your-misp/feeds/cacheFeeds/all
```

---

## 7. Fetching Feeds into Events

Fetching creates/updates MISP events in the database from feed content.

**UI:** Sync Actions → List Feeds → Fetch All Feeds  
Or fetch individual feeds using the fetch icon per feed row.

**Via API:**
```bash
# Fetch all enabled feeds
curl -X GET -H "Authorization: YOUR_API_KEY" \
  https://your-misp/feeds/fetchAllFeeds

# Fetch a single feed (by ID)
curl -X GET -H "Authorization: YOUR_API_KEY" \
  https://your-misp/feeds/fetchFromFeed/1
```

**Via CakePHP console (bare metal):**
```bash
sudo -u www-data /var/www/MISP/app/Console/cake Server fetchFeed all
sudo -u www-data /var/www/MISP/app/Console/cake Server fetchFeed 1  # feed ID
```

---

## 8. Creating a Custom Feed (Publish Your Own)

You can publish a MISP-format feed from your instance so other MISP instances can subscribe.

### Option A — Built-in MISP Feed Publishing (Freetext/CSV)

1. Create events with your IOCs and publish them (distribution = All communities)
2. Other instances can add your MISP instance as a Feed:
   ```
   URL:    https://your-misp/feeds/generateFeedFiles/metadata
   Format: MISP
   ```
   They then authenticate with a sync user from your instance.

### Option B — Static File Feed (Host Anywhere)

Generate MISP-format feed files:

```bash
# Install PyMISP
pip install pymisp

# Python script to generate feed files
from pymisp import PyMISP, MISPEvent
import json, os

misp = PyMISP('https://your-misp', 'API_KEY', ssl=False)

output_dir = '/var/www/html/my-feed/'
os.makedirs(output_dir, exist_ok=True)

manifest = {}
events = misp.search(tags=['tlp:white'], published=True)

for e in events:
    event = e['Event']
    uuid = event['uuid']
    # Write each event as JSON
    with open(f"{output_dir}{uuid}.json", 'w') as f:
        json.dump(e, f)
    manifest[uuid] = {
        'Orgc': event.get('Orgc', {}),
        'Tag': event.get('Tag', []),
        'info': event['info'],
        'date': event['date'],
        'analysis': event['analysis'],
        'threat_level_id': event['threat_level_id'],
        'timestamp': event['timestamp'],
        'uuid': uuid,
    }

# Write manifest
with open(f"{output_dir}manifest.json", 'w') as f:
    json.dump(manifest, f)

print(f"Feed generated: {len(manifest)} events")
```

Subscribers configure:
```
URL:    https://your-server/my-feed/   (must be reachable)
Format: MISP
```

### Option C — CSV Feed from a Script

Create a Python/Bash script that outputs one IOC per line:
```bash
#!/bin/bash
# outputs IPs, one per line
echo "1.2.3.4"
echo "5.6.7.8"
```

Host the output as a text file; configure subscriber with:
```
URL:    https://your-server/blocklist.txt
Format: CSV or Freetext
Column: 0 (first column)
```

---

## 9. Feed Configuration Reference

**Export/Import feed metadata (share feed config between instances):**

```
Sync Actions → List Feeds → Export feeds as JSON   # export
Sync Actions → List Feeds → Import feeds from JSON # import
```

This lets you share your curated feed list with partner instances.

**Feed metadata JSON structure:**
```json
{
  "name": "My Custom Feed",
  "provider": "My Org",
  "url": "https://feed.example.com/feed/",
  "enabled": true,
  "caching_enabled": true,
  "distribution": 0,
  "source_format": "misp",
  "input_source": "network",
  "rules": "",
  "tag_id": null,
  "override_ids": false,
  "delta_merge": false,
  "publish": false,
  "orgc_id": null,
  "fixed_event": false,
  "target_event": null
}
```

---

## 10. Feed Overlap Analysis

Shows a matrix of how much data is duplicated between feeds.

**UI:** Sync Actions → List Feeds → Feed Overlap Analysis (side menu)

Use this to:
- Identify redundant feeds (high overlap → consider disabling one)
- Find the most unique feed sources
- Justify feed selection decisions

---

## 11. Scheduling Feed Fetches (Cron)

**Via MISP scheduled tasks (UI):**
Administration → Jobs → Scheduled Tasks

Configure fetch frequency per feed (15 min, hourly, daily, weekly).

**Via cron (bare metal):**
```bash
# Edit www-data crontab
sudo crontab -u www-data -e

# Fetch all feeds every hour
0 * * * * /var/www/MISP/app/Console/cake Server fetchFeed all > /dev/null 2>&1

# Cache all feeds every 15 minutes
*/15 * * * * /var/www/MISP/app/Console/cake Server cacheServerAndFeeds all > /dev/null 2>&1
```

**Via API scheduled job:**
```bash
# Schedule via MISP's internal scheduler
curl -X POST -H "Authorization: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"job_id": "fetchFeeds", "frequency_minutes": 60}' \
  https://your-misp/jobs/scheduleJob
```

---

## 12. Troubleshooting Feeds

| Symptom | Cause | Fix |
|---|---|---|
| Feed shows "Fetch failed" | URL unreachable or cert error | Check connectivity from MISP server; add CA to trust store |
| Feed fetches but creates no events | Distribution=0 and no publishing | Change distribution or enable auto-publish |
| Cache search returns no results | Cache not populated | Run "Cache all feeds" manually |
| Workers not processing feeds | Workers stopped | Restart workers (see configuration.md) |
| MISP-format feed shows manifest error | Invalid JSON | Validate manifest.json at feed URL |
| CSV feed wrong attribute type | Wrong column or no type mapping | Reconfigure value column; MISP auto-detects type from value |

For detailed troubleshooting → see `troubleshooting.md`
