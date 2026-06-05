# MISP External Connectors Reference

Sources:
- Sentinel: https://github.com/cudeso/misp2sentinel · https://learn.microsoft.com/en-us/azure/sentinel/data-connectors/misp2sentinel
- Palo Alto: https://github.com/MISP/MISP/issues/6066
- FortiGate: https://docs.fortinet.com/document/fortigate/
- Splunk: https://splunkbase.splunk.com
- Elastic: https://www.misp-project.org/2024/04/05/elastic-misp-docker.html/
- MISP connectors page: https://www.circl.lu/doc/misp/connectors/

---

## Table of Contents

1. [Microsoft Sentinel (misp2sentinel)](#1-microsoft-sentinel-misp2sentinel)
2. [Palo Alto Networks (External Dynamic List)](#2-palo-alto-networks-external-dynamic-list)
3. [FortiGate (Fabric Connector Threat Feed)](#3-fortigate-fabric-connector-threat-feed)
4. [Check Point](#4-check-point)
5. [Splunk (MISP for Splunk App)](#5-splunk-misp-for-splunk-app)
6. [Elastic Stack (SIEM)](#6-elastic-stack-siem)
7. [QRadar](#7-qradar)
8. [Generic STIX / TAXII Push](#8-generic-stix--taxii-push)
9. [ZeroMQ Real-Time Streaming](#9-zeromq-real-time-streaming)
10. [Network Firewall via MISP Text Exports (Generic)](#10-network-firewall-via-misp-text-exports-generic)

---

## 1. Microsoft Sentinel (misp2sentinel)

**Official repo:** https://github.com/cudeso/misp2sentinel  
**Microsoft docs:** https://learn.microsoft.com/en-us/azure/sentinel/data-connectors/misp2sentinel

Pushes MISP IOCs as threat intelligence indicators into Microsoft Sentinel using the Upload Indicators API.

### Prerequisites

- Azure App Registration with **Microsoft Sentinel Contributor** role on the Log Analytics workspace
- Python 3.8+ environment (or Azure Function)
- MISP API key
- `misp-stix` library (for STIX conversion)

### Step 1 — Azure App Registration

1. Go to **Azure Portal → Azure Active Directory → App registrations → New registration**
2. Enter a name (e.g., `MISP2Sentinel`) and click **Register**
3. Note down:
   - **Application (client) ID**
   - **Directory (tenant) ID**
4. Under **Manage → Certificates & secrets → New client secret**
   - Set an expiry, click **Add**, **copy the secret value immediately**

### Step 2 — Assign Sentinel Contributor Role

1. Go to your **Log Analytics workspace**
2. **Access control (IAM) → Add role assignment**
3. Role: **Microsoft Sentinel Contributor** → Next
4. Members: **User, group, or service principal** → search for your app → select it
5. **Review + assign**
6. Note your **Workspace ID** (from workspace Overview page)

### Step 3 — Install Sentinel Data Connector

1. Go to **Microsoft Sentinel → Content hub**
2. Search for **MISP2Sentinel** → click **Install/Update**

### Step 4 — Install and Configure misp2sentinel

```bash
git clone https://github.com/cudeso/misp2sentinel.git
cd misp2sentinel

python3 -m venv sentinel
source sentinel/bin/activate          # Linux/Mac
# OR: sentinel\Scripts\activate       # Windows

pip install -r requirements.txt
cp config.py.default config.py
```

**Edit `config.py`:**

```python
# === MISP Settings ===
misp_key    = 'YOUR_MISP_API_KEY'
misp_domain = 'https://your-misp.example.com'
misp_verifycert = False  # set True with valid cert

# === Azure / Sentinel Settings ===
ms_auth = {
    'tenant'       : 'YOUR_DIRECTORY_TENANT_ID',
    'client_id'    : 'YOUR_APPLICATION_CLIENT_ID',
    'client_secret': 'YOUR_CLIENT_SECRET_VALUE',
    'new_upload_api': True,
    'scope'        : 'https://management.azure.com/.default',
    'workspace_id' : 'YOUR_LOG_ANALYTICS_WORKSPACE_ID',
}

ms_api_version      = "2024-02-01-preview"
ms_max_indicators_request = 100
ms_max_requests_minute    = 100

# === Filter: which MISP events to push ===
misp_event_filters = {
    "published"           : 1,
    "tags"                : ["workflow:state=\"complete\""],
    "enforceWarninglist"  : True,
    "includeEventTags"    : True,
    "publish_timestamp"   : "14d",   # events published in last 14 days
}

# === Indicator Expiry ===
days_to_expire        = 50
days_to_expire_start  = "valid_from"  # or "modified"
days_to_expire_ignore_misp_last_seen = True

# Per-type expiry override (optional)
days_to_expire_mapping = {
    "ipv4-addr"   : 14,
    "ipv6-addr"   : 14,
    "domain-name" : 30,
    "url"         : 30,
    "file:hashes" : 90,
}

# === Other ===
sourcesystem     = "MISP"
default_confidence = 50       # 0–100
verbose_log      = False
log_file         = "misp2sentinel.log"
dry_run          = False      # set True to test without writing to Sentinel
```

### Step 5 — Run

```bash
# Standard run
python script.py

# Process a single event
python script.py --uuid EVENT_UUID

# Dry run (preview only, no Sentinel writes)
python script.py --dry-run

# Delete outdated indicators from Sentinel
python script.py --delete-outdated-indicators

# Verify config
python check-config.py
```

### Step 6 — Schedule

```bash
# Linux cron — run hourly
0 * * * * cd /opt/misp2sentinel && sentinel/bin/python script.py >> /var/log/misp2sentinel.log 2>&1
```

**Windows Task Scheduler batch script (`run_misp2sentinel.bat`):**
```batch
cd C:\misp2sentinel
sentinel\Scripts\python.exe script.py
```

### Network Requirements

Outbound HTTPS to:
- `login.microsoftonline.com`
- `api.ti.sentinel.azure.com`
- `management.azure.com`
- Your MISP instance

### Optional — Azure Key Vault

Store secrets in Key Vault instead of config.py:
```bash
export key_vault_name="your-vault-name"
# The script will read MISP-Key and ClientSecret from the vault
```

### Optional — Azure Function Deployment

Deploy as an Azure Function instead of running on a server. See the `azure-function/` directory in the repo. Configure the same environment variables as config.py settings.

---

## 2. Palo Alto Networks (External Dynamic List)

MISP can serve IOC lists as plain text URLs that Palo Alto EDL can consume directly — no plugin required.

### How MISP Exports Text Lists

MISP has built-in text export endpoints:

```
# All IDS-flagged IPs (src + dst)
https://your-misp/events/text/download/ip-src/null/null/null/1
https://your-misp/events/text/download/ip-dst/null/null/null/1

# Domains
https://your-misp/events/text/download/domain/null/null/null/1

# URLs
https://your-misp/events/text/download/url/null/null/null/1
```

**URL format:**
```
/events/text/download/{type}/{event_id}/{tags}/{tag}/{to_ids}/{from_timestamp}
```
Use `null` for optional parameters.

**With tag filter (e.g., only tlp:green IPs):**
```
https://your-misp/events/text/download/ip-dst/null/tlp:green/null/1
```

### Configure Palo Alto EDL

1. **Panorama/Firewall UI:** Objects → External Dynamic Lists → Add
2. Set:
   - **Type:** IP List (or Domain List, URL List)
   - **Source:** `https://your-misp/events/text/download/ip-dst/null/null/null/1`
   - **Client Authentication:** Configure basic auth with a MISP user's credentials, or create a read-only MISP user and use API key as password
3. Set **Refresh Interval:** every hour or as needed
4. **Verify list:** click "Test Source URL"

### Create Security Policy Using EDL

After creating the EDL:
1. Policies → Security → Add Rule
2. In **Destination:** select your EDL list
3. **Action:** Deny / Drop
4. Commit

### Authentication for EDL (MISP Side)

MISP's text export URLs **require authentication by default**. Options:

**Option 1 — API key as Bearer token (preferred):**
Palo Alto supports custom headers in EDL — set `Authorization: YOUR_API_KEY`

**Option 2 — Create a read-only MISP user:**
Create a user with read-only role, use basic auth on the EDL URL.

**Option 3 — Publish a public feed:**
Set distribution of events to "All communities" and configure MISP to allow anonymous access to the text export.

---

## 3. FortiGate (Fabric Connector Threat Feed)

FortiGate can natively consume plain-text IP or domain blocklists via **Security Fabric → Fabric Connectors → Threat Feeds**.

### Step 1 — Prepare MISP Text Export URL

Use the same MISP text export endpoint:
```
IP list:     https://your-misp/events/text/download/ip-dst/null/null/null/1
Domain list: https://your-misp/events/text/download/domain/null/null/null/1
```

### Step 2 — Add Fabric Connector in FortiGate

**GUI:** Security Fabric → Fabric Connectors → Create New → Threat Feeds

| Field | Value |
|---|---|
| Name | MISP-IP-Blocklist |
| Type | IP Address (or Domain Name, URL) |
| URI of External Resource | https://your-misp/events/text/download/ip-dst/null/null/null/1 |
| HTTP Basic Authentication | If MISP requires auth, enter credentials |
| Status | Enable |
| Refresh Rate | Every 5 minutes (or as needed) |

**CLI alternative:**
```bash
config system external-resource
    edit "MISP-IP-Blocklist"
        set type address
        set resource "https://your-misp/events/text/download/ip-dst/null/null/null/1"
        set refresh-rate 5
        set status enable
        set username "misp-readonly"
        set password "api-key-or-password"
    next
end
```

### Step 3 — Use in Firewall Policy

```bash
config firewall policy
    edit 1
        set name "Block-MISP-IPs"
        set srcintf "any"
        set dstintf "any"
        set action deny
        set dstaddr "MISP-IP-Blocklist"
        set schedule "always"
        set service "ALL"
    next
end
```

### VDOM Support (FortiOS 7.0+)

Fabric Connectors can be configured per-VDOM in FortiOS 7.0+. Configure within the desired VDOM context.

---

## 4. Check Point

### Using MISP Text Exports with Check Point Threat Feeds

**Check Point R81.20+ supports external feeds (Indicator Feeds):**

1. **SmartConsole → Threat Prevention → Custom Feeds**
2. Add new feed:
   - URL: `https://your-misp/events/text/download/ip-dst/null/null/null/1`
   - Type: IP Address
   - Refresh: Hourly

### Check Point with MISP via Cortex XSOAR

The most complete Check Point / MISP integration uses Palo Alto Cortex XSOAR (formerly Demisto) as middleware:
- XSOAR has native connectors for both MISP and Check Point
- Automate: fetch IOCs from MISP → push to Check Point SmartCenter via CLI/API

---

## 5. Splunk (MISP for Splunk App)

**App:** Splunk App for MISP — available on Splunkbase  
**GitHub:** https://github.com/remg427/misp42splunk

### Install

```bash
# In Splunk: Apps → Browse More Apps → search "MISP"
# Install: misp42splunk
```

Or manually:
```bash
# Download from Splunkbase
# Upload to $SPLUNK_HOME/etc/apps/
tar -xzf misp42splunk*.tgz -C $SPLUNK_HOME/etc/apps/
# Restart Splunk
```

### Configure MISP Server in Splunk

1. **Splunk → Settings → Data Inputs → MISP data input**
2. Add MISP instance:
   - MISP URL
   - API Key
   - Verify SSL: Yes/No

Or via `misp.conf`:
```ini
[misp_settings]
misp_url = https://your-misp
misp_key = YOUR_API_KEY
misp_verifycert = false
```

### Splunk SPL Commands

```spl
| mispgetevent misp_instance=default eventid=1234
| misp misp_instance=default type="ip-dst" value="1.2.3.4"
| mispgetioc misp_instance=default tags="tlp:green" type="ip-dst"
```

### Push Splunk Alerts to MISP

Configure an alert action in Splunk to create MISP events when a Splunk alert fires.

---

## 6. Elastic Stack (SIEM)

**Official tutorial:** https://www.misp-project.org/2024/04/05/elastic-misp-docker.html/

### Logstash MISP Input Plugin

```ruby
# logstash/pipeline/misp.conf
input {
  misp {
    url            => "https://your-misp"
    key            => "YOUR_API_KEY"
    verify_ssl     => false
    add_field      => { "[@metadata][type]" => "misp" }
    # Pull events modified in last 24 hours
    filters        => { "timestamp" => "1d" }
    interval       => 3600   # seconds between pulls
  }
}

output {
  elasticsearch {
    hosts => ["https://elasticsearch:9200"]
    index => "misp-threat-intel-%{+YYYY.MM}"
  }
}
```

### Elastic Threat Intelligence Integration

Elastic's **Threat Intelligence module** natively supports MISP:
1. Go to **Fleet → Integrations → search "Threat Intelligence"**
2. Add **MISP** integration
3. Configure: MISP URL, API Key, filters

---

## 7. QRadar

**IBM QRadar supports MISP via the QRadar MISP app** (IBM App Exchange).

### Setup

1. **QRadar → Admin → Extensions Management → Add Extension**
2. Install the MISP app
3. Configure:
   - MISP URL
   - API Key
4. Schedule automatic IOC pulls

### Manual Integration via STIX/TAXII

QRadar supports TAXII feeds. MISP can act as a TAXII server via `misp-stix`:
```bash
# Start MISP TAXII server
# (requires misp-stix and taxii2-server packages)
pip install misp-stix taxii2-server
```

Configure QRadar to pull from:
```
TAXII URL: https://your-misp/taxii2/
```

---

## 8. Generic STIX / TAXII Push

For any SIEM or TIP that supports STIX 2.1 / TAXII 2.1:

### Export STIX from MISP

```bash
# Export recent events as STIX 2.1
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"returnFormat":"stix2", "publish_timestamp":"7d", "tags":["tlp:white"]}' \
  https://your-misp/events/restSearch > export.stix2.json
```

### PyMISP → STIX

```python
from pymisp import PyMISP
from pymisp.tools import MISPtoSTIX21

misp = PyMISP('https://your-misp', 'API_KEY', ssl=False)
event = misp.get_event(1234, pythonify=True)
stix_package = MISPtoSTIX21.from_misp(event)
print(stix_package.serialize(pretty=True))
```

---

## 9. ZeroMQ Real-Time Streaming

MISP publishes events in real time over ZeroMQ. Consume from any script or SIEM.

**Enable in MISP:**
```
Administration → Server Settings → Plugin → ZeroMQ
  Plugin.ZeroMQ_enable         = true
  Plugin.ZeroMQ_host           = 127.0.0.1
  Plugin.ZeroMQ_port           = 50000
  Plugin.ZeroMQ_topic_prefix   = misp_json
  Plugin.ZeroMQ_include_attachments = false
```

**Subscribe in Python:**
```python
import zmq, json

context = zmq.Context()
socket = context.socket(zmq.SUB)
socket.connect("tcp://your-misp:50000")
socket.setsockopt_string(zmq.SUBSCRIBE, "misp_json")

while True:
    topic, msg = socket.recv_multipart()
    data = json.loads(msg)
    print(data)  # process event / attribute / sighting
```

**Message types:**
- `misp_json_event` — event published/updated
- `misp_json_attribute` — attribute added/updated
- `misp_json_sighting` — new sighting recorded
- `misp_json_audit` — audit log entries

---

## 10. Network Firewall via MISP Text Exports (Generic)

This covers any firewall/proxy that can consume a plain-text IP or domain blocklist.

### MISP Text Export Endpoints

```
# IP (to_ids=1 means IDS-flagged only)
https://your-misp/events/text/download/ip-dst/null/null/null/1
https://your-misp/events/text/download/ip-src/null/null/null/1

# Domains
https://your-misp/events/text/download/domain/null/null/null/1

# URLs
https://your-misp/events/text/download/url/null/null/null/1

# MD5 hashes
https://your-misp/events/text/download/md5/null/null/null/1

# Filter by tag
https://your-misp/events/text/download/ip-dst/null/tlp:green/null/1

# Filter by event ID
https://your-misp/events/text/download/ip-dst/1234/null/null/1
```

### Pull via Cron Script

```bash
#!/bin/bash
# pull_misp_blocklist.sh
API_KEY="YOUR_API_KEY"
MISP_URL="https://your-misp"
OUTPUT="/etc/firewall/misp-blocklist.txt"

curl -k -s \
  -H "Authorization: $API_KEY" \
  "${MISP_URL}/events/text/download/ip-dst/null/null/null/1" \
  -o "$OUTPUT"

# Reload firewall (adjust for your platform)
# ipset flush MISP_BLOCK
# while read ip; do ipset add MISP_BLOCK $ip; done < "$OUTPUT"
```

### Linux iptables / ipset Integration

```bash
# Create ipset
ipset create MISP_BLOCK hash:net

# Add rule to iptables
iptables -I INPUT -m set --match-set MISP_BLOCK src -j DROP
iptables -I FORWARD -m set --match-set MISP_BLOCK dst -j DROP

# Update ipset from MISP (in cron)
ipset flush MISP_BLOCK
while IFS= read -r ip; do
  [[ "$ip" =~ ^#.*$ ]] && continue
  [[ -z "$ip" ]] && continue
  ipset add MISP_BLOCK "$ip" 2>/dev/null
done < /etc/firewall/misp-blocklist.txt
```
