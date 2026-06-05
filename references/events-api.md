# MISP Events, Attributes & API Reference

Source: https://github.com/MISP/misp-book/blob/main/automation/README.md
        https://www.misp-project.org/openapi/
        https://github.com/MISP/PyMISP

---

## Table of Contents

1. [Data Model Overview](#1-data-model-overview)
2. [Creating Events (UI)](#2-creating-events-ui)
3. [Attribute Types Reference](#3-attribute-types-reference)
4. [MISP Objects](#4-misp-objects)
5. [Tags, Taxonomies & Galaxies](#5-tags-taxonomies--galaxies)
6. [REST API — Authentication](#6-rest-api--authentication)
7. [REST API — Events](#7-rest-api--events)
8. [REST API — Attributes](#8-rest-api--attributes)
9. [REST API — Search](#9-rest-api--search)
10. [REST API — Export Formats](#10-rest-api--export-formats)
11. [PyMISP — Python Library](#11-pymisp--python-library)
12. [Warninglists](#12-warninglists)
13. [Sightings](#13-sightings)

---

## 1. Data Model Overview

```
Event (threat report / incident)
  ├── info          (title/description)
  ├── date          (YYYY-MM-DD)
  ├── threat_level  (1=High, 2=Medium, 3=Low, 4=Undefined)
  ├── analysis      (0=Initial, 1=Ongoing, 2=Complete)
  ├── distribution  (0=Org only → 4=All communities)
  ├── published     (true/false)
  ├── Attributes[]  (individual IOCs)
  ├── Objects[]     (structured groups of attributes)
  ├── Tags[]        (taxonomy labels)
  └── RelatedEvents[]
```

---

## 2. Creating Events (UI)

**UI path:** Add Event (top menu)

### Required Fields

| Field | Options |
|---|---|
| Date | YYYY-MM-DD (defaults to today) |
| Distribution | 0 Your org only · 1 Community · 2 Connected · 3 All · 4 Sharing group |
| Threat Level | 1 High · 2 Medium · 3 Low · 4 Undefined |
| Analysis | 0 Initial · 1 Ongoing · 2 Complete |
| Event info | Title/description |

### Adding Attributes to an Event

1. Open the event
2. Click **+ Add Attribute** or use the bulk **Quick Add Attributes** (for free-text parsing)
3. Fill in: **Category**, **Type**, **Value**, **IDS** flag (whether to use for detection)

### Free-text Attribute Import

On the event page: **Populate from → Free-text import**
- Paste bulk IOCs (mixed types)
- MISP auto-detects types (IP, domain, hash, URL, email)
- Review and confirm suggested attribute mappings

---

## 3. Attribute Types Reference

### Network

| Type | Example Value |
|---|---|
| `ip-src` | 1.2.3.4 |
| `ip-dst` | 1.2.3.4 |
| `ip-src\|port` | 1.2.3.4\|443 |
| `ip-dst\|port` | 1.2.3.4\|443 |
| `domain` | evil.com |
| `hostname` | malware.evil.com |
| `url` | https://evil.com/payload.exe |
| `domain\|ip` | evil.com\|1.2.3.4 |
| `AS` | AS12345 |

### File / Hashes

| Type | Example Value |
|---|---|
| `md5` | d41d8cd98f00b204e9800998ecf8427e |
| `sha1` | da39a3ee5e6b4b0d3255bfef95601890afd80709 |
| `sha256` | e3b0c44298fc1c149afb... |
| `filename` | malware.exe |
| `filename\|md5` | malware.exe\|d41d8cd... |
| `filename\|sha256` | malware.exe\|e3b0c... |
| `ssdeep` | fuzzy hash value |
| `tlsh` | T1... |

### Email

| Type | Description |
|---|---|
| `email-src` | Sender address |
| `email-dst` | Recipient address |
| `email-subject` | Email subject line |
| `email-body` | Email body content |
| `email-header` | Raw email header |
| `email-attachment` | Attachment filename |

### Malware / Code

| Type | Description |
|---|---|
| `mutex` | Mutex/named pipe name |
| `regkey` | Registry key path |
| `regkey\|value` | Registry key and its value |
| `yara` | YARA rule content |
| `snort` | Snort rule |
| `sigma` | Sigma rule |
| `pattern-in-file` | String pattern |

### Other

| Type | Description |
|---|---|
| `vulnerability` | CVE number |
| `link` | Reference URL |
| `comment` | Free-text note |
| `text` | Free-text data |
| `phone-number` | Telephone number |
| `btc` | Bitcoin address |

---

## 4. MISP Objects

Objects are **structured groups of attributes** that model real-world entities.

### Common Object Types

| Object | Attributes Included |
|---|---|
| `file` | filename, md5, sha1, sha256, ssdeep, size, path |
| `domain-ip` | domain, ip |
| `url` | url, domain, ip, port, first-seen |
| `email` | from, to, subject, body, attachment |
| `network-traffic` | src-ip, dst-ip, src-port, dst-port, protocol |
| `pe` | PE sections, compilation timestamp, imphash |
| `x509` | Certificate fields |
| `sandbox-report` | Sandbox name, task UUID, analysis report URL |
| `http-request` | Method, URI, headers, user-agent |

### Adding an Object (UI)

Event page → **Add Object** → select template → fill in attributes

### Adding an Object (API)

```bash
curl -X POST -H "Authorization: YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "domain-ip",
    "meta-category": "network",
    "Attribute": [
      {"object_relation": "domain", "type": "domain", "value": "evil.com"},
      {"object_relation": "ip",     "type": "ip-dst", "value": "1.2.3.4"}
    ]
  }' \
  https://your-misp/objects/add/EVENT_ID
```

---

## 5. Tags, Taxonomies & Galaxies

### Tags

Apply tags to events and attributes:
- **UI:** Click the tag icon on any event/attribute
- Common tags: `tlp:red`, `tlp:amber`, `tlp:green`, `tlp:white`, `tlp:clear`

### Taxonomies

Taxonomies are pre-defined controlled vocabularies.

**Load taxonomies:**
```
Administration → Taxonomies → Update Taxonomies (loads from MISP taxonomy repo)
```

**Common taxonomies:**
- `tlp` — Traffic Light Protocol (red/amber/green/white/clear)
- `misp-workflow` — Workflow states (complete, incomplete)
- `PAP` — Permissible Actions Protocol
- `veris` — VERIS framework tags
- `kill-chain` — Cyber kill chain stages
- `coa` — Courses of action
- `admiralty-scale` — Source reliability (A–F) and information credibility (1–6)

### Galaxies / MITRE ATT&CK

Galaxies attach threat actor profiles, malware families, and ATT&CK techniques to events.

**Load galaxy clusters:**
```
Administration → Galaxies → Update Galaxies
```

**Apply ATT&CK to an event:**
Event page → Add Tag → Galaxy → MITRE ATT&CK → select technique

---

## 6. REST API — Authentication

```bash
# Required headers for all API calls:
Authorization: YOUR_API_KEY
Accept: application/json
Content-Type: application/json   # required for POST/PUT
```

**Get your API key:**
My Profile → Auth keys → Add authentication key

**Test connectivity:**
```bash
curl -k \
  -H "Authorization: YOUR_API_KEY" \
  -H "Accept: application/json" \
  https://your-misp/events/index
```

---

## 7. REST API — Events

### List all events
```bash
curl -k -H "Authorization: API_KEY" -H "Accept: application/json" \
  https://your-misp/events/index
```

### Get specific event
```bash
# By ID
curl -k -H "Authorization: API_KEY" \
  https://your-misp/events/view/1234

# By UUID
curl -k -H "Authorization: API_KEY" \
  https://your-misp/events/view/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

### Create event
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "Event": {
      "date": "2025-01-15",
      "threat_level_id": "2",
      "info": "Phishing campaign targeting finance sector",
      "analysis": "1",
      "distribution": "1",
      "published": false
    }
  }' \
  https://your-misp/events/add
```

### Update event
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"Event": {"info": "Updated title"}}' \
  https://your-misp/events/edit/EVENT_ID
```

### Publish event
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  https://your-misp/events/publish/EVENT_ID
```

### Delete event
```bash
curl -k -X DELETE \
  -H "Authorization: API_KEY" \
  https://your-misp/events/delete/EVENT_ID
```

### Add tag to event
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"event": "EVENT_ID", "tag": "tlp:green"}' \
  https://your-misp/events/addTag
```

---

## 8. REST API — Attributes

### Add attribute to event
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "value": "1.2.3.4",
    "category": "Network activity",
    "type": "ip-dst",
    "to_ids": true,
    "comment": "C2 server observed in sandbox"
  }' \
  https://your-misp/attributes/add/EVENT_ID
```

### Bulk add attributes
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "Attribute": [
      {"value": "1.2.3.4",    "type": "ip-dst",  "category": "Network activity", "to_ids": true},
      {"value": "evil.com",   "type": "domain",   "category": "Network activity", "to_ids": true},
      {"value": "abc123...", "type": "sha256",   "category": "Payload delivery",  "to_ids": true}
    ]
  }' \
  https://your-misp/attributes/add/EVENT_ID
```

### Update attribute
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"Attribute": {"comment": "Updated comment", "to_ids": false}}' \
  https://your-misp/attributes/edit/ATTRIBUTE_ID
```

### Delete attribute (soft delete)
```bash
curl -k -X DELETE \
  -H "Authorization: API_KEY" \
  https://your-misp/attributes/delete/ATTRIBUTE_ID
```

---

## 9. REST API — Search

### restSearch (most powerful endpoint)

**Search attributes:**
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "returnFormat": "json",
    "value": "1.2.3.4",
    "type": "ip-dst",
    "to_ids": 1
  }' \
  https://your-misp/attributes/restSearch
```

**Search events:**
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "returnFormat": "json",
    "tags": {"OR": ["tlp:red", "tlp:amber"], "NOT": ["tlp:green"]},
    "timestamp": "7d",
    "published": 1
  }' \
  https://your-misp/events/restSearch
```

### Key restSearch Parameters

| Parameter | Description | Example |
|---|---|---|
| `returnFormat` | Output format | `json`, `xml`, `csv`, `suricata`, `snort`, `stix`, `stix2` |
| `value` | IOC value (wildcard: `%evil%`) | `"1.2.3.4"` |
| `type` | Attribute type | `"ip-dst"`, `{"OR":["ip-src","ip-dst"]}` |
| `category` | Attribute category | `"Network activity"` |
| `tags` | Tag filters | `{"OR":["tlp:green"],"NOT":["tlp:red"]}` |
| `to_ids` | IDS flag filter | `1` (only IDS-flagged) |
| `timestamp` | Modified since | `"7d"`, `"24h"`, `1700000000` |
| `publish_timestamp` | Published since | `"7d"` |
| `eventid` | Specific event ID | `1234` |
| `limit` | Max results | `1000` |
| `page` | Pagination | `2` |
| `enforceWarninglist` | Exclude warninglist hits | `true` |
| `includeEventTags` | Include event-level tags | `true` |

---

## 10. REST API — Export Formats

### STIX 2.1 export
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"returnFormat": "stix2", "tags": ["tlp:white"]}' \
  https://your-misp/events/restSearch
```

### Suricata / Snort rules
```bash
# All IDS-flagged attributes as Suricata rules
https://your-misp/events/nids/suricata/download

# Filtered by tag
https://your-misp/events/nids/suricata/download/null/null/tlp:green
```

### Hash lists
```bash
# MD5 hashes
https://your-misp/events/hids/md5/download
# SHA1 hashes
https://your-misp/events/hids/sha1/download
```

### CSV export
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"returnFormat": "csv", "type": "ip-dst", "to_ids": 1}' \
  https://your-misp/attributes/restSearch
```

---

## 11. PyMISP — Python Library

**Install:**
```bash
pip install pymisp
```

### Basic Setup
```python
from pymisp import PyMISP, MISPEvent, MISPAttribute

misp = PyMISP(
    url='https://your-misp',
    key='YOUR_API_KEY',
    ssl=False,              # set True in production with valid cert
    debug=False
)
```

### Create an Event
```python
event = MISPEvent()
event.info = "Phishing campaign targeting finance"
event.distribution = 1        # This community
event.threat_level_id = 2     # Medium
event.analysis = 1            # Ongoing

# Add network attribute
attr = event.add_attribute('ip-dst', '1.2.3.4')
attr.to_ids = True
attr.comment = 'C2 server'

# Add file hash
event.add_attribute('sha256', 'abc123...def456',
                    category='Payload delivery', to_ids=True)

# Submit to MISP
result = misp.add_event(event)
event_id = result['Event']['id']
print(f"Created event ID: {event_id}")
```

### Add Object (domain-ip)
```python
from pymisp import MISPObject

obj = MISPObject('domain-ip')
obj.add_attribute('domain', value='evil.com',    to_ids=True)
obj.add_attribute('ip',     value='1.2.3.4',   to_ids=True)

event_result = misp.get_event(event_id, pythonify=True)
misp.add_object(event_result, obj)
```

### Search Attributes
```python
# Find events containing an IP
results = misp.search(
    controller='attributes',
    value='1.2.3.4',
    type_filter='ip-dst',
    to_ids=True,
    returnFormat='json'
)
for attr in results:
    print(attr['Attribute']['event_id'], attr['Attribute']['value'])
```

### Search Events by Tag + Timeframe
```python
events = misp.search(
    controller='events',
    tags=['tlp:white'],
    publish_timestamp='7d',
    pythonify=True
)
for e in events:
    print(e.id, e.info)
```

### Bulk Import from CSV
```python
import csv

event = MISPEvent()
event.info = "Bulk import from threat feed"
event.distribution = 0

with open('iocs.csv') as f:
    reader = csv.DictReader(f)
    for row in reader:
        event.add_attribute(row['type'], row['value'], to_ids=True)

misp.add_event(event)
```

### Tag an Event
```python
misp.tag(event_uuid, 'tlp:green')
```

### Publish an Event
```python
misp.publish(event_id, alert=False)
```

---

## 12. Warninglists

Warninglists are lists of known-safe values (RFC1918 IPs, localhost, CDN ranges, etc.) that MISP uses to flag false positives.

**Load/update warninglists:**
```
Administration → Warninglists → Update Warninglists
```

**Enforce in searches:**
```bash
-d '{"returnFormat":"json", "enforceWarninglist": true, ...}'
```

Attributes matching a warninglist get a yellow warning indicator in the UI.

---

## 13. Sightings

Sightings record when an IOC was actually observed ("I saw this IP in my environment").

**Add sighting (UI):** Attribute row → eye icon

**Add sighting (API):**
```bash
# Sighting by attribute UUID
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"uuid": "attribute-uuid", "type": "0"}' \
  https://your-misp/sightings/add

# Sighting types: 0=Sighting, 1=False positive, 2=Expiration
```

**PyMISP:**
```python
misp.add_sighting({'value': '1.2.3.4'})  # by value
misp.add_sighting({'uuid': 'attr-uuid'}) # by UUID
```
