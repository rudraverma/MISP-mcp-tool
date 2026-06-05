# MISP Troubleshooting Reference

Source: https://github.com/MISP/MISP/wiki/Frequently-Asked-Questions
        https://www.circl.lu/doc/misp/administration/

---

## Table of Contents

1. [Diagnostics Page](#1-diagnostics-page)
2. [Worker Issues](#2-worker-issues)
3. [Redis Issues](#3-redis-issues)
4. [Database Issues](#4-database-issues)
5. [Feed Issues](#5-feed-issues)
6. [Sync Issues](#6-sync-issues)
7. [API Issues](#7-api-issues)
8. [Web Server / Permission Issues](#8-web-server--permission-issues)
9. [GPG Issues](#9-gpg-issues)
10. [Rebuild MISP](#10-rebuild-misp)
11. [Common Error Messages](#11-common-error-messages)
12. [Logging Locations](#12-logging-locations)

---

## 1. Diagnostics Page

**Always start here.**

**UI:** Administration → Diagnostics

The diagnostics page checks and reports on:

| Check | What It Validates |
|---|---|
| PHP version | Minimum version requirements |
| PHP modules | Required extensions (intl, readline, gmp, etc.) |
| Directory permissions | All MISP data dirs writable by web user |
| Database schema | Schema version matches code version |
| Database connection | Can reach MariaDB/MySQL |
| Redis connection | Can reach Redis |
| GPG | Key present, passphrase works |
| Workers | CakeResque workers are running |
| STIX libraries | misp-stix installed correctly |
| Attachment dir | Storage directory accessible |
| Python modules | PyMISP, misp-stix available |

**Resolve all red and orange items before proceeding.** Most are permission or missing dependency issues.

---

## 2. Worker Issues

### Symptoms
- Jobs sit in "queued" state and never complete
- Feeds never fetch
- Events never send email notifications
- "Workers not running" banner in UI

### Check Worker Status

**UI:** Administration → Workers  
**CLI:**
```bash
ps aux | grep CakeResque
```

### Restart Workers (Bare Metal)

```bash
# Method 1 — via MISP console
sudo -u www-data /var/www/MISP/app/Console/cake \
  CakeResque.CakeResque restart

# Method 2 — kill and restart
sudo pkill -f CakeResque
sudo -u www-data bash /var/www/MISP/app/Console/worker/start.sh

# Method 3 — via systemd
sudo systemctl restart misp-workers

# Verify workers running after restart
ps aux | grep CakeResque
```

### Restart Workers (Docker)

```bash
# Restart the entire MISP container (workers are managed internally)
docker compose restart misp-core

# Or exec into container and restart
docker compose exec misp-core bash
/var/www/MISP/app/Console/worker/start.sh
```

### Workers Keep Dying

Usually caused by Redis connection failure. Check Redis first (section 3), then restart workers.

```bash
# Check worker error output
sudo tail -f /var/www/MISP/app/tmp/logs/resque-worker.log
sudo tail -f /var/www/MISP/app/tmp/logs/error.log
```

---

## 3. Redis Issues

### Verify Redis is Running

```bash
redis-cli ping
# Expected: PONG

# Check Redis service
sudo systemctl status redis-server
# or
sudo systemctl status redis
```

### Connection Refused Errors

```bash
# Start Redis
sudo systemctl start redis-server

# Check if Redis is listening
ss -tlnp | grep 6379
```

### Redis Not Accepting MISP Connections

```bash
# Check Redis binding (should bind to 127.0.0.1 for local, or 0.0.0.0 for remote)
cat /etc/redis/redis.conf | grep "^bind"

# If MISP and Redis are on different hosts, ensure bind allows remote connections
# AND that firewall allows 6379 from MISP server IP
```

### Redis Memory Full

```bash
# Check memory usage
redis-cli info memory | grep used_memory_human

# Increase maxmemory in /etc/redis/redis.conf
# Then: sudo systemctl restart redis-server

# Emergency: flush feed cache (WARNING: clears all cached feed data)
redis-cli FLUSHDB
```

### Test Redis from MISP

```bash
# From MISP server
redis-cli -h 127.0.0.1 -p 6379 ping
redis-cli -h 127.0.0.1 -p 6379 -n 13 keys "resque:*"  # check job queue
```

---

## 4. Database Issues

### Connection Failed

```bash
# Test MariaDB connection from MISP server
mysql -u misp -p -h localhost misp

# Check MariaDB is running
sudo systemctl status mysql   # Ubuntu
sudo systemctl status mariadb # some systems

# Start if stopped
sudo systemctl start mariadb
```

### Schema Mismatch (after upgrade)

If MISP shows "Database schema out of date":

```bash
# Run schema update via MISP console
sudo -u www-data /var/www/MISP/app/Console/cake Admin updateDatabase

# Or via UI
Administration → Upgrade database
```

### Database Performance

```bash
# Check slow queries
sudo tail -f /var/log/mysql/slow-query.log

# Optimize tables (run during low traffic)
mysqlcheck -u misp -p --optimize misp
```

### Backup Before Troubleshooting

```bash
# Always backup before any DB changes
mysqldump -u misp -p misp > /tmp/misp_backup_$(date +%Y%m%d).sql
```

---

## 5. Feed Issues

### Feed Shows "Fetch Failed" / "Error"

1. **Test URL reachability from MISP server:**
   ```bash
   curl -v https://the-feed-url.com/feed
   ```
2. **Check for SSL errors:** Add CA cert to MISP trust store (see installation.md → Custom Root CA)
3. **Check proxy settings:** If MISP is behind a proxy:
   ```
   Administration → Server Settings → MISP → proxy.host / proxy.port
   ```

### Feeds Fetch but No Events Created

- Check **Distribution level** of the feed — if set to 0 (org only), events are created but may not be visible to other users
- Check **Auto-publish** setting — if false, events are in draft state
- Check **Workers** — if workers are stopped, fetch jobs queue but never execute

### Cache Not Updating

```bash
# Manually trigger cache from CLI
sudo -u www-data /var/www/MISP/app/Console/cake Server cacheServerAndFeeds all

# Check if cache worker is running
ps aux | grep CakeResque | grep cache
```

### MISP-Format Feed Returns Manifest Error

```bash
# Validate the manifest JSON
curl https://feed-url/manifest.json | python3 -m json.tool

# Common issue: invalid JSON, encoding problems, or wrong Content-Type
```

### Feed Overlap Analysis Shows Empty Matrix

- At least 2 feeds must be **cached** (not just enabled) for overlap analysis to work
- Run cache manually first: Sync Actions → Cache Feeds

---

## 6. Sync Issues

See `sync-sharing.md` for full detail. Quick reference:

| Issue | Fix |
|---|---|
| Test connection 404 | Wrong base URL format; must include https:// and no trailing path |
| Test connection 403 | Wrong API key or sync user role not set correctly |
| Events not pushing | Distribution level < 2; check push rules not blocking tags |
| Pull returns 0 | Check pull rules; check remote server has published events |
| SSL cert error | Add remote cert to trust store or enable "self-signed" checkbox |

---

## 7. API Issues

### 403 Forbidden

- API key expired or invalid
- API key IP restriction — your IP not in the allowed list
- MISP CORS issue — use `application/json` content-type header

```bash
# Test with correct headers
curl -k \
  -H "Authorization: YOUR_API_KEY" \
  -H "Accept: application/json" \
  https://your-misp/events/index
```

### 422 Unprocessable Entity

- Malformed JSON in request body
- Missing required field

```bash
# Validate JSON
echo '{"Event": {...}}' | python3 -m json.tool
```

### SSL/TLS Certificate Error in PyMISP

```python
# Option 1: Disable SSL verification (dev/lab only)
misp = PyMISP(url, key, ssl=False)

# Option 2: Provide CA bundle
misp = PyMISP(url, key, ssl='/path/to/ca-bundle.crt')
```

---

## 8. Web Server / Permission Issues

### 500 Internal Server Error

```bash
# Check Apache/Nginx error logs
sudo tail -f /var/log/apache2/error.log
sudo tail -f /var/log/nginx/error.log

# Check MISP error log
sudo tail -f /var/www/MISP/app/tmp/logs/error.log
```

### 403 Forbidden on Web UI

```bash
# Fix permissions
sudo chown -R www-data:www-data /var/www/MISP/
sudo chmod -R 750 /var/www/MISP/app/Config/
sudo chmod -R 770 /var/www/MISP/app/tmp/
sudo chmod -R 770 /var/www/MISP/app/files/
sudo chmod -R 770 /var/www/MISP/.gnupg/
```

### White Screen / PHP Error

```bash
# Check PHP error log
sudo tail -f /var/log/php*.log

# Check MISP PHP error log
sudo tail -f /var/www/MISP/app/tmp/logs/debug.log

# Common cause: missing PHP extension
php -m | grep -E "(intl|gmp|redis|readline)"

# Install missing extensions
sudo apt install php8.x-intl php8.x-gmp php-redis
sudo systemctl restart apache2
```

---

## 9. GPG Issues

### GPG Passphrase Error

```bash
# Test GPG key
sudo -u www-data gpg --homedir /var/www/MISP/.gnupg --list-keys

# Test signing with passphrase
echo "test" | sudo -u www-data gpg \
  --homedir /var/www/MISP/.gnupg \
  --passphrase "yourpassphrase" \
  --batch --armor --sign
```

### Regenerate GPG Key

```bash
# Delete old key
sudo -u www-data gpg --homedir /var/www/MISP/.gnupg \
  --delete-secret-and-public-key KEYID

# Generate new key (see configuration.md → GPG Setup)
```

---

## 10. Rebuild MISP

### Soft Rebuild (Config + Database Reset, Keep Data)

```bash
# Clear MISP's cache
sudo -u www-data /var/www/MISP/app/Console/cake Cache clear

# Re-run database migrations
sudo -u www-data /var/www/MISP/app/Console/cake Admin updateDatabase

# Restart workers
sudo systemctl restart misp-workers

# Restart web server
sudo systemctl restart apache2
```

### Reset Admin Password

```bash
sudo -u www-data /var/www/MISP/app/Console/cake Password admin@admin.test newpassword
```

### Update MISP (Bare Metal)

```bash
cd /var/www/MISP
sudo -u www-data git pull
sudo -u www-data git submodule update --init --recursive

# Update PHP dependencies
sudo -u www-data composer install --no-dev

# Run post-update tasks
sudo -u www-data /var/www/MISP/app/Console/cake Admin updateDatabase
sudo -u www-data /var/www/MISP/app/Console/cake Admin updateGalaxies
sudo -u www-data /var/www/MISP/app/Console/cake Admin updateTaxonomies
sudo -u www-data /var/www/MISP/app/Console/cake Admin updateWarninglists
sudo -u www-data /var/www/MISP/app/Console/cake Admin updateObjectTemplates 0

# Restart
sudo systemctl restart apache2 misp-workers
```

### Update MISP (Docker)

```bash
cd misp-docker

# Pull latest images
docker compose pull

# Restart with new images (auto-runs migrations)
docker compose down
docker compose up -d

# Check logs for migration output
docker compose logs -f misp-core
```

### Nuclear Option: Full Wipe and Reinstall (Docker)

**WARNING: This destroys ALL data.**

```bash
docker compose down -v    # -v removes volumes (ALL DATA LOST)
docker system prune -f
git pull                  # update compose file if needed
docker compose pull
docker compose up -d
```

### Rebuild Indexes (Database Performance)

```bash
# Via MISP console
sudo -u www-data /var/www/MISP/app/Console/cake Admin cleanCaches

# Rebuild correlation table (very slow on large instances)
sudo -u www-data /var/www/MISP/app/Console/cake Admin recoverDatabase
```

---

## 11. Common Error Messages

| Error Message | Meaning | Fix |
|---|---|---|
| `An exception occurred while executing a query` | Database schema mismatch | Run `cake Admin updateDatabase` |
| `Redis connection failed` | Redis not running or wrong port | Start Redis; check config |
| `Worker not reachable` | CakeResque workers stopped | Restart workers (section 2) |
| `Could not load GPG key` | GPG key missing or wrong passphrase | Check GPG setup (section 9) |
| `CSRF token mismatch` | Session expired or CSRF disabled | Refresh page; check cookie settings |
| `Permission denied on /app/tmp/` | Web user can't write temp files | Fix permissions (section 8) |
| `SQLSTATE[HY000] [2002] Connection refused` | MariaDB not running | `sudo systemctl start mariadb` |
| `Peer verification failed` | SSL cert issue to external feed | Add CA or disable verify |
| `Error: Feed: Feed metadata is unreachable` | Feed URL down or blocked | Test URL manually with curl |
| `Error: 404 - The endpoint does not exist` | Wrong API URL path | Check MISP version; use `/events/view/ID` |

---

## 12. Logging Locations

### Bare Metal

| Log File | Contents |
|---|---|
| `/var/www/MISP/app/tmp/logs/error.log` | PHP errors, application errors |
| `/var/www/MISP/app/tmp/logs/debug.log` | Debug-level messages |
| `/var/www/MISP/app/tmp/logs/resque-worker.log` | Background worker activity |
| `/var/www/MISP/app/tmp/logs/resque-worker-error.log` | Worker errors |
| `/var/log/apache2/error.log` | Apache errors |
| `/var/log/apache2/access.log` | HTTP access log |
| `/var/log/mysql/error.log` | Database errors |
| `/var/log/redis/redis-server.log` | Redis log |

### Docker

```bash
# All MISP container logs
docker compose logs misp-core

# Follow logs
docker compose logs -f misp-core

# Worker logs
docker compose exec misp-core tail -f /var/www/MISP/app/tmp/logs/resque-worker.log

# Error log
docker compose exec misp-core tail -f /var/www/MISP/app/tmp/logs/error.log
```
