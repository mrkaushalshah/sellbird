# Deploying Sellbird on Your Ubuntu 24.04 VPS (`sellbird.sparqal.com`)

## 1. Authorize Gmail (`sparqalsystems@gmail.com`) on Your Windows PC First
Because the VPS has no browser, generate the Gmail OAuth refresh token locally once:

1. In Google Cloud Console, create a project → enable **Gmail API** → create an **OAuth Client ID** of type **Desktop app**.
2. Put `GMAIL_CLIENT_ID` and `GMAIL_CLIENT_SECRET` in your local `.env`.
3. Run in PowerShell:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -e .
   sellbird gmail auth
   ```
4. Sign in with `sparqalsystems@gmail.com`. This creates `data/gmail_token.json`.

---

## 2. Prepare `/opt/sellbird` on the VPS (Non-Root User)
SSH into your VPS and create a dedicated `sellbird` user so it stays isolated from your client containers:

```bash
useradd -m -s /bin/bash sellbird || true
usermod -aG docker sellbird
mkdir -p /opt/sellbird/data
chown -R sellbird:sellbird /opt/sellbird
```

Clone the repo (or push this `feat/vps-openai` branch and pull it on the VPS):
```bash
sudo -u sellbird git clone -b feat/vps-openai <YOUR_REPO_URL> /opt/sellbird
```

Copy your local `data/gmail_token.json` from Windows to `/opt/sellbird/data/gmail_token.json`:
```powershell
scp data\gmail_token.json root@<VPS_IP>:/opt/sellbird/data/gmail_token.json
```
Then on the VPS fix ownership:
```bash
chown sellbird:sellbird /opt/sellbird/data/gmail_token.json
```

---

## 3. Configure `.env` and `sellbird.local.yaml` on the VPS
Create `/opt/sellbird/.env` (from `.env.example`) with:
```env
OPENAI_API_KEY=sk-...
GMAIL_CLIENT_ID=...
GMAIL_CLIENT_SECRET=...
SERPER_API_KEY=...
```

Create `/opt/sellbird/sellbird.local.yaml` so `git pull` never conflicts:
```yaml
persona:
  name: "Kaushal Shah"
  company: "Sparqal"
  role: "Business Development"
  email: "sparqalsystems@gmail.com"
  tone: "professional, consultative, confident"

channels:
  email:
    enabled: true
    provider: "gmail"
    max_daily_sends: 20
    require_approval: true

usage:
  quiet_hours:
    start: "22:00"
    end: "07:00"
    timezone: "Asia/Kolkata"

brain:
  provider: "openai"
  model: "gpt-4o-mini"
```

---

## 4. Build and Start Sellbird via Docker Compose
```bash
cd /opt/sellbird
export SELLBIRD_UID=$(id -u sellbird) SELLBIRD_GID=$(id -g sellbird)
sudo -u sellbird -E docker compose -f docker-compose.vps.yml build
sudo -u sellbird -E docker compose -f docker-compose.vps.yml up -d
sudo -u sellbird docker compose -f docker-compose.vps.yml logs sellbird
```
The logs will print your dashboard unlock token/URL.

---

## 5. Enable Nginx + SSL for `sellbird.sparqal.com`
Since Cloudflare SSL is set to **Full**:
- **If using Cloudflare Origin Cert** (recommended): place your cert/key at `/etc/ssl/cloudflare/sparqal.com.pem` and `.key` (or match the path your other `.sparqal.com` Nginx configs use).
- **Or if using Let's Encrypt**: comment out the Cloudflare cert lines and run `certbot --nginx -d sellbird.sparqal.com`.

Enable the site and reload Nginx (without touching any client configs):
```bash
cp /opt/sellbird/deploy/nginx-sellbird.sparqal.com.conf /etc/nginx/sites-available/sellbird.sparqal.com.conf
ln -sf /etc/nginx/sites-available/sellbird.sparqal.com.conf /etc/nginx/sites-enabled/sellbird.sparqal.com.conf
nginx -t && systemctl reload nginx
```

Open `https://sellbird.sparqal.com` with the unlock token from the container logs!
