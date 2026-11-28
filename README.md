# VetSite Pro — website platform for veterinary doctors (SaaS)

Started as Dr. Mehedi Hasan Kajol's site; now one codebase serves many doctors. Each doctor gets their own
site, theme, data and login. The super admin (platform owner) manages doctors, plans, promotions and the developer credit.

## Roles
| Role | Login | Can do |
|---|---|---|
| Super admin | Django superuser (`is_superuser`) | Everything: add doctors, set plan/fee/expiry, switch into any doctor's dashboard, run promotions, edit developer credit |
| Doctor admin | user linked to a doctor via `Membership` | Only their own site's content, bookings, messages, settings and theme |

## How sites are found (tenancy)
- `PLATFORM_DOMAIN` itself (e.g. `vetsitepro.deenagro.com`) → **VetSite Pro landing page** (features, pricing, demo link, lead form). Text, prices and demo link are edited in super admin → ল্যান্ডিং ও ক্রেডিট; enquiries appear under আগ্রহী ডাক্তার.
- `<slug>.PLATFORM_DOMAIN` → that doctor's site (dev: `http://drkajol.localhost:8002`)
- Custom domain on the doctor (e.g. `drmehedihasankajol.com`) → that doctor's site
- `127.0.0.1` (local dev only) → `DEFAULT_TENANT_SLUG`; dev landing page is `http://localhost:8002`, Kajol: `http://drkajol.localhost:8002`
- A switched-off doctor's site shows a "temporarily closed" page; their dashboard still works.

## Revenue features
- **Plans**: free (shows ads) / basic / pro (ad-free) with monthly fee and paid-until date; overdue doctors see a warning in their dashboard.
- **Promotions** (super admin → প্রমোশন / বিজ্ঞাপন): your own product ads in 3 places: website top bar, sponsored cards (home + sidebars), doctor dashboard banner. Target all or selected doctors, schedule dates, track views/clicks/CTR (`/go/<id>/`).
- **Developer credit**: "Developed by …" with Facebook/phone/WhatsApp in every site and dashboard footer; can be hidden per doctor (white-label).

Django 6 + Django Templates + hand-written responsive CSS (no build step).

## Run locally
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed          # creates Dr. Kajol's site (first doctor) with full content
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```
Site: http://127.0.0.1:8000 · **Dashboard: http://127.0.0.1:8000/dashboard/** · Django admin (backup): /admin/

## Custom dashboard (`/dashboard/`)
Branded Bangla dashboard for the doctor, in the `dashboard` app:
- **ওভারভিউ** — this month's revenue, pending payments, 14-day booking chart, status breakdown, recent bookings/messages
- **বুকিং ও পেমেন্ট** — status tabs, search (name/phone/DK code/TrxID), change status inline, detail page with "পেমেন্ট পেয়েছি", WhatsApp/call the customer
- **বার্তা** inbox, **সাইট সেটিংস**, and full add/edit/delete for every content section
- Add a new model to `dashboard/registry.py` and it gets list/add/edit/delete pages automatically.
Only staff users can log in.

## What the Django admin manages (backup)
- **সাইট সেটিংস** — name, photo, phone, WhatsApp number, bKash/Nagad/Rocket numbers, stats
- **সেবাসমূহ** (6 services, each with its own detail page), **অনলাইন কোর্স**, **আমাদের খামার**
- **প্রোডাক্টস** (shows "শীঘ্রই আসছে" until marked available), **ব্লগ**, **রিভিউ**, **গ্যালারি** (images + YouTube)
- **শিক্ষা ও কর্মজীবন** timeline on the About page
- **বুকিং ও পেমেন্ট** — every booking with status (পেমেন্ট বাকি → পেমেন্ট হয়েছে → নিশ্চিত → সম্পন্ন), bulk actions, one-click WhatsApp chat
- **যোগাযোগ বার্তা** from the contact form

## Booking & payment flow
1. Visitor fills `/booking/` (service or course). Fee is computed on the server.
2. Success page shows a booking code (e.g. `DK00012`), the bKash/Nagad numbers with copy buttons.
3. "WhatsApp-এ পেমেন্ট নিশ্চিত করুন" opens WhatsApp with all booking details pre-filled.
4. Doctor verifies the transaction and updates the status in admin.

A real gateway (SSLCommerz / bKash PGW) can be added later in `main/views.py` without changing the models.

## Production
**Step-by-step (Bangla): [DEPLOY.md](DEPLOY.md)** — GitHub → GitHub Actions → Docker image on GHCR → server via SSH (Caddy + Django + Postgres).

Set env vars: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, `PLATFORM_DOMAIN=yourplatform.com`, `DEFAULT_TENANT_SLUG=kajol`,
`DJANGO_ALLOWED_HOSTS=.yourplatform.com,drmehedihasankajol.com,www.drmehedihasankajol.com` (add each custom domain).
DNS: wildcard `*.yourplatform.com` → server; each custom domain's A record → server; HTTPS via a wildcard cert + per-domain certs (e.g. Caddy on-demand TLS).
Run `collectstatic`, serve with gunicorn + nginx (or a PaaS), and switch SQLite → PostgreSQL for scale.
Slugs (URLs) should be written in English in the admin, e.g. `farm-visit`.
