# MISP Synchronization & Sharing Reference

Source: https://www.circl.lu/doc/misp/sharing/ · https://www.misp-project.org/communities/

---

## Table of Contents

1. [Distribution Levels (Recap)](#1-distribution-levels-recap)
2. [Adding a Sync Server](#2-adding-a-sync-server)
3. [Push Synchronization](#3-push-synchronization)
4. [Pull Synchronization](#4-pull-synchronization)
5. [Sharing Groups](#5-sharing-groups)
6. [Filtering What Syncs](#6-filtering-what-syncs)
7. [Sync via Cron / Scheduling](#7-sync-via-cron--scheduling)
8. [Joining Public MISP Communities](#8-joining-public-misp-communities)
9. [Sync Troubleshooting](#9-sync-troubleshooting)

---

## 1. Distribution Levels (Recap)

| Level | Label | Sharing Scope |
|---|---|---|
| 0 | Your organisation only | Never leaves your MISP |
| 1 | This community only | Only users on your MISP instance |
| 2 | Connected communities | Your MISP + directly synced servers |
| 3 | All communities | Propagates to all synced servers recursively |
| 4 | Sharing group | Only orgs defined in the sharing group |

---

## 2. Adding a Sync Server

You must set up a **sync user** on the remote MISP, then add it as a server on your MISP.

### Step 1 — On the Remote MISP (ServerA): Create Sync User

1. Log in to ServerA
2. **Administration → Add User**
3. Create a user with:
   - Role: **Sync user**
   - Organisation: The remote organisation (your org as seen from ServerA)
4. Note the user's **API key** (My Profile → Auth keys)

### Step 2 — On Your MISP (ServerB): Add the Server

**UI:** Sync Actions → List Servers → Add Server (side menu)

| Field | Value |
|---|---|
| Base URL | https://serverA.example.com |
| Instance name | Descriptive name |
| Remote organisation | The host org of ServerA |
| Authkey | The API key from the sync user on ServerA |
| Self-signed cert | Check if ServerA uses a self-signed cert |
| Push | Enable to push events from B → A |
| Pull | Enable to pull events from A → B |
| Push rules | Filters for what gets pushed |
| Pull rules | Filters for what gets pulled |

**After saving:** Use the **Test Connection** button to verify.

---

## 3. Push Synchronization

Push sends events from your MISP to the remote server.

**Events that qualify for push:**
- Distribution level ≥ 2 (Connected communities or All communities)
- Distribution level = 4 (Sharing group) AND remote org is in the sharing group

**Trigger push manually:**
```
Sync Actions → List Servers → push icon (for specific server)
```

**Via API:**
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  https://your-misp/servers/push/SERVER_ID
```

**Via CakePHP console (bare metal):**
```bash
sudo -u www-data /var/www/MISP/app/Console/cake Server push SERVER_ID
```

---

## 4. Pull Synchronization

Pull downloads events from the remote server to yours.

**Trigger pull manually:**
```
Sync Actions → List Servers → pull icon
```

**Via API:**
```bash
curl -k -X POST \
  -H "Authorization: API_KEY" \
  https://your-misp/servers/pull/SERVER_ID
```

**Via console:**
```bash
sudo -u www-data /var/www/MISP/app/Console/cake Server pull SERVER_ID
```

**Pull full (ignore timestamps, pull all):**
```bash
sudo -u www-data /var/www/MISP/app/Console/cake Server pull SERVER_ID full
```

---

## 5. Sharing Groups

Sharing groups define a **custom set of organisations** that can receive an event, regardless of distribution level.

### Create a Sharing Group

**UI:** Sync Actions → List Sharing Groups → Add Sharing Group

| Field | Description |
|---|---|
| Name | Group name |
| Releasability | Human-readable description of who can see data |
| Active | Enable/disable the group |
| Organisations | List of orgs that are members |
| Servers | MISP servers (for propagation) |
| Roaming | If true, event can be shared to all servers in the group |

### Add Orgs to Sharing Group

- Add your own org + all partner orgs that should receive this data
- If sharing across servers, add both the orgs AND the servers

### Use a Sharing Group on an Event

When creating/editing an event:
- Set **Distribution = Sharing Group**
- Select your sharing group from the dropdown

### Sharing Group via API

```bash
# List sharing groups
curl -k -H "Authorization: API_KEY" \
  https://your-misp/sharingGroups/index

# Create sharing group
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "SharingGroup": {
      "name": "FS-ISAC Partners",
      "releasability": "Retail banking partners only",
      "active": true,
      "roaming": false
    }
  }' \
  https://your-misp/sharingGroups/add

# Add org to sharing group
curl -k -X POST \
  -H "Authorization: API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"SharingGroupOrg": {"org_id": ORG_ID}}' \
  https://your-misp/sharingGroups/addOrg/SHARING_GROUP_ID/ORG_ID
```

---

## 6. Filtering What Syncs

### Push Rules (Server Config)

Restrict which events are pushed to a specific server.

**Accessible via:** Sync Actions → List Servers → Edit → Push Rules

Filters available:
- **Tags (OR):** Push only events with these tags
- **Tags (NOT):** Never push events with these tags
- **Organisation (OR):** Push only events from these orgs
- **Organisation (NOT):** Never push from these orgs

Example: Push only `tlp:green` and `tlp:white` events:
```json
{
  "tags": {"OR": ["tlp:green", "tlp:white"], "NOT": []}
}
```

### Pull Rules

Same concept — filter what you pull from the remote:
- Pull only events tagged `tlp:white`
- Exclude events from specific orgs

### Server-Level Filters (UI)

Each sync server config has separate push/pull rule sections with tag and org filters.

---

## 7. Sync via Cron / Scheduling

**Via MISP scheduled tasks:**
Administration → Jobs → Scheduled Tasks → configure sync frequency

**Via cron (bare metal):**
```bash
sudo crontab -u www-data -e

# Pull from all servers every hour
0 * * * * /var/www/MISP/app/Console/cake Server pull all >> /var/log/misp-sync.log 2>&1

# Push to all servers every 30 minutes
*/30 * * * * /var/www/MISP/app/Console/cake Server push all >> /var/log/misp-sync.log 2>&1
```

**Push/pull to specific server (by ID):**
```bash
# Replace N with server ID
/var/www/MISP/app/Console/cake Server pull N
/var/www/MISP/app/Console/cake Server push N
```

---

## 8. Joining Public MISP Communities

Public communities run MISP instances open to registered members.

### Major Communities

| Community | URL | Access |
|---|---|---|
| CIRCL | https://www.misp-project.org/communities/ | Application required |
| ISACs (sector-specific) | Various | Membership required |
| National CERTs | Various | By invitation |
| FIRST | https://www.first.org | FIRST member teams |
| ENISA (EU) | Restricted | EU public sector |

### Application Process

1. Visit the community's page
2. Submit your organisation details and use case
3. Receive connection credentials (URL + auth key) from community admin
4. Add the community's MISP as a server (Step 2 above)
5. Configure pull rules to only accept relevant data

### CIRCL OSINT Community

CIRCL operates a public MISP instance. You can subscribe as a **feed** (no registration):
```
Feed URL: https://www.circl.lu/doc/misp/feed-osint
```

Or request full sync access via https://www.circl.lu/misp/

---

## 9. Sync Troubleshooting

| Issue | Likely Cause | Fix |
|---|---|---|
| Test connection fails | Firewall blocking port 443, or wrong URL | Check network; verify base URL format (include https://) |
| Push fails "403 Forbidden" | Auth key wrong or sync user not created | Re-create sync user; re-copy API key |
| Events not pushing | Distribution level too low | Ensure events are level ≥ 2 or in a sharing group |
| Pull returns 0 events | Pull rules too restrictive | Relax pull tag/org filters |
| Events loop back | Event UUID collision | Never manually set UUIDs; let MISP generate them |
| Sharing group not propagating | Remote org not in sharing group | Add remote org to sharing group |

**Debug sync via console:**
```bash
# Verbose pull output
sudo -u www-data /var/www/MISP/app/Console/cake Server pull N 2>&1 | less

# Check sync logs
tail -f /var/www/MISP/app/tmp/logs/error.log
```
