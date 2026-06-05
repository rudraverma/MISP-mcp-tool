# MISP Installation Reference

Source: https://www.misp-project.org/download/ · https://github.com/MISP/misp-docker · https://misp.github.io/MISP/

---

## Version Note

- **MISP 2.4** — End of Life (security fixes only). Do not deploy new instances.
- **MISP 2.5** — Current release. All new deployments must use 2.5.

---

## Option 1 — Docker (Recommended for Most Deployments)

**Official repo:** https://github.com/MISP/misp-docker  
**Requirements:** Docker Engine 25+ · Docker Compose plugin 2.17+

### Quick Start

```bash
# 1. Clone the official repo
git clone https://github.com/MISP/misp-docker.git
cd misp-docker

# 2. Copy and review the environment file
cp template.env .env

# 3. Edit .env — at minimum review these:
#   MYSQL_PASSWORD=<alphanumeric, no special chars>
#   MISP_MODULES_FQDN=http://misp-modules
#   NUM_WORKERS_DEFAULT=5

# 4. Pull images and start
docker compose pull
docker compose up -d

# 5. First login
# URL:  https://localhost
# User: admin@admin.test
# Pass: admin  (change immediately)
```

### Key Environment Variables

```bash
# Database
MYSQL_HOST=db
MYSQL_USER=misp
MYSQL_PASSWORD=example        # alphanumeric only
MYSQL_DATABASE=misp

# Workers (tune to server CPU)
NUM_WORKERS_DEFAULT=5
NUM_WORKERS_PRIO=5
NUM_WORKERS_EMAIL=5
NUM_WORKERS_UPDATE=1
NUM_WORKERS_CACHE=5

# Modules
MISP_MODULES_FQDN=http://misp-modules

# Email
SMTP_PORT=25
```

### Production Volume Mounts

Add to `docker-compose.yml` under the misp-core service:

```yaml
volumes:
  - "./ssl/:/etc/nginx/certs/"          # SSL certificates
  - "./configs/:/var/www/MISP/app/Config/"
  - "./logs/:/var/www/MISP/app/tmp/logs/"
  - "./files/:/var/www/MISP/app/files/"
  - "./gnupg/:/var/www/MISP/.gnupg/"
```

**SSL certificate filenames expected:**
- `ssl/cert.pem` — server certificate
- `ssl/key.pem` — private key
- `ssl/ca.pem` — optional CA chain

### High-Availability (Multiple Containers Behind Load Balancer)

These values must be **identical** across all containers:

```bash
SALT=[static-random-string]
UUID=[static-uuid]
BASE_URL=https://misp.yourdomain.com
ENCRYPTION_KEY=[static-key]
ADMIN_EMAIL=admin@admin.test
ADMIN_ORG=YourOrg
MISP_EMAIL=misp@yourdomain.com
GPG_PASSPHRASE=[static-passphrase]
```

### Authentication Options (Docker)

**LDAP:**
```bash
LDAPAUTH_ENABLE=true
LDAPAUTH_SERVER=ldap://your-ldap-server
LDAPAUTH_STARTTLS=true
LDAPAUTH_BASEDN=dc=example,dc=com
LDAPAUTH_USERDN=cn=misp,dc=example,dc=com
LDAPAUTH_USERPASS=yourpassword
LDAPAUTH_FILTER=(mail=%s)
LDAPAUTH_EMAILFIELD=mail
LDAPAUTH_FULLNAMEFIELD=cn
```

**OIDC:**
```bash
OIDC_ENABLE=true
OIDC_PROVIDER_URL=https://your-idp/.well-known/openid-configuration
OIDC_CLIENT_ID=misp-client
OIDC_CLIENT_SECRET=your-secret
OIDC_REDIRECT_URI=https://misp.yourdomain.com/users/login
```

### Custom Root CA

```yaml
volumes:
  - "./rootca.pem:/usr/local/share/ca-certificates/rootca.crt"
```

### MISP-Guard Proxy (Optional)

```bash
# In .env:
COMPOSE_PROFILES=misp-guard
PROXY_ENABLE=true
PROXY_HOST=misp-guard
PROXY_PORT=8888
GUARD_PORT=8888
```

### Database Backup / Restore

```bash
# Backup (stop first for consistency)
docker compose stop
tar -cvzf misp_mysql_backup_$(date +%Y%m%d).tar.gz \
  /var/lib/docker/volumes/misp-docker_mysql_data/
docker compose start

# Restore
docker compose stop
tar -xvzf misp_mysql_backup_YYYYMMDD.tar.gz \
  -C /var/lib/docker/volumes/misp-docker_mysql_data/ --overwrite
docker compose start
```

### Troubleshooting Docker Build

```bash
# Full clean rebuild
docker compose down
docker system prune -f
docker compose --verbose build --no-cache 2>&1 | tee build.log
docker compose up -d
```

---

## Option 2 — Ubuntu 24.04 Bare Metal (Official Installer)

**Recommended for production on bare metal or VMs.**

```bash
# Download and run the official installer
wget -O /tmp/INSTALL.sh \
  https://raw.githubusercontent.com/MISP/MISP/refs/heads/2.5/INSTALL/INSTALL.ubuntu2404.sh
chmod +x /tmp/INSTALL.sh
sudo /tmp/INSTALL.sh
```

The installer handles: Apache/Nginx, MariaDB, Redis, PHP, CakePHP, GPG, workers, and initial database seeding.

### Post-Install Steps (Bare Metal)

```bash
# 1. Set base URL
sudo -u www-data /var/www/MISP/app/Console/cake Admin setSetting \
  MISP.baseurl "https://misp.yourdomain.com"

# 2. Generate GPG key for encrypted notifications
sudo -u www-data gpg --homedir /var/www/MISP/.gnupg \
  --full-generate-key

# 3. Start background workers
sudo -u www-data bash /var/www/MISP/app/Console/worker/start.sh

# 4. Enable workers at boot
sudo systemctl enable misp-workers
```

### Upgrading 2.4 → 2.5

```bash
wget -O /tmp/UPGRADE.sh \
  https://raw.githubusercontent.com/MISP/MISP/refs/heads/2.5/INSTALL/UPGRADE.ubuntu2404.sh
chmod +x /tmp/UPGRADE.sh
sudo /tmp/UPGRADE.sh
```

---

## Option 3 — VM / OVA

Download a pre-built OVA from https://www.misp-project.org/download/

- Import in VMware or VirtualBox
- Default credentials printed on console at boot
- Change passwords and base URL immediately after import

**OVA post-import checklist:**
1. Change admin password
2. Set correct base URL: Administration → Server Settings → MISP → baseurl
3. Generate new GPG key
4. Restart workers
5. Run Administration → Diagnostics and resolve any red items

---

## Option 4 — Ansible / Puppet / RPM

```bash
# Ansible role (community-maintained)
ansible-galaxy install StamusNetworks.MISP

# Puppet module
puppet module install puppet-misp   # CentOS 7

# RPM packages (RHEL/CentOS)
# See: https://github.com/amuehlem/MISP-RPM
```

---

## Post-Installation Checklist (All Methods)

1. **Change default credentials** — admin@admin.test / admin
2. **Set base URL** — Administration → Server Settings → MISP → baseurl
3. **Configure email** — Administration → Server Settings → MISP → SMTP settings
4. **Load default feeds** — Sync Actions → List Feeds → Load default feed metadata
5. **Enable feeds you want** — toggle Enabled + Caching per feed
6. **Run diagnostics** — Administration → Diagnostics (resolve all red items)
7. **Configure workers** — check Administration → Jobs / Workers are running
8. **Set up GPG** if using encrypted notifications
9. **Create your organisation** — Administration → Add Organisation
10. **Create sync users** if connecting to other MISP instances
