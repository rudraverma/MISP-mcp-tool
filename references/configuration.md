# MISP Configuration Reference

Source: https://www.circl.lu/doc/misp/administration/ · https://misp-project.org/misp-performance-tuning/

---

## Table of Contents

1. [Accessing Server Settings](#1-accessing-server-settings)
2. [Core Settings (config.php)](#2-core-settings-configphp)
3. [Worker Configuration](#3-worker-configuration)
4. [Redis Configuration](#4-redis-configuration)
5. [MariaDB / MySQL Tuning](#5-mariadb--mysql-tuning)
6. [GPG Setup](#6-gpg-setup)
7. [SSL / HTTPS](#7-ssl--https)
8. [Email (SMTP)](#8-email-smtp)
9. [Authentication (LDAP / OIDC / API Keys)](#9-authentication)
10. [Diagnostics Page](#10-diagnostics-page)
11. [Performance Tuning](#11-performance-tuning)

---

## 1. Accessing Server Settings

**UI path:** Administration → Server Settings & Maintenance

MISP stores settings either in `app/Config/config.php` or in the `system_settings` database table (configurable). Changes via the UI write to the database by default in recent versions.

**Direct file edit path (bare metal):**
```
/var/www/MISP/app/Config/config.php
```

**Docker config mount:**
```
./configs/config.php  →  /var/www/MISP/app/Config/config.php
```

---

## 2. Core Settings (config.php)

```php
<?php
$config = [
    'MISP' => [
        'baseurl'          => 'https://misp.yourdomain.com',
        'uuid'             => 'xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx',  // unique per instance
        'salt'             => 'YourRandomSaltHere',                     // 32+ chars
        'email'            => 'misp@yourdomain.com',
        'contact'          => 'admin@yourdomain.com',
        'org'              => 'YourOrganisation',
        'host_org_id'      => 1,                                        // org ID of hosting org
        'live'             => true,
        'disable_emailing' => false,
        'store_api_access_time' => false,
        'enable_advanced_correlations' => false,                        // expensive, enable with care
        'default_event_distribution'     => 0,
        'default_attribute_distribution' => 5,  // inherit from event
        'attachment_dir' => '/var/www/MISP/app/files',
        'download_attachments_on_load' => true,
    ],
];
```

### Key Settings via UI

Navigate to **Administration → Server Settings & Maintenance → MISP settings**:

| Setting | Description |
|---|---|
| `MISP.baseurl` | Public-facing URL. Required for sync and feeds. |
| `MISP.uuid` | Unique UUID for this instance. Never change after sharing starts. |
| `MISP.org` | Name of your hosting organisation. |
| `MISP.live` | Set false to put instance in maintenance mode. |
| `MISP.enable_advanced_correlations` | Enables advanced correlation (CPU-heavy). |
| `MISP.default_event_distribution` | Default distribution for new events (0–4). |
| `MISP.attachment_dir` | Where attachments are stored. |
| `Plugin.ZeroMQ_enable` | Enable ZeroMQ pub/sub for real-time feeds. |

---

## 3. Worker Configuration

MISP uses CakePHP/Resque background workers for async tasks.

### Worker Queues

| Queue | Workers | Purpose |
|---|---|---|
| default | 5 | General background tasks |
| prio | 5 | High-priority jobs |
| email | 5 | Email notifications |
| update | 1 | Feed/server update scheduling |
| cache | 5 | Feed caching to Redis |

### Start Workers (Bare Metal)

```bash
# Start all workers
sudo -u www-data bash /var/www/MISP/app/Console/worker/start.sh

# Check running workers
ps aux | grep CakeResque

# View jobs/workers in UI
# Administration → Jobs
# Administration → Workers
```

### Restart Workers

```bash
# Via MISP console
sudo -u www-data /var/www/MISP/app/Console/cake CakeResque.CakeResque restart

# Via kill + restart
sudo pkill -f CakeResque
sudo -u www-data bash /var/www/MISP/app/Console/worker/start.sh
```

### Systemd Service (Ubuntu bare metal)

```bash
# Enable on boot
sudo systemctl enable misp-workers
sudo systemctl start misp-workers
sudo systemctl status misp-workers
```

### Docker Worker Tuning

Set in `.env`:
```bash
NUM_WORKERS_DEFAULT=5
NUM_WORKERS_PRIO=5
NUM_WORKERS_EMAIL=5
NUM_WORKERS_UPDATE=1
NUM_WORKERS_CACHE=5
```

Increase `NUM_WORKERS_CACHE` if feeds are slow to cache.  
Increase `NUM_WORKERS_DEFAULT` on high-throughput instances.

---

## 4. Redis Configuration

Redis is used for: feed caching, worker queues, session storage, correlation caching.

### PHP Session → Redis (Strongly Recommended for Production)

```ini
# /etc/php/8.x/apache2/php.ini  (or fpm/php.ini)
session.save_handler = redis
session.save_path = "tcp://127.0.0.1:6379"
```

### CakeResque Redis Settings

In MISP UI: **Administration → Server Settings → Workers**

| Setting | Default |
|---|---|
| `CakeResque.Redis.host` | 127.0.0.1 |
| `CakeResque.Redis.port` | 6379 |
| `CakeResque.Redis.database` | 13 |
| `CakeResque.Redis.namespace` | resque |

Or in `app/Plugin/CakeResque/Config/config.php`:
```php
'Redis' => [
    'host'      => '127.0.0.1',
    'port'      => 6379,
    'database'  => 13,
    'namespace' => 'resque',
],
```

### Redis Memory Tuning

```conf
# /etc/redis/redis.conf
maxmemory 2gb
maxmemory-policy allkeys-lru
```

Allocate at least 512 MB for a small MISP instance; 2–8 GB for production with many feeds.

---

## 5. MariaDB / MySQL Tuning

MISP supports MySQL 8+ and MariaDB 10.6+.

### Key Performance Settings

```ini
# /etc/mysql/mariadb.conf.d/99-misp.cnf
[mysqld]
innodb_buffer_pool_size = 2G       # ~3/4 RAM if dedicated DB; ~1/2 if shared
innodb_log_file_size = 512M
innodb_flush_log_at_trx_commit = 2  # slight durability trade-off for performance
innodb_file_per_table = 1
max_connections = 300
query_cache_type = 0               # disable query cache (deprecated in MySQL 8)
```

After changing `innodb_log_file_size`: stop MySQL, delete ib_logfile0 and ib_logfile1, restart.

### Create MISP Database (if manually setting up)

```sql
CREATE DATABASE misp CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'misp'@'localhost' IDENTIFIED BY 'strong-password';
GRANT ALL PRIVILEGES ON misp.* TO 'misp'@'localhost';
FLUSH PRIVILEGES;
```

---

## 6. GPG Setup

Used for encrypting event notifications and PGP signing.

```bash
# Generate key as the web user
sudo -u www-data gpg --homedir /var/www/MISP/.gnupg \
  --batch --full-generate-key <<EOF
Key-Type: RSA
Key-Length: 4096
Subkey-Type: RSA
Subkey-Length: 4096
Name-Real: MISP Admin
Name-Email: misp@yourdomain.com
Expire-Date: 0
Passphrase: YourGPGPassphrase
EOF

# Export public key (paste into MISP settings)
sudo -u www-data gpg --homedir /var/www/MISP/.gnupg \
  --armor --export misp@yourdomain.com

# In MISP UI:
# Administration → Server Settings → MISP → gpg.onlyencrypted → false (to allow unencrypted)
# Administration → Server Settings → MISP → gpg.password → YourGPGPassphrase
```

---

## 7. SSL / HTTPS

**Docker:** Mount certificates to `./ssl/`:
```
ssl/cert.pem    # Certificate (include full chain)
ssl/key.pem     # Private key
ssl/ca.pem      # Optional CA bundle
```

**Bare metal (Let's Encrypt):**
```bash
sudo apt install certbot python3-certbot-apache
sudo certbot --apache -d misp.yourdomain.com
# Certbot auto-renews; ensure apache2 is restarted after renewal
```

**MISP URL must match cert:** Update `MISP.baseurl` after changing the domain.

---

## 8. Email (SMTP)

**UI path:** Administration → Server Settings → MISP

| Setting | Example Value |
|---|---|
| `MISP.email` | misp@yourdomain.com |
| `MISP.smtp_host` | smtp.yourdomain.com |
| `MISP.smtp_port` | 587 |
| `MISP.smtp_ssl` | true / false |
| `MISP.smtp_user` | misp@yourdomain.com |
| `MISP.smtp_password` | your-smtp-password |
| `MISP.contact` | admin@yourdomain.com |

Test email delivery:
```bash
# From MISP console (bare metal)
sudo -u www-data /var/www/MISP/app/Console/cake Admin sendAlertEmail \
  admin@admin.test
```

---

## 9. Authentication

### API Keys

1. Log in to MISP
2. Go to **My Profile → Auth keys → Add authentication key**
3. Set expiry, IP allowlist (CIDR notation), read-only flag
4. Copy key — shown only once

**Use in requests:**
```bash
Authorization: YOUR_API_KEY
```

### LDAP (Bare Metal)

```php
# In config.php
'ApacheSecureAuth' => [
    'apacheEnv'     => 'REDIRECT_REMOTE_USER',
    'ldapServer'    => 'ldap://ldap.yourdomain.com',
    'ldapDn'        => 'dc=yourdomain,dc=com',
    'ldapReaderUser'  => 'cn=ldapreader,dc=yourdomain,dc=com',
    'ldapReaderPassword' => 'readerpassword',
    'ldapAttributes'    => ['mail', 'cn'],
    'ldapEmailField'    => 'mail',
    'ldapFullnameField' => 'cn',
],
```

---

## 10. Diagnostics Page

**UI path:** Administration → Diagnostics

The diagnostics page checks:
- PHP version and modules
- File/directory permissions (writable by web user)
- Database connection and schema version
- Redis connection
- GPG key presence
- Worker status
- STIX libraries
- Module availability

**Resolve red/orange items before going to production.** Most issues are permission problems solved by:

```bash
# Fix permissions (bare metal)
sudo chown -R www-data:www-data /var/www/MISP/app/tmp/
sudo chown -R www-data:www-data /var/www/MISP/app/files/
sudo chmod -R 750 /var/www/MISP/app/Config/
```

---

## 11. Performance Tuning

Source: https://misp-project.org/misp-performance-tuning/

| Area | Action |
|---|---|
| MariaDB buffer pool | Set `innodb_buffer_pool_size` to 50–75% of RAM |
| Redis | Allocate 1–4 GB, use `allkeys-lru` eviction |
| PHP OPcache | Enable `opcache.enable=1`, `opcache.memory_consumption=256` |
| Workers | Increase `NUM_WORKERS_CACHE` for many feeds |
| PHP memory | `memory_limit = 512M` in php.ini |
| Advanced correlations | Disable unless specifically needed (`MISP.enable_advanced_correlations = false`) |
| Correlation Engine | Consider disabling per-event if performance degrades |

**PHP OPcache settings (`/etc/php/8.x/apache2/php.ini`):**
```ini
opcache.enable=1
opcache.memory_consumption=256
opcache.interned_strings_buffer=8
opcache.max_accelerated_files=4000
opcache.revalidate_freq=2
```
