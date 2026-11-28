# ডিপ্লয় গাইড — GitHub → Docker → সার্ভার

```
আপনার কম্পিউটার ──git push──▶ GitHub ──Actions──▶ টেস্ট ▶ Docker image (ghcr.io) ▶ SSH ▶ সার্ভার
                                                                                   ├─ Caddy  (HTTPS, সব ডোমেইনে)
                                                                                   ├─ Django (gunicorn)
                                                                                   └─ PostgreSQL
```

একবার সেটআপ করার পর শুধু `git push` করলেই নতুন ভার্সন সার্ভারে চলে যাবে।

---

## ধাপ ১ — GitHub-এ কোড তোলা

1. github.com → **New repository** → নাম দিন (যেমন `vetsite`) → **Private** রাখুন → কোনো README/.gitignore যোগ করবেন না।
2. প্রজেক্ট ফোল্ডারে (প্রথমবার):

```bash
git commit -m "Initial commit: VetSite Pro"
```

```bash
git remote add origin https://github.com/<আপনার-ইউজারনেম>/vetsite.git
```

```bash
git push -u origin main
```

> `.env`, `db.sqlite3`, `media/`, `dev_admin_credentials.txt` — এগুলো `.gitignore`-এ আছে, GitHub-এ যাবে না।

---

## ধাপ ২ — সার্ভার ও ডোমেইন

- **সার্ভার:** Ubuntu 24.04 VPS, কমপক্ষে 2 GB RAM (DigitalOcean, Hetzner, Vultr, Contabo — যেকোনো একটি)।
- **ডোমেইন:** প্ল্যাটফর্মের জন্য একটি (যেমন `vetsitepro.com`)।
- **DNS রেকর্ড** (ডোমেইন প্রোভাইডারের প্যানেলে):

| Type | Name | Value |
|---|---|---|
| A | `@` | সার্ভারের IP |
| A | `*` | সার্ভারের IP  ← প্রতিটি ডাক্তারের সাবডোমেইন (kajol.vetsitepro.com) |

- **ডাক্তারের নিজস্ব ডোমেইন** (যেমন `drmehedihasankajol.com`): সেই ডোমেইনের `@` ও `www` → A রেকর্ড → একই সার্ভারের IP। তারপর সুপার অ্যাডমিন ড্যাশবোর্ডে ডাক্তারের “নিজস্ব ডোমেইন” ঘরে ডোমেইনটি লিখুন। HTTPS সার্টিফিকেট Caddy নিজে থেকে নিয়ে নেবে।

---

## ধাপ ৩ — সার্ভার প্রস্তুত (একবারই)

সার্ভারে root হিসেবে SSH করে:

```bash
curl -fsSL https://raw.githubusercontent.com/<ইউজারনেম>/vetsite/main/deploy/server-setup.sh -o setup.sh && sudo bash setup.sh
```

(রিপো private হলে ফাইলটি কপি করে নিন: `scp deploy/server-setup.sh root@SERVER_IP:` তারপর `sudo bash server-setup.sh`)

এটি Docker ইনস্টল করবে, `deploy` নামে একটি ইউজার বানাবে, `/opt/vetsite` ফোল্ডার তৈরি করবে এবং ফায়ারওয়ালে 22/80/443 খুলবে।

### `.env` ফাইল তৈরি

```bash
sudo -u deploy nano /opt/vetsite/.env
```

রিপোর [.env.example](.env.example) কপি করে আসল মান বসান:
- `DJANGO_SECRET_KEY` ও `POSTGRES_PASSWORD` — লম্বা র‍্যান্ডম স্ট্রিং (`python3 -c "import secrets; print(secrets.token_urlsafe(50))"`)
- `PLATFORM_DOMAIN=vetsitepro.com`
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://vetsitepro.com,https://*.vetsitepro.com`
- `ACME_EMAIL` — আপনার ইমেইল (SSL সার্টিফিকেটের নোটিশের জন্য)
- `WEB_IMAGE=ghcr.io/<ইউজারনেম>/vetsite:latest`

---

## ধাপ ৪ — GitHub Actions-এর জন্য SSH কী ও টোকেন

**SSH কী** (নিজের কম্পিউটারে):

```bash
ssh-keygen -t ed25519 -f ~/.ssh/vetsite_deploy -N "" -C "github-actions"
```

- পাবলিক কী সার্ভারে যোগ করুন: `~/.ssh/vetsite_deploy.pub`-এর লেখাটি সার্ভারের `/home/deploy/.ssh/authorized_keys`-এ পেস্ট করুন।
- প্রাইভেট কী (`~/.ssh/vetsite_deploy`) — নিচের `SERVER_SSH_KEY` সিক্রেটে দেবেন।

**GHCR টোকেন:** GitHub → Settings → Developer settings → Personal access tokens (classic) → **Generate** → শুধু `read:packages` টিক দিন।

**রিপোর সিক্রেট** — GitHub রিপো → Settings → Secrets and variables → Actions → **New repository secret**:

| নাম | মান |
|---|---|
| `SERVER_HOST` | সার্ভারের IP |
| `SERVER_USER` | `deploy` |
| `SERVER_SSH_KEY` | প্রাইভেট কী-এর পুরো লেখা |
| `GHCR_PULL_TOKEN` | উপরের টোকেন |
| `SERVER_PORT` | (ঐচ্ছিক) SSH পোর্ট 22 না হলে |

---

## ধাপ ৫ — প্রথম ডিপ্লয়

যেকোনো পরিবর্তন `main`-এ push করুন (অথবা GitHub → Actions → **CI / Deploy** → **Run workflow**)।
Actions-এ তিনটি ধাপ সবুজ হলে (check → build → deploy) সার্ভারে প্রথমবার:

```bash
cd /opt/vetsite && docker compose exec web python manage.py createsuperuser
```

```bash
cd /opt/vetsite && docker compose exec web python manage.py seed
```

এখন `https://vetsitepro.com/dashboard/`-এ সুপার অ্যাডমিন হিসেবে লগইন করে ডাক্তার যোগ করুন।

---

## প্রতিদিনের কাজ

| কাজ | কমান্ড (সার্ভারে, `/opt/vetsite`-এ) |
|---|---|
| লগ দেখা | `docker compose logs -f web` |
| সব কন্টেইনারের অবস্থা | `docker compose ps` |
| রিস্টার্ট | `docker compose restart web` |
| ডাটাবেস ব্যাকআপ | `docker compose exec -T db pg_dump -U vetsite vetsite \| gzip > backup-$(date +%F).sql.gz` |
| রিস্টোর | `gunzip -c backup.sql.gz \| docker compose exec -T db psql -U vetsite vetsite` |
| ছবি (media) ব্যাকআপ | `docker run --rm -v vetsite_media:/m -v $PWD:/b alpine tar czf /b/media-$(date +%F).tgz -C /m .` |

**স্বয়ংক্রিয় দৈনিক ব্যাকআপ** — `crontab -e` (deploy ইউজার):

```
0 3 * * * cd /opt/vetsite && docker compose exec -T db pg_dump -U vetsite vetsite | gzip > /opt/vetsite/backups/db-$(date +\%F).sql.gz && find /opt/vetsite/backups -mtime +14 -delete
```

(আগে `mkdir -p /opt/vetsite/backups` করে নিন। ব্যাকআপ মাঝে মাঝে সার্ভারের বাইরেও কপি রাখুন।)

---

## সমস্যা হলে

- **Actions-এ deploy ধাপ ব্যর্থ:** `SERVER_HOST`, `SERVER_USER`, `SERVER_SSH_KEY` ঠিক আছে কি না; সার্ভারে পাবলিক কী যোগ হয়েছে কি না দেখুন।
- **সার্ভারে image pull ব্যর্থ:** `GHCR_PULL_TOKEN`-এ `read:packages` আছে কি না দেখুন।
- **HTTPS আসছে না:** DNS ঠিকমতো সার্ভারের IP-তে যাচ্ছে কি না (`dig +short kajol.vetsitepro.com`), এবং ডাক্তার ড্যাশবোর্ডে যোগ করা আছে কি না — Caddy শুধু পরিচিত ডোমেইনের জন্য সার্টিফিকেট নেয়। `docker compose logs caddy` দেখুন।
- **“এই ঠিকানায় কোনো সাইট নেই”:** সাবডোমেইন/ডোমেইনটি সুপার অ্যাডমিন → ডাক্তার / ক্লায়েন্ট-এ ঠিকভাবে লেখা আছে কি না দেখুন।
