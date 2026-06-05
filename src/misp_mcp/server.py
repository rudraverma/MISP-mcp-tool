"""
MISP MCP Server — Full-control Model Context Protocol server for MISP.
Connects to any MISP instance: Docker, VM, bare metal, Azure, or any cloud.

41 tools covering: events, attributes, objects, tags, feeds, users,
organisations, admin/diagnostics, sync servers, and IOC intelligence.
"""

import json
from typing import Any, Optional

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from .client import MISPClient, MISPError

load_dotenv()

mcp = FastMCP(
    "misp-mcp",
    instructions=(
        "Full-control MISP server management via MCP. "
        "Manage events, attributes, feeds, users, sync servers, and run diagnostics "
        "on any MISP instance — Docker, VM, bare metal, or cloud-hosted."
    ),
)


def _c() -> MISPClient:
    return MISPClient()


def _fmt(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _err(exc: Exception) -> str:
    return f"ERROR: {exc}"


def _slim_event(e: dict) -> dict:
    return {
        "id": e.get("id"),
        "uuid": e.get("uuid"),
        "info": e.get("info"),
        "date": e.get("date"),
        "org": (e.get("Org") or {}).get("name") or e.get("org"),
        "threat_level": {
            "1": "High", "2": "Medium", "3": "Low", "4": "Undefined"
        }.get(str(e.get("threat_level_id", "4")), "Undefined"),
        "published": e.get("published"),
        "attribute_count": e.get("attribute_count"),
        "tags": [t.get("name") for t in (e.get("Tag") or [])],
    }


# ═══════════════════════════════════════════════════════════════════════════════
# EVENTS
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_list_events(
    limit: int = 20,
    page: int = 1,
    org: str = "",
    tags: str = "",
    from_date: str = "",
    to_date: str = "",
) -> str:
    """
    List MISP events with optional filters.
    Returns event ID, title, org, date, threat level, and published status.

    tags: Comma-separated tag names (e.g. "tlp:red,APT28").
    from_date/to_date: Date range filter in YYYY-MM-DD format.
    limit: Max results per page (default 20).
    """
    try:
        body: dict = {"returnFormat": "json", "metadata": 1, "limit": limit, "page": page}
        if org:
            body["org"] = org
        if tags:
            body["tags"] = [t.strip() for t in tags.split(",") if t.strip()]
        if from_date:
            body["from"] = from_date
        if to_date:
            body["to"] = to_date
        result = await _c().post("/events/restSearch", body)
        events = result.get("response", result)
        slim = [
            _slim_event(item.get("Event", item))
            for item in (events if isinstance(events, list) else [])
        ]
        return _fmt({"count": len(slim), "events": slim})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_get_event(event_id: str) -> str:
    """
    Get the full details of a MISP event by ID or UUID.
    Returns all attributes, objects, tags, and metadata.
    """
    try:
        result = await _c().get(f"/events/view/{event_id}")
        return _fmt(result.get("Event", result))
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_create_event(
    title: str,
    distribution: int = 1,
    threat_level: int = 2,
    analysis: int = 0,
) -> str:
    """
    Create a new MISP event.

    distribution: 0=Your org only  1=This community  2=Connected communities  3=All communities
    threat_level: 1=High  2=Medium  3=Low  4=Undefined
    analysis:     0=Initial  1=Ongoing  2=Completed

    Returns the new event ID and UUID.
    """
    try:
        result = await _c().post("/events/add", {
            "Event": {
                "info": title,
                "distribution": distribution,
                "threat_level_id": threat_level,
                "analysis": analysis,
            }
        })
        e = result.get("Event", result)
        return _fmt({"created": True, "id": e.get("id"), "uuid": e.get("uuid"), "info": e.get("info")})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_update_event(
    event_id: str,
    title: str = "",
    distribution: int = -1,
    threat_level: int = -1,
    analysis: int = -1,
) -> str:
    """
    Update an existing MISP event's metadata.
    Only provide the fields you want to change; leave others empty / at -1.

    distribution: 0–3  |  threat_level: 1–4  |  analysis: 0–2
    """
    try:
        body: dict = {}
        if title:
            body["info"] = title
        if distribution >= 0:
            body["distribution"] = distribution
        if threat_level >= 0:
            body["threat_level_id"] = threat_level
        if analysis >= 0:
            body["analysis"] = analysis
        if not body:
            return "ERROR: No fields to update were provided."
        await _c().post(f"/events/edit/{event_id}", {"Event": body})
        return _fmt({"updated": True, "event_id": event_id})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_delete_event(event_id: str) -> str:
    """
    Delete a MISP event by ID. This action is permanent and cannot be undone.
    """
    try:
        result = await _c().delete(f"/events/delete/{event_id}")
        return _fmt({"deleted": True, "event_id": event_id, "response": result})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_publish_event(event_id: str) -> str:
    """
    Publish a MISP event, sharing it with connected instances per its distribution setting.
    Also triggers email alerts to configured subscribers.
    """
    try:
        await _c().post(f"/events/publish/{event_id}")
        return _fmt({"published": True, "event_id": event_id})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_unpublish_event(event_id: str) -> str:
    """Revert a published MISP event back to draft (unpublished) state."""
    try:
        await _c().post(f"/events/unpublish/{event_id}")
        return _fmt({"unpublished": True, "event_id": event_id})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_search_events(
    query: str = "",
    tags: str = "",
    from_date: str = "",
    to_date: str = "",
    published: str = "",
    org: str = "",
    limit: int = 20,
) -> str:
    """
    Full-text search across MISP events using restSearch.

    query:     Free-text search across event title and attribute values.
    tags:      Comma-separated tag filter (e.g. "tlp:green,ransomware").
    published: "1" for published only, "0" for drafts only, "" for all.
    from_date/to_date: Date range in YYYY-MM-DD format.
    org:       Filter by organization name.
    """
    try:
        body: dict = {"returnFormat": "json", "metadata": 1, "limit": limit}
        if query:
            body["value"] = query
        if tags:
            body["tags"] = [t.strip() for t in tags.split(",") if t.strip()]
        if from_date:
            body["from"] = from_date
        if to_date:
            body["to"] = to_date
        if published:
            body["published"] = int(published)
        if org:
            body["org"] = org
        result = await _c().post("/events/restSearch", body)
        events = result.get("response", result)
        slim = [
            _slim_event(item.get("Event", item))
            for item in (events if isinstance(events, list) else [])
        ]
        return _fmt({"count": len(slim), "events": slim})
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# ATTRIBUTES
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_add_attribute(
    event_id: str,
    attr_type: str,
    value: str,
    category: str = "",
    to_ids: bool = True,
    comment: str = "",
    tags: str = "",
) -> str:
    """
    Add an attribute (IOC) to a MISP event.

    Common attr_type values:
      Network:  ip-dst  ip-src  domain  hostname  url  uri
      Files:    sha256  sha1  md5  filename  filename|sha256  filename|md5
      Email:    email-src  email-dst  email-subject  email-attachment
      Other:    vulnerability  btc  regkey  mutex  user-agent  text

    Common category values:
      Network activity  |  Payload delivery  |  External analysis
      Artifacts dropped  |  Payload installation  |  Attribution

    to_ids=True marks this as an active IDS/firewall indicator.
    tags: Comma-separated tags to apply immediately (e.g. "tlp:amber,IDS").
    """
    try:
        attr_body: dict = {
            "type": attr_type,
            "value": value,
            "to_ids": to_ids,
        }
        if category:
            attr_body["category"] = category
        if comment:
            attr_body["comment"] = comment
        result = await _c().post(f"/attributes/add/{event_id}", {"Attribute": attr_body})
        attr = result.get("Attribute", result)

        if tags and attr.get("id"):
            c2 = _c()
            for tag in tags.split(","):
                tag = tag.strip()
                if tag:
                    try:
                        await c2.post("/attributes/addTag", {"attribute": attr["id"], "tag": tag})
                    except Exception:
                        pass

        return _fmt({
            "created": True,
            "id": attr.get("id"),
            "uuid": attr.get("uuid"),
            "type": attr.get("type"),
            "value": attr.get("value"),
        })
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_get_attribute(attribute_id: str) -> str:
    """Get a MISP attribute by ID, including its tags and parent event info."""
    try:
        result = await _c().get(f"/attributes/view/{attribute_id}")
        return _fmt(result.get("Attribute", result))
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_update_attribute(
    attribute_id: str,
    value: str = "",
    comment: str = "",
    to_ids: str = "",
    disable_correlation: str = "",
) -> str:
    """
    Update an existing MISP attribute.
    Only provide fields you want to change.
    to_ids: "true" or "false"
    disable_correlation: "true" or "false"
    """
    try:
        body: dict = {}
        if value:
            body["value"] = value
        if comment:
            body["comment"] = comment
        if to_ids:
            body["to_ids"] = to_ids.lower() == "true"
        if disable_correlation:
            body["disable_correlation"] = disable_correlation.lower() == "true"
        if not body:
            return "ERROR: No fields to update were provided."
        await _c().post(f"/attributes/edit/{attribute_id}", {"Attribute": body})
        return _fmt({"updated": True, "attribute_id": attribute_id})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_delete_attribute(attribute_id: str) -> str:
    """Delete a MISP attribute by ID."""
    try:
        result = await _c().delete(f"/attributes/delete/{attribute_id}")
        return _fmt({"deleted": True, "attribute_id": attribute_id})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_search_attributes(
    value: str = "",
    attr_type: str = "",
    category: str = "",
    tags: str = "",
    to_ids: str = "",
    event_id: str = "",
    timestamp: str = "",
    limit: int = 50,
) -> str:
    """
    Search MISP attributes across all events using restSearch.

    value:      IOC value to search (IP, domain, hash, URL, etc.)
    attr_type:  Type filter (ip-dst, domain, sha256, md5, url, etc.)
    category:   Category filter (Network activity, Payload delivery, etc.)
    tags:       Comma-separated tag filter
    to_ids:     "1" = IDS-flagged indicators only, "0" = observational only
    event_id:   Restrict search to a specific event
    timestamp:  Modified since (e.g. "7d" for last 7 days, "1h", "2024-01-01")
    limit:      Max results (default 50)
    """
    try:
        body: dict = {"returnFormat": "json", "limit": limit}
        if value:
            body["value"] = value
        if attr_type:
            body["type"] = attr_type
        if category:
            body["category"] = category
        if tags:
            body["tags"] = [t.strip() for t in tags.split(",") if t.strip()]
        if to_ids:
            body["to_ids"] = int(to_ids)
        if event_id:
            body["eventid"] = event_id
        if timestamp:
            body["timestamp"] = timestamp
        result = await _c().post("/attributes/restSearch", body)
        attrs = result.get("response", {}).get("Attribute", [])
        if not isinstance(attrs, list):
            attrs = [attrs] if attrs else []
        slim = [
            {
                "id": a.get("id"),
                "event_id": a.get("event_id"),
                "type": a.get("type"),
                "value": a.get("value"),
                "category": a.get("category"),
                "to_ids": a.get("to_ids"),
                "comment": a.get("comment"),
                "tags": [t.get("name") for t in (a.get("Tag") or [])],
            }
            for a in attrs
        ]
        return _fmt({"count": len(slim), "attributes": slim})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_add_sighting(
    value: str = "",
    attribute_id: str = "",
    sighting_type: int = 0,
    source: str = "",
) -> str:
    """
    Add a sighting to confirm an IOC was observed.
    Provide either value (matches against attributes) or attribute_id.

    sighting_type: 0=Sighting (IOC seen in wild)  1=False positive  2=Expiration
    source: Free-text source label (e.g. "Firewall", "EDR alert", "Sandbox")
    """
    try:
        body: dict = {"Sighting": {"type": str(sighting_type)}}
        if value:
            body["Sighting"]["value"] = value
        if attribute_id:
            body["Sighting"]["id"] = attribute_id
        if source:
            body["Sighting"]["source"] = source
        result = await _c().post("/sightings/add", body)
        return _fmt({"sighting_added": True, "response": result})
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# MISP OBJECTS
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_add_object(
    event_id: str,
    object_name: str,
    attributes_json: str,
) -> str:
    """
    Add a structured MISP Object to an event.

    object_name — common templates:
      file, domain-ip, email, network-traffic, url, credential,
      vulnerability, virustotal-report, whois, x509, pe, pe-section

    attributes_json — JSON array, each item must have:
      "object_relation" (field name in the template), "type", "value"

    Example — file object:
      [{"object_relation":"filename","type":"filename","value":"malware.exe"},
       {"object_relation":"sha256","type":"sha256","value":"abc123..."},
       {"object_relation":"size-in-bytes","type":"size-in-bytes","value":"45678"}]

    Example — domain-ip object:
      [{"object_relation":"domain","type":"domain","value":"evil.com"},
       {"object_relation":"ip","type":"ip-dst","value":"1.2.3.4"}]
    """
    try:
        attrs = json.loads(attributes_json)
        result = await _c().post(f"/objects/add/{event_id}/{object_name}", {
            "Object": {"name": object_name, "Attribute": attrs}
        })
        obj = result.get("Object", result)
        return _fmt({
            "created": True,
            "id": obj.get("id"),
            "uuid": obj.get("uuid"),
            "name": obj.get("name"),
            "attribute_count": len(obj.get("Attribute") or []),
        })
    except json.JSONDecodeError:
        return "ERROR: attributes_json must be a valid JSON array."
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_search_objects(
    event_id: str = "",
    name: str = "",
    limit: int = 20,
) -> str:
    """
    Search MISP Objects across events.
    event_id: Restrict to a specific event.
    name: Object template name filter (e.g. "file", "domain-ip", "email").
    """
    try:
        body: dict = {"returnFormat": "json", "limit": limit}
        if event_id:
            body["eventid"] = event_id
        if name:
            body["name"] = name
        result = await _c().post("/objects/restSearch", body)
        objects = result.get("response", {}).get("Object", [])
        return _fmt({"count": len(objects if isinstance(objects, list) else []), "objects": objects})
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# TAGS
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_list_tags(search: str = "") -> str:
    """
    List all available MISP tags including TLP, taxonomy, galaxy, and custom tags.
    search: Optional filter string (e.g. "tlp", "APT", "ransomware").
    """
    try:
        result = await _c().get("/tags/index")
        tags = result.get("Tag", result) if isinstance(result, dict) else result
        if not isinstance(tags, list):
            tags = []
        if search:
            s = search.lower()
            tags = [t for t in tags if s in t.get("name", "").lower()]
        slim = [{"id": t.get("id"), "name": t.get("name"), "colour": t.get("colour")} for t in tags[:200]]
        return _fmt({"count": len(slim), "tags": slim})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_tag_event(event_id: str, tag: str) -> str:
    """
    Add a tag to a MISP event.
    tag: Tag name (e.g. "tlp:red", "APT28", "ransomware", "misp-galaxy:threat-actor=\"Lazarus Group\"")
    The tag must already exist in MISP. Use misp_list_tags to find available tags.
    """
    try:
        await _c().post("/events/addTag", {"event": event_id, "tag": tag})
        return _fmt({"tagged": True, "event_id": event_id, "tag": tag})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_tag_attribute(attribute_id: str, tag: str) -> str:
    """
    Add a tag to a specific MISP attribute.
    tag: Tag name (e.g. "tlp:amber", "false-positive", "ids-flag")
    """
    try:
        await _c().post("/attributes/addTag", {"attribute": attribute_id, "tag": tag})
        return _fmt({"tagged": True, "attribute_id": attribute_id, "tag": tag})
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# FEEDS
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_list_feeds(enabled_only: bool = False) -> str:
    """
    List all configured MISP threat intelligence feeds.
    Returns feed ID, name, URL, format, enabled status, and last fetch time.
    enabled_only: Show only active feeds.
    """
    try:
        result = await _c().get("/feeds/index")
        feeds = result if isinstance(result, list) else result.get("Feed", [])
        slim = []
        for item in (feeds if isinstance(feeds, list) else []):
            f = item.get("Feed", item)
            if enabled_only and not f.get("enabled"):
                continue
            slim.append({
                "id": f.get("id"),
                "name": f.get("name"),
                "url": f.get("url"),
                "provider": f.get("provider"),
                "source_format": f.get("source_format"),
                "enabled": f.get("enabled"),
                "caching_enabled": f.get("caching_enabled"),
                "last_fetched": f.get("last_fetched"),
            })
        return _fmt({"count": len(slim), "feeds": slim})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_get_feed(feed_id: str) -> str:
    """Get full details of a specific MISP feed by ID."""
    try:
        result = await _c().get(f"/feeds/view/{feed_id}")
        return _fmt(result.get("Feed", result))
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_add_feed(
    name: str,
    url: str,
    provider: str = "Custom",
    source_format: str = "misp",
    enabled: bool = True,
    caching_enabled: bool = True,
    lookup_visible: bool = True,
    fixed_event: bool = False,
) -> str:
    """
    Add a new threat intelligence feed to MISP.

    source_format:
      "misp"     — MISP JSON format (manifest.json + event files)
      "csv"      — Delimited text with configurable column mapping
      "freetext" — Unstructured text, regex-extracted IOCs

    Well-known feed URLs to add:
      URLhaus MISP:      https://urlhaus.abuse.ch/downloads/misp/
      Feodo Tracker:     https://feodotracker.abuse.ch/downloads/misp/
      SSL Blocklist:     https://sslbl.abuse.ch/blacklist/sslipblacklist.csv
      CIRCL OSINT:       https://www.circl.lu/doc/misp/feed-osint/
      Botvrij.eu:        https://www.botvrij.eu/data/feed-osint/

    caching_enabled=True is recommended — IOCs are stored in Redis for fast
    correlation lookups without importing them as events.

    fixed_event=True imports all feed data into a single reusable event
    instead of creating new events per feed update.
    """
    try:
        result = await _c().post("/feeds/add", {
            "Feed": {
                "name": name,
                "url": url,
                "provider": provider,
                "input_source": "network",
                "source_format": source_format,
                "enabled": enabled,
                "caching_enabled": caching_enabled,
                "lookup_visible": lookup_visible,
                "fixed_event": fixed_event,
            }
        })
        f = result.get("Feed", result)
        return _fmt({"created": True, "id": f.get("id"), "name": f.get("name"), "url": f.get("url")})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_toggle_feed(feed_id: str, enable: bool) -> str:
    """
    Enable or disable a MISP feed.
    enable=True to activate, enable=False to deactivate.
    """
    try:
        action = "enable" if enable else "disable"
        result = await _c().post(f"/feeds/{action}/{feed_id}")
        return _fmt({"feed_id": feed_id, "enabled": enable, "response": result})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_cache_feeds(feed_id: str = "all") -> str:
    """
    Cache MISP feed data in Redis for fast IOC correlation.
    feed_id: "all" to cache every enabled feed, or a specific feed ID.

    Caching downloads feed IOCs into Redis so MISP can show correlation hits
    without importing data as events. This is the recommended way to consume
    most threat feeds. Schedule this to run every 15–60 minutes via cron.
    """
    try:
        result = await _c().get(f"/feeds/cacheFeeds/{feed_id}")
        return _fmt({"caching_triggered": True, "feed_id": feed_id, "response": result})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_fetch_feed(feed_id: str) -> str:
    """
    Import a MISP feed's data as events into this instance.
    Use this when you want feed IOCs as searchable events (heavier than caching).
    For most feeds, prefer misp_cache_feeds for performance.
    """
    try:
        result = await _c().get(f"/feeds/fetchFromFeed/{feed_id}")
        return _fmt({"fetch_triggered": True, "feed_id": feed_id, "response": result})
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# USERS & ORGANISATIONS
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_list_users() -> str:
    """
    List all MISP users. Requires admin or site-admin role.
    Returns user ID, email, role, organisation, and last login timestamp.
    """
    try:
        result = await _c().get("/admin/users/index")
        users = result if isinstance(result, list) else result.get("User", [])
        slim = []
        for item in (users if isinstance(users, list) else []):
            u = item.get("User", item)
            slim.append({
                "id": u.get("id"),
                "email": u.get("email"),
                "role_id": u.get("role_id"),
                "org_id": u.get("org_id"),
                "last_login": u.get("last_login"),
                "disabled": u.get("disabled"),
            })
        return _fmt({"count": len(slim), "users": slim})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_create_user(
    email: str,
    org_id: int,
    role_id: int = 3,
    password: str = "",
) -> str:
    """
    Create a new MISP user. Requires admin or site-admin role.

    role_id:
      1 = Admin         2 = Org Admin      3 = User (default)
      4 = Publisher     5 = Sync User      6 = Read Only

    org_id: Organisation this user belongs to (use misp_list_organisations to find IDs).
    password: If empty, MISP generates one and emails it (requires SMTP configured).
    """
    try:
        body: dict = {"User": {"email": email, "org_id": org_id, "role_id": role_id}}
        if password:
            body["User"]["password"] = password
        result = await _c().post("/admin/users/add", body)
        u = result.get("User", result)
        return _fmt({"created": True, "id": u.get("id"), "email": u.get("email")})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_list_organisations() -> str:
    """
    List all organisations in MISP.
    Returns org ID, name, UUID, nationality, and sector.
    """
    try:
        result = await _c().get("/organisations/index")
        orgs = result if isinstance(result, list) else result.get("Organisation", [])
        slim = []
        for item in (orgs if isinstance(orgs, list) else []):
            o = item.get("Organisation", item)
            slim.append({
                "id": o.get("id"),
                "name": o.get("name"),
                "uuid": o.get("uuid"),
                "nationality": o.get("nationality"),
                "sector": o.get("sector"),
                "local": o.get("local"),
            })
        return _fmt({"count": len(slim), "organisations": slim})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_add_organisation(
    name: str,
    description: str = "",
    nationality: str = "",
    sector: str = "",
) -> str:
    """
    Add a new organisation to MISP. Requires site-admin role.
    nationality: ISO country code (e.g. "US", "GB", "DE", "AU").
    sector: Industry vertical (e.g. "Finance", "Government", "Healthcare", "Energy").
    """
    try:
        body: dict = {"Organisation": {"name": name}}
        if description:
            body["Organisation"]["description"] = description
        if nationality:
            body["Organisation"]["nationality"] = nationality
        if sector:
            body["Organisation"]["sector"] = sector
        result = await _c().post("/organisations/add", body)
        o = result.get("Organisation", result)
        return _fmt({"created": True, "id": o.get("id"), "name": o.get("name")})
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN & DIAGNOSTICS
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_get_diagnostics() -> str:
    """
    Run a MISP diagnostics check — worker status, version, and key health indicators.
    This is the equivalent of Administration → Diagnostics in the MISP UI.
    Use this as the first step when troubleshooting any MISP issue.
    """
    try:
        c = _c()
        report: dict = {}

        try:
            workers = await c.get("/servers/getWorkers")
            report["workers"] = workers
        except Exception as we:
            report["workers"] = {"error": str(we)}

        try:
            version = await c.get("/servers/getPyMISPVersion.json")
            report["version"] = version
        except Exception:
            pass

        return _fmt(report)
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_restart_workers() -> str:
    """
    Restart MISP CakeResque background workers.
    Use when feed fetch jobs are queued but not running, or after config changes.
    Workers manage 5 queues: default, prio, email, update, cache.
    A healthy instance runs approximately 21 worker processes.
    """
    try:
        result = await _c().post("/servers/restartWorkers")
        return _fmt({"restart_triggered": True, "response": result})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_get_worker_status() -> str:
    """
    Check the live status of MISP background workers by queue.
    Returns status for: default, prio, email, update, cache queues.
    If workers are not running, use misp_restart_workers to recover.
    """
    try:
        result = await _c().get("/servers/getWorkers")
        return _fmt(result)
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_get_server_settings(setting_key: str = "") -> str:
    """
    Read MISP server configuration settings.
    setting_key: Optional dot-notation filter (e.g. "MISP.baseurl", "MISP.redis_host").
    If empty, returns all settings (large response).
    """
    try:
        result = await _c().get("/servers/serverSettings")
        if setting_key:
            settings = result.get("finalSettings", result)
            if isinstance(settings, list):
                filtered = [s for s in settings if setting_key.lower() in s.get("setting", "").lower()]
                return _fmt({"settings": filtered})
        return _fmt(result)
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# SYNC & SHARING
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_list_sync_servers() -> str:
    """
    List all configured MISP sync servers (remote MISP instances for threat sharing).
    Returns server name, URL, push/pull flags, and last sync IDs.
    """
    try:
        result = await _c().get("/servers/index")
        servers = result if isinstance(result, list) else result.get("Server", [])
        slim = []
        for item in (servers if isinstance(servers, list) else []):
            s = item.get("Server", item)
            slim.append({
                "id": s.get("id"),
                "name": s.get("name"),
                "url": s.get("url"),
                "push": s.get("push"),
                "pull": s.get("pull"),
                "last_pulled_id": s.get("last_pulled_id"),
                "last_pushed_id": s.get("last_pushed_id"),
            })
        return _fmt({"count": len(slim), "servers": slim})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_add_sync_server(
    name: str,
    url: str,
    authkey: str,
    pull: bool = True,
    push: bool = True,
    self_signed: bool = False,
    internal: bool = False,
) -> str:
    """
    Add a remote MISP instance as a sync server for threat intelligence sharing.

    url:          Full URL of the remote MISP (e.g. https://partner-misp.example.com)
    authkey:      API key of the sync user account on the remote MISP instance
    pull:         Allow pulling events from this server
    push:         Allow pushing events to this server
    self_signed:  Accept self-signed SSL certs (set True for internal/lab instances)
    internal:     Mark as internal instance (bypasses some distribution filters)

    The sync user on the remote instance must have the "Sync user" role assigned.
    """
    try:
        result = await _c().post("/servers/add", {
            "Server": {
                "name": name,
                "url": url,
                "authkey": authkey,
                "pull": pull,
                "push": push,
                "self_signed": self_signed,
                "internal": internal,
            }
        })
        s = result.get("Server", result)
        return _fmt({"created": True, "id": s.get("id"), "name": s.get("name"), "url": s.get("url")})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_test_sync_server(server_id: str) -> str:
    """
    Test the connection and authentication to a configured MISP sync server.
    Returns connectivity status and the remote instance's version information.
    """
    try:
        result = await _c().post(f"/servers/testConnection/{server_id}")
        return _fmt(result)
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_push_to_server(
    server_id: str,
    technique: str = "full",
) -> str:
    """
    Push events to a configured MISP sync server.
    technique: "full" — all matching events | "incremental" — only new/changed since last push
    Events pushed depend on the server's push rules and each event's distribution level.
    """
    try:
        result = await _c().post(f"/servers/push/{server_id}", {"technique": technique})
        return _fmt({"push_triggered": True, "server_id": server_id, "technique": technique, "response": result})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_pull_from_server(
    server_id: str,
    technique: str = "full",
) -> str:
    """
    Pull events from a configured MISP sync server.
    technique: "full" — all matching events | "incremental" — only new/changed since last pull
    """
    try:
        result = await _c().post(f"/servers/pull/{server_id}", {"technique": technique})
        return _fmt({"pull_triggered": True, "server_id": server_id, "technique": technique, "response": result})
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# IOC INTELLIGENCE
# ═══════════════════════════════════════════════════════════════════════════════

@mcp.tool()
async def misp_search_ioc(
    value: str,
    limit: int = 20,
    include_context: bool = True,
) -> str:
    """
    Universal IOC lookup — searches all events and attributes for a given indicator.
    This is the primary tool for threat hunting, IOC enrichment, and incident response.

    Accepts any IOC type: IP addresses, domains, URLs, MD5/SHA1/SHA256 hashes,
    email addresses, filenames, CVE IDs, Bitcoin addresses, user agents.

    include_context=True returns the parent event info alongside each match,
    giving you the threat actor, campaign, and date context for the indicator.
    """
    try:
        result = await _c().post("/attributes/restSearch", {
            "returnFormat": "json",
            "value": value,
            "limit": limit,
            "includeEventTags": include_context,
            "enforceWarninglist": False,
        })
        attrs = result.get("response", {}).get("Attribute", [])
        if not isinstance(attrs, list):
            attrs = [attrs] if attrs else []

        if not attrs:
            return _fmt({"found": False, "value": value, "message": "No matches found in MISP."})

        matches = []
        for a in attrs:
            entry: dict = {
                "attribute_id": a.get("id"),
                "event_id": a.get("event_id"),
                "type": a.get("type"),
                "value": a.get("value"),
                "category": a.get("category"),
                "to_ids": a.get("to_ids"),
                "comment": a.get("comment"),
                "first_seen": a.get("first_seen"),
                "last_seen": a.get("last_seen"),
                "tags": [t.get("name") for t in (a.get("Tag") or [])],
            }
            if include_context and a.get("Event"):
                ev = a["Event"]
                entry["event_context"] = {
                    "info": ev.get("info"),
                    "date": ev.get("date"),
                    "org": (ev.get("Org") or {}).get("name") or ev.get("org"),
                    "threat_level": {
                        "1": "High", "2": "Medium", "3": "Low", "4": "Undefined"
                    }.get(str(ev.get("threat_level_id", "4")), "Undefined"),
                    "published": ev.get("published"),
                }
            matches.append(entry)

        return _fmt({"found": True, "value": value, "match_count": len(matches), "matches": matches})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_check_warninglist(values: str) -> str:
    """
    Check one or more IOC values against MISP warninglists (known-noisy/false-positive indicators).
    values: Comma-separated list of values (IPs, domains, URLs, hashes).

    Warninglists contain known-safe or high-volume indicators such as:
    - CDN and cloud provider IP ranges
    - Top Alexa domains
    - Microsoft, Google, Amazon infrastructure
    - Known security scanner IPs

    Use before publishing or acting on IOCs to reduce false positives.
    Returns which values matched a warninglist and which specific list.
    """
    try:
        value_list = [v.strip() for v in values.split(",") if v.strip()]
        result = await _c().post("/warninglists/checkValue", {"Value": value_list})
        return _fmt({"checked_count": len(value_list), "results": result})
    except Exception as exc:
        return _err(exc)


@mcp.tool()
async def misp_export_event(
    event_id: str,
    format: str = "json",
) -> str:
    """
    Export a MISP event in a chosen format for use in other tools.

    format options:
      "json"      — MISP native JSON (full event, all attributes and objects)
      "stix2"     — STIX 2.1 (import into Sentinel, Splunk, XSOAR, etc.)
      "csv"       — Spreadsheet-friendly CSV
      "openioc"   — OpenIOC XML
      "yara"      — YARA rules generated from hash/malware attributes
      "suricata"  — Suricata/Snort IDS rules from network indicators
      "rpz"       — DNS Response Policy Zone for domain blocking
    """
    try:
        result = await _c().post("/events/restSearch", {
            "returnFormat": format,
            "eventid": event_id,
        })
        return _fmt(result) if format == "json" else (result if isinstance(result, str) else str(result))
    except Exception as exc:
        return _err(exc)


# ═══════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
