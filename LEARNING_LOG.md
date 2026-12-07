# ProcureScale — Learning Log

> A hands-on system design journey: build a real B2B procurement app, introduce scaling problems, measure, fix, and document trade-offs.
>
> **Started:** 11 Nov 2026 · **Learner background:** Strong Angular developer, new to Django/Python backend & Docker
> **History:** Days 1 planning + steps 1–9.3 done with ChatGPT; continued with Claude Code from step 9.3.
>
> **Learning style:** use Angular analogies wherever helpful (services, routing, dependency injection, component boundaries, data flow). If a backend concept feels abstract, compare it to the equivalent Angular pattern to make it concrete.
>
> **Working pattern for future sessions:**
> - when a new code change is introduced, explain the exact purpose of the code and why it exists
> - give a small real-world example for each concept before moving on
> - after the code is understood, ask 1–2 meaningful design questions that help connect the lesson to actual system design decisions
> - once a pattern is learned, the next time it can be copied and reused with quick validation, not re-explained from scratch
> - keep the learning session focused on behavior, trade-offs, and scaling problems, not just syntax
> - do not change code until the learner explicitly says to proceed
> - if the learner asks for direction only, give direction and explanation first, then wait for approval before editing files
> - **update this log at the end of every step** (the learner may close the session at any time). Always keep section 0 current.

---

## 0. ▶ RESUME HERE (read first in every new session)

**Last updated:** 7 Dec 2026 (Mon) · **Master roadmap:** Week 10 of 36 (started 6 Oct 2026), Phase A (backend depth) · **Pace:** fast and brief (Claude gives the code with one-line notes, learner types it). No DSA talk in sessions.
**Goal:** 28–35 LPA as early as possible (fallback band), stretch target 40 LPA.

**Exact next step:** set compose back to `--workers 4` (Step 5.4: 17 workers gave no gain). Commit Days 2–5. Then start the **auth/middleware week**, step 6.1: a timing/query-count middleware (`X-Response-Time`, `X-Query-Count` headers): query-count/timing middleware → JWT + refresh → RBAC → pytest-django (running ~1 week behind the revised schedule; Redis week after).
- Optional to fill in: open question from Step 4.3 (`?status=FOO`: empty list vs ignore vs 400?).

**Code state:** PR CRUD API (pagination PAGE_SIZE 20 since Step 4.1; exact-match `?department=&status=` filter since Step 4.3; no auth yet; composite index `pr_dept_status_created_idx` added in Step 3.3), RFQ + PO models with list/CRUD APIs at `/api/rfqs/` and `/api/purchase-orders/` (N+1 fixed with `select_related` in Step 3.5), `POST /api/rfqs/{id}/award/` with `atomic()` + `select_for_update()` (Step 4.4), backend served by **gunicorn, 4 workers** (compose `command:`, since Step 5.3), k6 script `loadtest/pr_list.js` (200 VUs, no think time), Angular 21 dev app at `frontend/procure-scale-ui` (via proxy, paginated table with Prev/Next since Step 4.2), and 10,000 PRs / 5,000 RFQs / 2,500 POs seeded with `created_at` spread over 1 year.

### Daily structure (from the master roadmap: never skip DSA)
| Block | Time | Now |
|---|---|---|
| DSA (by hand, no AI) | 1.25 h | Weeks 1–8 patterns: arrays, two pointers, sliding window, binary search, linked lists, stacks, trees. **Target 70 by end of Phase A** |
| System design | 1 h | **ProcureScale experiments** + 15 min of theory reading (DDIA ch. 1–5) |
| Core track | 1.75 h | **ProcureScale build** (= Phase A backend depth) |

**DSA tracker:** solved so far = `?` (learner will share later; sessions focus on roadmap work, not DSA) · Friday check: did I build, solve or explain something out loud this week?

### How ProcureScale maps onto the 9-month roadmap
The GPT 8-week ProcureScale plan **is aligned** with the master roadmap. It is the hands-on vehicle for Phase A (core track) and the Weeks 1–8 system design fundamentals (SD track) together. There are three gaps:
1. It started in Week 6, so Phase A will run about 4–5 weeks late. The roadmap allows "Backend shaky at week 8 → extend Phase A".
2. It was missing some Phase A items: Django internals (middleware, lazy querysets), **transactions / `select_for_update` / isolation levels**, **N+1**, **JWT + RBAC**, pytest, CI and GCP deploy. These are added below.
3. ProcureScale weeks 5–8 (DB scaling, consistent hashing, CDN, failure sim) overlap with later phases, so they move there instead of delaying the AI phase.

### Revised schedule (decided 18 Nov 2026)
| Dates (Mon–Fri) | ProcureScale work | Roadmap item covered |
|---|---|---|
| **18–27 Nov** | Finish Week 1 baseline: 2.3 seed + measure → Day 3 `EXPLAIN ANALYZE` + indexes → RFQ/PO APIs + **N+1** (`select_related`/`prefetch_related`) → **award RFQ → PO in `transaction.atomic` + `select_for_update`** (prevent double POs) → Day 4 pagination + filtering → Day 5 k6 baseline | Phase A wks 3–4 (ORM, SQL, indexes, transactions) · SD: indexing |
| **30 Nov–4 Dec** | Write a query-count/timing **middleware**, lazy querysets · **JWT + refresh**, RBAC permissions, tenant isolation, error handling, versioning · **pytest-django** tests | Phase A wks 1–2 · SD: HTTP/REST, auth |
| **7–11 Dec** | **Redis**: cache-aside on PR list, TTL, invalidation, **rate limiting** · measure off vs on, kill Redis | Phase A wk 5 · SD: caching |
| **14–18 Dec** | **Celery**: async RFQ notifications, PDF of PO, retries, **idempotency**, scheduled task | Phase A wk 6 · SD: queues, delivery guarantees |
| **21 Dec–1 Jan** | **Nginx + 3 instances** (kill one) · **GitHub Actions CI** · deploy to **GCP Cloud Run + Cloud SQL** | Phase A wks 7–8 · SD: load balancing |
| **~1 Jan** | ✅ **Phase A checkpoint:** build and deploy an API with auth + Postgres + Redis + Celery, without a tutorial | |
| Jan → | Phase B: capstone (AI knowledge base, React) + Phase C: AI. Capstone backend goes faster because the patterns repeat. SD track switches to classic HLD problems (2/week) | Phases B–C |

**Moved out of ProcureScale:** read replicas/partitioning → SD hour (DDIA ch. 5–6) · consistent hashing → hand-written Python hash ring during the HLD "distributed cache" problem · CDN/object storage/signed URLs → capstone document upload (Cloud Storage) · failure simulation → Phase D load testing.

**"30+ asap" adjustment:** start practice interviews at mid-tier (28–35 band) companies from **~mid-March 2027** (end of Phase C), not May. ProcureScale and the capstone are the system design case studies. Top-tier loops stay in May–June.

### Rules (master roadmap + learning pattern)
- First time with a concept: **the learner writes it** from the docs → then Claude reviews ("what breaks at scale?"). Repeated patterns: Claude may write them.
- Every experiment follows the 6-step cycle: build without the technology → find the problem → add it → **measure** → break it → write down trade-offs. **Never optimize before measuring.**
- Only Claude Code in the "Claude Code" panel; the VS Code "Chat" tab is Copilot.

---

## Table of contents

0. [Resume here](#0--resume-here-read-first-in-every-new-session)
1. [Why this project](#1-why-this-project)
2. [The 8-week plan](#2-the-8-week-plan)
3. [How to approach every practical](#3-how-to-approach-every-practical)
4. [Architecture & tech stack](#4-architecture--tech-stack)
5. [Folder structure](#5-folder-structure)
6. [Day 1 — step-by-step log](#6-day-1--step-by-step-log)
7. [Concept notes (Angular ↔ Django/Docker)](#7-concept-notes-angular--djangodocker)
8. [Errors hit & fixes](#8-errors-hit--fixes)
9. [Command cheat sheet](#9-command-cheat-sheet)
10. [System design questions to answer](#10-system-design-questions-to-answer)
11. [Current status & next steps](#11-current-status--next-steps)

---

## 1. Why this project

- I already know the terminology: caching, load balancing, consistent hashing, message queues, DB sharding, CDN.
- **Goal:** stop consuming theory, start building. Knowing what Redis does ≠ understanding what happens when you introduce it.
- I'm ~5 weeks into my 9-month roadmap (started Oct 2026). **Not late — adjust and keep moving, don't restart.**
- Roadmap change: instead of theory-first system design (Weeks 1–8 fundamentals, 9–16 HLD…), do **practical system design from Week 1**.

| Old approach | New approach |
|---|---|
| Learn caching | Implement Redis caching |
| Learn load balancing | Run multiple app instances behind Nginx |
| Learn message queues | Implement async processing (Celery) |
| Learn sharding | Understand partitioning, simulate sharding |
| Learn consistent hashing | Build a small distributed cache simulation |
| Learn CDN | Serve static assets through a CDN |
| Solve HLD questions | Design the system I actually built |

**Why procurement?** My day job's B2B app already has PR / RFQ / PO / CRM workflows — real domain, better than another URL-shortener clone.

**Business workflow:**
```
Purchase Requisition (PR)  → employee requests something to buy
        ↓
Request for Quotation (RFQ) → procurement asks vendors for quotes
        ↓
Purchase Order (PO)        → selected vendor gets the order
```

---

## 2. The 8-week plan

| Week | Topic | Key tasks | Experiment | Deliverable |
|---|---|---|---|---|
| **1** | Baseline | Auth, PR/RFQ/PO APIs, Postgres, pagination & filtering, indexes, deploy | Generate 10,000 PRs, measure API response times | Working app + baseline metrics |
| **2** | Caching (Redis) | Cache PR/PO reads, TTL, invalidation on change | 1,000 identical requests: cache off vs on | Caching layer with measured hit ratio |
| **3** | Queues & background jobs | Celery + Redis, PDF generation in background, async RFQ notifications, retries, idempotency | Submit 1,000 RFQ notifications, watch workers | Async processing system |
| **4** | Load balancing | 3 backend instances, Nginx reverse proxy, health checks, kill one instance | 1 instance vs 3 under load | Horizontally scalable app |
| **5** | Database scaling | Slow-query analysis, indexes, read replicas, partitioning, tenant sharding design | Query perf before/after index + partition | Documented DB scaling strategy |
| **6** | Consistent hashing | Python hash ring, virtual nodes, add/remove nodes | Modulo hashing vs consistent hashing when a node is added | Distributed hashing simulation |
| **7** | CDN & object storage | RFQ attachments to object storage, CDN static assets, cache headers, signed URLs | Cache invalidation | CDN-backed assets & documents |
| **8** | Production simulation | Load test everything, CPU/mem, latency, kill Redis, kill DB, document failures | Failure scenarios | Production-style architecture + measurements |

### Week 1 day-by-day

| Day | Focus |
|---|---|
| Day 1 | Project setup + first API ✅ |
| Day 2 | Complete PR CRUD + database design |
| Day 3 | SQL queries, indexes, `EXPLAIN ANALYZE` |
| Day 4 | Pagination, filtering, performance |
| Day 5 | Baseline load testing with k6 (reference point for Redis in Week 2) |

**By the end I should be able to:** explain *why/when* Redis (not just how), run instances behind a load balancer, build queue/worker workflows, explain replication/partitioning/sharding, implement consistent hashing myself, integrate a CDN, measure performance under load, and discuss trade-offs using my own project in interviews.

---

## 3. How to approach every practical

**The 6-step cycle (most important rule):**

1. **Build without the technology** — e.g. PR listing API without Redis.
2. **Identify the problem** — why is the DB getting so many repeated queries?
3. **Introduce the technology** — add Redis.
4. **Measure the difference** — response time, throughput, DB load, cache hit ratio.
5. **Break the system** — stop Redis. Does the app still work?
6. **Document trade-offs** — what improved, what got more complex, what happens at 10x?

**Metrics table to fill for every experiment:**

| Metric | Before | After |
|---|---|---|
| Average response time | | |
| P95 latency | | |
| Requests/second | | |
| Database queries | | |
| CPU utilization | | |
| Error rate | | |

**k6 load test template:**
```js
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 50, duration: '1m' };

export default function () {
  const res = http.get('http://localhost:8000/api/purchase-requisitions/');
  check(res, { 'status is 200': (r) => r.status === 200 });
}
```

**AI-assistance rule:** 1) write it myself → 2) check docs → 3) ask AI to explain/review → 4) close AI and rebuild it myself.

> Measure progress by real engineering problems solved, not technologies "learned".

---

## 4. Architecture & tech stack

**Principle: start as a modular monolith, NOT microservices.** Understand queries, transactions and bottlenecks before adding distributed complexity.

| Layer | Tech | Status |
|---|---|---|
| Frontend | Angular 21 (dev, via proxy) | ✅ running |
| Backend | Django 5.2 + Django REST Framework | ✅ running |
| Database | PostgreSQL 16 | ✅ running |
| Containers | Docker + Docker Compose | ✅ running |
| Reverse proxy / LB | Nginx | Week 4 |
| Cache | Redis | Week 2 |
| Workers | Celery | Week 3 |
| Messaging | Redis → GCP Pub/Sub | Week 3+ |
| Load testing | k6 | Day 5 |
| Cloud | GCP | later |

**Current (Day 1) architecture:**
```
Your PC
 ├── localhost:4200 ── Angular (ng serve, local)          [not yet]
 ├── localhost:8000 ──▶ [backend container: Django] ──"db:5432"──▶ [db container: Postgres] ──▶ postgres_data volume
 └── localhost:5432 ──────────────────────────────────────────────▶ [db container]
```

**Request lifecycle (e.g. "Create PR"):**
```
Angular form → POST /api/purchase-requisitions/
  → config/urls.py → procurement/urls.py (router)
  → PurchaseRequisitionViewSet
  → PurchaseRequisitionSerializer (validate JSON)
  → PurchaseRequisition model → SQL INSERT → PostgreSQL
  → serializer turns saved row back into JSON → 201 Created
```

---

## 5. Folder structure

```
ProcureScale/
├── .env                      # secrets/config — never commit
├── docker-compose.yml        # runs db + backend together
├── LEARNING_LOG.md           # this file
├── backend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── requirements.txt
│   ├── manage.py
│   ├── venv/                 # local only, not in Docker/Git
│   ├── config/               # project-level config ("the company")
│   │   ├── settings.py
│   │   ├── urls.py           # root routes
│   │   ├── asgi.py / wsgi.py # server entry points
│   └── procurement/          # business app ("one department")
│       ├── migrations/0001_initial.py
│       ├── models.py
│       ├── serializers.py
│       ├── views.py
│       ├── urls.py           # feature routes
│       ├── admin.py
│       └── tests.py
├── frontend/                 # Angular app (todo)
└── infrastructure/           # Nginx, deployment configs (later)
```

**Why `config` vs `procurement`?** `config` = global settings/routing; apps = business modules. Later: `accounts`, `vendors`, `notifications`, `analytics` apps — each owns its models/urls, `config` just mounts them. That's the "modular" in modular monolith.

---

## 6. Day 1 — step-by-step log

### ✅ Steps 1–3: Setup
- Installed Docker Desktop, Python 3.12, Node LTS, VS Code.
- Created `ProcureScale/` with `backend/`, `frontend/`, `infrastructure/`.
- `python -m venv venv` → `.\venv\Scripts\Activate.ps1` (if blocked: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`).
- Installed: `pip install "Django>=5.2,<6.0" djangorestframework "psycopg[binary]" django-cors-headers`

| Package | Purpose |
|---|---|
| Django | Backend framework |
| djangorestframework | Build REST APIs |
| psycopg[binary] | PostgreSQL driver |
| django-cors-headers | Let Angular (`:4200`) call Django (`:8000`) |

### ✅ Steps 4–5: Django project + app
- `django-admin startproject config .` — the **dot** = create here, no extra nested folder.
- `python manage.py startapp procurement`

| File | Responsibility |
|---|---|
| settings.py | App configuration |
| urls.py | URL routing |
| asgi.py / wsgi.py | Async / traditional server entry point |
| manage.py | Django CLI (like `ng`) |
| models.py | DB tables |
| views.py | Handle API requests |
| admin.py | Admin panel registration |
| migrations/ | Schema change history |

### ✅ Steps 6–7: settings.py — apps & CORS
```python
INSTALLED_APPS = [
    # django.contrib.* defaults...
    'rest_framework',
    'corsheaders',
    'procurement',
]
# MIDDLEWARE: 'corsheaders.middleware.CorsMiddleware' placed right BEFORE CommonMiddleware
CORS_ALLOWED_ORIGINS = ["http://localhost:4200"]
```
- `INSTALLED_APPS` = how Django discovers apps, models, migrations (like declaring modules/providers).
- **CORS:** `localhost:4200` and `localhost:8000` are different origins (different port). Browser blocks cross-origin calls unless the server allows that origin.

### ✅ Step 8: First run
- `python manage.py runserver` → rocket page at `http://127.0.0.1:8000`.
- runserver: loads settings → loads apps → middleware → starts HTTP server → listens.

### ✅ Step 9.2: requirements.txt
- `pip freeze > requirements.txt` → pinned versions (≈ `package-lock.json`). Others run `pip install -r requirements.txt` (≈ `npm ci`).

### ✅ Step 9.3: Dockerfile (`backend/Dockerfile`)
> Gotcha: Windows created `Dockerfile.txt` — must be exactly `Dockerfile`, no extension.
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```
| Line | Meaning |
|---|---|
| `FROM` | Base image: minimal Debian + Python 3.12 |
| `WORKDIR /app` | `mkdir /app && cd /app` inside the container |
| `COPY requirements.txt` + `RUN pip install` | Install deps **before** copying code → layer caching (same as `COPY package*.json` + `npm ci` in Node) |
| `COPY . .` | Copy source (minus `.dockerignore`) |
| `EXPOSE 8000` | **Documentation only** — doesn't publish the port |
| `CMD ... 0.0.0.0:8000` | Start command. `0.0.0.0` = accept outside connections; `127.0.0.1` inside a container = only the container itself (same as `ng serve --host 0.0.0.0`) |

Note: `runserver` is a dev server — not for production (we'll switch to gunicorn later).

### ✅ Step 9.3b: `.dockerignore` (`backend/.dockerignore`)
```
venv/
__pycache__/
*.pyc
db.sqlite3
.env
```
- `venv/` — like never copying `node_modules` into a Linux image; it has **Windows** binaries (e.g. psycopg-binary) that won't run on Linux. Container installs its own.
- `__pycache__`, `*.pyc` — compiled cache (≈ `.angular/cache`).
- `db.sqlite3` — Django's default local DB; we use Postgres.
- `.env` — secrets are injected at runtime, never baked into the image.

### ✅ Step 9.4: `.env` (project root)
```env
POSTGRES_DB=procurescale
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

DB_NAME=procurescale
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=db
DB_PORT=5432

DJANGO_SECRET_KEY=dev-only-secret-change-later
DJANGO_DEBUG=True
```
- ≈ Angular `environment.ts`, but read at **runtime**, and never committed.
- `POSTGRES_*` → read by the Postgres container to **create** the DB/user on first start.
- `DB_*` → read by Django to **connect**. Same values: one side creates, the other connects.
- `DB_HOST=db` (not `localhost`): each container is its own machine; `db` is the Compose service name, resolved by Docker's internal DNS.

### ✅ Step 9.5: `docker-compose.yml` (project root)
```yaml
services:
  db:
    image: postgres:16
    container_name: procurescale-db
    env_file: .env
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d procurescale"]
      interval: 5s
      retries: 5

  backend:
    build: ./backend
    container_name: procurescale-backend
    env_file: .env
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
    depends_on:
      db:
        condition: service_healthy

volumes:
  postgres_data:
```
| Piece | Meaning |
|---|---|
| `services:` | Containers to run; names double as hostnames |
| `image: postgres:16` | Prebuilt official image (like installing an npm package) |
| `build: ./backend` | Build our own image from the Dockerfile |
| `ports: "host:container"` | Actually publishes the port (unlike `EXPOSE`) |
| `volumes: postgres_data:...` | **Containers are disposable**; named volume keeps DB data across restarts |
| `volumes: ./backend:/app` | Bind-mount local code → edits in VS Code auto-reload Django (like `ng serve` watching) |
| `healthcheck` | `pg_isready` every 5s |
| `depends_on: service_healthy` | Don't start Django until Postgres is ready (≈ route resolver waiting for data) |

### ✅ Step 9.6: settings.py — env vars & Postgres
```python
import os

SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'local-dev-only')
DEBUG = os.getenv('DJANGO_DEBUG', 'False') == 'True'
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'procurescale'),
        'USER': os.getenv('DB_USER', 'postgres'),
        'PASSWORD': os.getenv('DB_PASSWORD', 'postgres'),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'CONN_MAX_AGE': 60,
    }
}
```
- `os.getenv('X', default)` — in Docker gets `db`, outside Docker falls back to `localhost`. One file, both environments.
- `== 'True'` — env vars are always strings; `bool('False')` is `True` in Python.
- `ALLOWED_HOSTS` — hostnames Django answers to (blocks fake `Host` headers).
- `CONN_MAX_AGE: 60` — **persistent connection reuse** (not a full pooler like PgBouncer). Opening a DB connection is expensive (network + auth). We'll measure this later.

### ✅ Step 9.7–9.8: First Docker run + migrate
```powershell
docker compose up --build -d
docker compose ps        # db: Up (healthy), backend: Up
docker compose logs backend
docker compose exec backend python manage.py migrate
```
- `--build` builds image, `-d` detached (background).
- `exec backend ...` = run a command **inside** the running container (uses container's Python, not my venv).
- `migrate` created Django's built-in tables (auth_user, sessions, admin…).
- Result: rocket page at `http://localhost:8000`, now served from Docker + Postgres. 🎉

### ✅ Step 10.1: PurchaseRequisition model (`procurement/models.py`)
```python
from django.db import models


class PurchaseRequisition(models.Model):

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    requisition_number = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    department = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.requisition_number} - {self.title}'
```
See [Model anatomy](#model-anatomy) below for the full breakdown.

### ✅ Step 10.2: Migrations
```powershell
docker compose exec backend python manage.py makemigrations procurement   # writes 0001_initial.py
docker compose exec backend python manage.py migrate                      # applies to Postgres
docker compose exec backend python manage.py sqlmigrate procurement 0001  # (optional) see the SQL
docker compose exec backend python manage.py showmigrations procurement   # [X] = applied
```
- `makemigrations` = **record** the change (commit this file) ≈ editing `package.json`.
- `migrate` = **apply** it to a DB (every dev/server runs it) ≈ `npm install`.
- Migrations = version control for DB schema.

### ✅ Step 10.3: Serializer (`procurement/serializers.py`)
> Gotcha: I first named it `serializer.py` — convention is **`serializers.py`** (plural).
```python
from rest_framework import serializers
from .models import PurchaseRequisition


class PurchaseRequisitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseRequisition
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']
```
- Converts **both ways**: model → JSON (≈ `JSON.stringify`) and JSON → validated data (≈ `FormGroup` + `Validators`).
- `ModelSerializer` auto-builds validators from the model (`max_length`, decimal, `choices`, `unique`) — rules written once in the model.
- `read_only_fields` = sent out in responses, ignored on input.
- ⚠️ `'__all__'` is convenient; real APIs list fields explicitly so new sensitive columns don't leak. Tighten later.

### ✅ Step 10.4: ViewSet (`procurement/views.py`)
```python
from rest_framework import viewsets
from .models import PurchaseRequisition
from .serializers import PurchaseRequisitionSerializer


class PurchaseRequisitionViewSet(viewsets.ModelViewSet):
    queryset = PurchaseRequisition.objects.all()
    serializer_class = PurchaseRequisitionSerializer
```
| Method | URL | Action |
|---|---|---|
| GET | `/api/purchase-requisitions/` | List |
| POST | `/api/purchase-requisitions/` | Create |
| GET | `/api/purchase-requisitions/1/` | Retrieve |
| PUT / PATCH | `/api/purchase-requisitions/1/` | Full / partial update |
| DELETE | `/api/purchase-requisitions/1/` | Delete |

- ≈ a generic Angular `CrudService<T>`: all logic inherited, I only configure data + conversion.
- `PurchaseRequisition.objects` = ORM entry point; `.all()` = `SELECT *`.
- **Querysets are lazy** (≈ RxJS Observable — nothing runs until subscribed/evaluated).
- This `queryset` line is the main lever for filtering/pagination/optimisation on Days 3–4.

### ✅ Step 10.5: Routing
`procurement/urls.py` (feature routes):
```python
from rest_framework.routers import DefaultRouter
from .views import PurchaseRequisitionViewSet

router = DefaultRouter()
router.register('purchase-requisitions', PurchaseRequisitionViewSet)

urlpatterns = router.urls
```
`config/urls.py` (root routes):
```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('procurement.urls')),
]
```
- `include()` ≈ Angular `loadChildren` — each app owns its routes; `config` mounts them.
- `DefaultRouter.register` auto-generates list + detail URL patterns.
- `urlpatterns` ≈ exported `Routes` array.
- Result: `http://localhost:8000/api/purchase-requisitions/` → DRF browsable API with `[]`. ✅

### ✅ Steps 10.6–10.8: Test the full cycle
- [x] **10.6 POST** via browsable API → Raw data tab:
  ```json
  {
    "requisition_number": "PR-00001",
    "title": "Laptop Purchase",
    "description": "10 laptops for developers",
    "department": "Engineering",
    "amount": "750000.00"
  }
  ```
  Expect `201 Created`; `id`, `status`, timestamps are filled by the server.
- [x] **10.7 Validation:** POST the same JSON again → `400` (unique). Try `"amount": "abc"` → `400`.
- [x] **10.8 Verify in Postgres:**
  ```powershell
  docker compose exec db psql -U postgres -d procurescale
  ```
  ```sql
  SELECT id, requisition_number, title, amount, status FROM procurement_purchaserequisition;
  \q
  ```

---

## 7. Concept notes (Angular ↔ Django/Docker)

### Quick translation table

| Python / Django / Docker | Angular / JS equivalent |
|---|---|
| `venv/` | `node_modules/` |
| `requirements.txt` (pinned `==`) | `package-lock.json` |
| `pip install -r requirements.txt` | `npm ci` |
| `manage.py` | `ng` CLI |
| `runserver` | `ng serve` |
| `.env` | `environment.ts` (but runtime + secret) |
| `INSTALLED_APPS` | registering modules/providers |
| `config/urls.py` + `include()` | `app.routes.ts` + `loadChildren` |
| Model | TS interface **+** DB table definition |
| `TextChoices` | TS `enum` |
| `blank=True` | `?` optional property |
| Serializer | `JSON.stringify` + Reactive Form validators |
| `ModelViewSet` | generic `CrudService<T>` |
| QuerySet (lazy) | RxJS Observable (cold) |
| `self` | `this` (must be explicit in Python) |
| `__str__` (dunder) | `toString()`; called automatically like `ngOnInit` |
| `@property` | TS getter `get x()` |
| `class Meta` | `@Component({...})` metadata |
| Dockerfile | build config (`angular.json`) |
| Image | `dist/` build output |
| Container | `dist/` actually being served (image = class, container = instance) |
| `.dockerignore` | `.gitignore` for the build context |
| bind mount `./backend:/app` | `ng serve` file watching |
| `depends_on: service_healthy` | route resolver waiting for data |
| `CONN_MAX_AGE` | `shareReplay` — reuse instead of recreate |
| `makemigrations` / `migrate` | edit `package.json` / `npm install` |

### Docker layer caching
Each Dockerfile instruction = a cached layer. On rebuild Docker asks "did this step's inputs change?" — once one changes, **everything after it re-runs**.
```
FROM python:3.12-slim       → same      → cache
COPY requirements.txt .     → unchanged → cache
RUN pip install ...         → cache (skipped!)
COPY . .                    → views.py changed → rebuild from here
```
Change `views.py` → pip install skipped. Change `requirements.txt` → pip install re-runs.

### Model anatomy
Every `models.py` has the same 4 parts:
```python
class ModelName(models.Model):     # 1. Class   → TABLE (one instance = one ROW); `id` PK auto-added
    field = models.XField(...)     # 2. Fields  → COLUMNS
    class Meta: ...                # 3. Meta    → TABLE-level settings
    def method(self): ...          # 4. Methods → ROW behaviour
```
Inheriting `models.Model` gives `.save()`, `.delete()`, `Model.objects.filter(...)` for free.

**Field types**

| Field | SQL | TS |
|---|---|---|
| `CharField(max_length=n)` | `varchar(n)` | string (short) |
| `TextField()` | `text` | string (long) |
| `IntegerField()` | `integer` | number |
| `DecimalField()` | `numeric` | number (exact — money!) |
| `BooleanField()` | `boolean` | boolean |
| `DateTimeField()` | `timestamp` | Date |
| `ForeignKey(Other)` | `other_id` + reference | `otherId: number` |

**Field options**

| Option | Meaning |
|---|---|
| `null=True` | **DB** allows NULL |
| `blank=True` | **Validation** allows empty |
| `default=x` | Fallback value |
| `unique=True` | No duplicates (DB-enforced — can't be bypassed like a frontend validator) |
| `db_index=True` | Index for faster lookups |
| `choices=...` | Restrict to allowed values |

**`null` vs `blank` rule of thumb:**
- Optional **text** → `blank=True` only (stores `""`, never NULL — otherwise "empty" has two meanings and every query needs `= '' OR IS NULL`).
- Optional **number / date / FK** → `null=True, blank=True` (no natural "empty" value, so NULL).

**Why `DecimalField` for money:** `0.1 + 0.2 = 0.30000000000000004` with floats. `max_digits=12, decimal_places=2` → up to 9,999,999,999.99.

**`auto_now_add`** = set once on create. **`auto_now`** = updated every save.

**Meta options:** `ordering`, `db_table`, `indexes`, `constraints`.

**Dunder methods** (`__str__`, `__init__`…) are called by Python automatically. `__str__` makes admin/logs show `PR-00001 - Laptop Purchase` instead of `PurchaseRequisition object (1)`.

**Reference example (future RFQ model):**
```python
class RequestForQuotation(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'      # (DB value, display label)
        SENT = 'SENT', 'Sent'
        CLOSED = 'CLOSED', 'Closed'

    rfq_number = models.CharField(max_length=20, unique=True)
    requisition = models.ForeignKey(
        'PurchaseRequisition',
        on_delete=models.PROTECT,   # can't delete a PR that has RFQs
        related_name='rfqs',        # pr.rfqs.all()
    )
    deadline = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    vendor_count = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['status', 'deadline'])]

    def __str__(self):
        return f'{self.rfq_number} ({self.status})'

    @property
    def is_open(self):              # computed, NOT stored; use rfq.is_open (no parentheses)
        return self.status == self.Status.SENT
```
- `ForeignKey` = many RFQs → one PR. DB column `requisition_id`; `rfq.requisition` gives the PR object.

### Docker networking
- Inside Compose: `backend → db:5432` ✅, **not** `backend → localhost:5432` ❌.
- Each container has its own network namespace; `localhost` = itself.
- Compose creates a network where service names resolve via DNS. Needed later for multiple backends, Redis, brokers.

### Q: Why does localhost:8000 stop when I pause Docker Engine?
Django is **not** running on my PC anymore — it runs **inside the backend container**. `localhost:8000` on my PC is only a **port forward** (`ports: "8000:8000"`) that Docker Desktop maintains into the container.
```
Browser → localhost:8000 (Docker's port forwarder) → container:8000 (Django)
```
Pause the engine → container frozen + forwarder stops → nothing answers on 8000. Same for Postgres on 5432.
- Docker-way: `docker compose up -d` → Django + DB in containers.
- Local-way: `python manage.py runserver` with venv → Django on my PC, but DB still needs the `db` container (connects via `localhost:5432` since `DB_HOST` isn't set locally). Can't run both at once — port 8000 already taken.
- Lesson (Week 8 preview): every component is a dependency; if the thing hosting it stops, everything behind it is unreachable.

### Containers are disposable
Delete a container → its data is gone. Persistent data lives in **volumes**.

**Experiment done:** `docker compose down` (deletes containers) → `up -d` → PR-00001 still there.
- A volume is **storage managed by Docker, outside any container's lifecycle** — not a "path to the service".
- `postgres_data:/var/lib/postgresql/data` = plug the volume in where Postgres writes its files. Postgres thinks it's writing to its own disk; the bytes land in the volume.
- `down` deletes containers, not volumes → new container plugs into the same volume → same data.
- `down -v` deletes volumes too → data really gone. `docker volume ls` to see them.
- Angular analogy: component destroyed on navigation (container), state kept in a root service / localStorage (volume).
- System design link: separating **stateless compute** (replaceable containers) from **stateful storage** is what makes horizontal scaling (Week 4) possible.

---

## 8. Errors hit & fixes

| Error | Cause | Fix / Lesson |
|---|---|---|
| `Dockerfile.txt` created | Windows hides extensions | Rename to exactly `Dockerfile` |
| `serializer.py` | Naming | Convention is `serializers.py` |
| `ProgrammingError: relation "procurement_purchaserequisition" does not exist` | Ran `makemigrations` but not `migrate` — table never created. ("relation" = Postgres word for table.) Routing/view/serializer were fine — request reached the DB. | `migrate`; check with `showmigrations` (`[ ]` → `[X]`). **Habit: read the first 2 lines (exception type + message) before the stack trace.** |

---

## 9. Command cheat sheet

Run Docker commands from the **project root** (where `docker-compose.yml` is).

```powershell
# venv (local only)
python -m venv venv
.\venv\Scripts\Activate.ps1
pip freeze > requirements.txt

# Docker
docker compose up --build -d          # build + start in background
docker compose ps                     # status
docker compose logs -f backend        # follow logs
docker compose down                   # stop & remove containers (volume data stays)
docker compose down -v                # ⚠️ also deletes DB volume (all data)

# Django inside container
docker compose exec backend python manage.py makemigrations procurement
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py showmigrations
docker compose exec backend python manage.py sqlmigrate procurement 0001
docker compose exec backend python manage.py createsuperuser

# Postgres shell
docker compose exec db psql -U postgres -d procurescale
#   \dt   list tables    \d table_name   describe    \q   quit
```

---

## 10. System design questions to answer

Write answers in my own words as I encounter them practically:

1. If **1,000 users** hit the PR listing endpoint simultaneously, what happens? (HTTP requests, DB queries, DB connection limits, CPU/memory)
2. If the same PR listing is requested repeatedly, how can **Redis** help?
3. If **PDF generation takes 15 seconds**, should Django make the user wait?
4. If **one Django instance crashes**, how does the app keep serving requests?
5. Why does Django separate project config (`config`) from business modules (`procurement`)?

### My answers (16 Nov 2026) + review

**Q1 — 1,000 simultaneous users on the PR list.**
Mine: 1k read queries; if DB config isn't good enough it crashes; need a load balancer; caching lets the same response be shared.
Review:
- ✅ Caching idea right — it's **Redis (app-level) caching**, not "DB caching".
- ❌ First bottleneck is **not the DB, it's the app server**: `runserver` is a dev server handling few requests concurrently → requests **queue**, latency climbs, clients time out. Systems usually **degrade** (slow → timeouts → errors) before they "crash".
- ⚠️ Load balancer scales the **app tier only**. 3 backends = 3× the DB connections → can make the DB **worse**. Postgres default `max_connections = 100` → "too many clients" errors. That's why connection pooling (PgBouncer) shows up later.
- ❌ Missed: we return **all rows** every time — unbounded query + serialization cost per request.
- Rule: **measure first** (Day 5 k6), then fix the actual bottleneck.

Follow-up clarifications:
- GET request order: **server → URL routing → view → DB query → serializer (rows → JSON) → response**. On GET the serializer runs *after* the DB read; on POST it validates *before* the INSERT.
- **Connection pooling doesn't reduce or split DB work** — every query still runs. It (1) reuses pre-opened connections (skip connect/auth cost), (2) **caps** concurrent connections (e.g. 10) so the DB isn't overwhelmed; extra requests **wait for a free connection**. Throttle + reuse, not less work.
- Each tool solves a different problem:

| Tool | Solves |
|---|---|
| Pagination | less work **per request** |
| Caching (Redis) | **fewer** DB queries |
| Connection pooling | DB protected from **too many connections** + no connect overhead |
| Load balancer + more app servers | more **app-tier** capacity |
| Indexes | each query **faster** |

- Current `CONN_MAX_AGE=60` = each Django worker keeps its own connection open. Not a shared pool with a cap — that's PgBouncer (later).

**Q2 — 10,000 PRs.** Mine: pagination. ✅ Plus why: payload size (MBs of JSON), memory + CPU to serialize 10k objects, full-table read, response time grows linearly with data. Fix = pagination + filtering + indexes (Days 3–4).

**Q3 — config vs apps.** Mine: config is global. ✅ Plus: separation of concerns / ownership boundaries — each app owns its models, URLs, migrations. That's the "modular" in modular monolith: a clean app boundary is what you'd later split into a microservice, if ever needed.

---

## 11. Current status & next steps

**Day 1 status: ✅ backend complete (13 Nov 2026).** Backend + Postgres in Docker, PR model migrated, CRUD API live at `/api/purchase-requisitions/`, admin working, code on GitHub. Angular setup moved to start of Day 2.

### Day 1 checklist
- [x] Install Docker, Python, Node.js, VS Code
- [x] Create ProcureScale folder structure
- [x] Initialize Django and DRF
- [x] Configure PostgreSQL connection
- [x] Create Dockerfile and Docker Compose
- [x] Run Django and PostgreSQL containers
- [x] Create PurchaseRequisition model
- [x] Create serializer and ViewSet
- [x] Run migrations successfully
- [x] Create a PR through POST API
- [x] Retrieve the PR through GET API
- [x] Verify the record directly in PostgreSQL
- [x] Initialize Angular application (`npx @angular/cli new procure-scale-ui --routing --style=scss` in `frontend/`)
- [x] Configure Angular API proxy (`proxy.conf.json`: `/api` → `http://localhost:8000`, run `ng serve --proxy-config proxy.conf.json`)

### Day 1 housekeeping
- [x] Register model in `admin.py` + `createsuperuser` (Django admin = app-layer back-office tool, goes through models/validation; psql/pgAdmin = DB layer, raw SQL/EXPLAIN/indexes)
- [x] Pushed to personal GitHub (`origin/main`). Repo-local git identity set to personal email (`git config user.email` without `--global`); first commit amended with `--reset-author` before pushing. Watch Windows Credential Manager for the office GitHub login.
- [x] Root `.gitignore`:
  ```
  .env
  venv/
  __pycache__/
  *.pyc
  db.sqlite3
  node_modules/
  dist/
  .angular/
  .idea/
  .vscode/
  ```
- [x] `git init` → `git add .` → `git commit` (never commit `.env`)
- [ ] `.env.example` (same keys, dummy values) so cloners know what to create
- [ ] Note: API is intentionally **unauthenticated** for now — auth, permissions, validation, tenant isolation come before exposing it.

### Day 1 submission (for review)
Share: folder structure, `docker-compose.yml`, first API response, errors encountered.

## ⚠️ Copilot detour (17–18 Nov 2026) — reverted
GitHub Copilot (mistaken for Claude) added pagination, `?department=`/`?status=` filters, 4 indexes (migration `0003`) and a pagination test **before any baseline was measured**. That skipped the 6-step cycle and the "write it yourself first" rule.
**Reverted on 18 Nov:** `migrate procurement 0002` → deleted `0003` → reset `settings.py`/`views.py` → removed `db_index`/`Meta.indexes` from PR → removed the pagination test.
**Kept:** RFQ/PO models + `0002`, the seed command `procurement/management/commands/seed_procurement.py` (+ its test), and 1,000/500/250 seeded rows already in the DB.
Lesson saved for Day 3: Copilot's `department__icontains` filter can't use a B-tree index on `department` (it becomes `UPPER(..) LIKE '%x%'`). Prove this with `EXPLAIN ANALYZE`.

## Day 2 — 16 Nov 2026

### ✅ Step 2.1: Angular app + proxy (done by Claude — Angular is home ground)
- `frontend/procure-scale-ui` — **Angular 21** (latest CLI needs Node ≥ 22.22.3; I'm on 22.13.1 via nvm, so pinned `@angular/cli@21` instead of upgrading Node and risking office projects).
- npm 10.9 bug `Cannot read properties of null (reading 'edgesOut')` on vitest peer deps → fixed with `.npmrc`: `legacy-peer-deps=true`.
- `proxy.conf.json` (`/api` → `http://localhost:8000`) wired into `angular.json` → `serve.options.proxyConfig`, so plain `npm start` uses it.
- `provideHttpClient(withFetch())` in `app.config.ts`; `app.ts` fetches `/api/purchase-requisitions/` (relative URL) into a signal via `toSignal`; `app.html` renders a table.
- Verified: `http://localhost:4200/api/purchase-requisitions/` returns Django data through the proxy. Unit test (`ng test`) passes with `HttpTestingController`.

**Proxy vs CORS (finally clicked):**
- Same-origin rule = **browser-only** (Postman ignores it). Origin = protocol + host + port.
- **CORS** = the other server says "I allow that origin" via `Access-Control-Allow-Origin` header (Building 8000 puts you on its guest list).
- **Proxy** = browser only ever talks to its own origin; the dev server / Nginx forwards server-to-server (your receptionist fetches it for you).
- Prod: one domain + Nginx routing `/api` → Django = proxy pattern (Week 4). Separate `api.` domain = CORS.

### ✅ Step 2.2: RFQ + PO models (relational design)
Chain: **PR 1 ──< many RFQ 1 ── 1 PO**. All three live in `procurement/models.py` (one domain = one app; modular monolith).

```python
class RequestForQuotation(models.Model):
    requisition = models.ForeignKey('PurchaseRequisition', on_delete=models.PROTECT, related_name='rfqs')
    deadline = models.DateField(blank=True, null=True)
    # rfq_number (unique), status DRAFT/SENT/CLOSED, created_at, Meta ordering, __str__

class PurchaseOrder(models.Model):
    rfq = models.OneToOneField('RequestForQuotation', on_delete=models.PROTECT, related_name='purchase_order')
    # po_number (unique), vendor_name, total_amount Decimal, status ISSUED/DELIVERED/CANCELLED, created_at
```

**Mistakes I made first time (and why they matter):**
| Mistake | Effect |
|---|---|
| Created separate apps `RequestForQuotation/`, `PurchaseOrder/` | Same domain split apart; not in `INSTALLED_APPS` so `makemigrations` ignores them; app names should be lowercase |
| `__str__` at column 0 | It's a module function, not a method → never called |
| `'DRAFT '` (trailing space) | Stored with the space → `filter(status='DRAFT')` matches nothing |
| `on_delete=CASCADE` | Deleting a PR silently wipes RFQs + POs → lost audit trail |

**Concepts:**
- `ForeignKey` = many-to-one. `OneToOneField` = ForeignKey **+ UNIQUE constraint**. With FK, one RFQ could get 2 POs → paying twice.
- `PROTECT` vs `CASCADE` vs `SET_NULL`: in money/audit systems, block deletes (`PROTECT`) or soft-delete; never cascade.
- String reference `'RequestForQuotation'` = lazy lookup, so class order in the file doesn't matter (like Angular `forwardRef()`).
- `related_name` = reverse accessor: `pr.rfqs.all()`, `rfq.purchase_order`.

**What Postgres actually got** (`\d procurement_purchaseorder`):
- `rfq_id bigint not null` — Django appends `_id`; column stores only the id.
- `UNIQUE CONSTRAINT (rfq_id)` — this is the "one-to-one".
- `FOREIGN KEY (rfq_id) REFERENCES requestforquotation(id) DEFERRABLE INITIALLY DEFERRED` — DB-level integrity.
- `po_number_..._like ... varchar_pattern_ops` — Django auto-adds this for unique CharFields so `LIKE 'PO-00%'` prefix searches can use an index (Day 3).
- 🔑 **No `ON DELETE` clause** → `PROTECT`/`CASCADE` are enforced by **Django in Python**, not Postgres. Raw SQL delete still fails, but via DB default `NO ACTION`.

### ✅ Step 2.3: Seed 10,000 PRs with `bulk_create` (19–20 Nov 2026)
Rewrote `seed_procurement.py` (Copilot's version saved one row at a time).

| Version | 10k PRs + 5k RFQs + 2.5k POs |
|---|---|
| `.save()` per row (~17,500 INSERT round trips) | **102 s** |
| `bulk_create(batch_size=1000)` + one transaction | **9 s** (~11× faster) |

**Structure:** build all objects in memory → `bulk_create` → Postgres returns the ids (`RETURNING id`) → build the children that point to them → `bulk_create` → one raw SQL `UPDATE ... SET created_at = now() - random() * interval '365 days'`.

**Lessons:**
- First try: `bulk_create([obj])` **inside the loop** is still one INSERT per row. A batch only helps when you hand it everything at once (like calling a batch endpoint 10k times with one item each).
- Cost is in **round trips**, not rows: each `.save()` = network hop + parse + its own autocommit transaction.
- `auto_now_add` overwrites any value set in Python, so changing timestamps needs a SQL `UPDATE` (or `.update()`), which runs as one statement inside Postgres.
- `rfq.requisition.amount` didn't query the DB because the related object was still attached in memory. The opposite situation is **N+1** (Day 3).
- `--clear` sits inside `transaction.atomic()`, so a failed seed rolls back the delete too.
- Python: a name must be assigned above its use in the function (pasted code broke when the list definitions were deleted).

**Still open:** what does `bulk_create` skip compared with `.save()`? (Answer: the custom `save()` method and the `pre_save`/`post_save` signals.)

### ✅ Step 2.3 Part D: Baseline of the unoptimized list API (24 Nov 2026)
`GET /api/purchase-requisitions/`, 10,000 PRs, no pagination, `runserver`, single request (curl, 5 runs):

| Run | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Time | 1.79 s | 1.58 s | 1.07 s | 1.06 s | 1.09 s |

- **Payload: 2,906,483 bytes ≈ 2.9 MB** (~290 bytes per PR) for every request.
- **Steady state ≈ 1.07 s**. The first runs were slower because of a **cold cache**: Postgres hadn't loaded the table pages into memory yet. That's why you measure several runs and ignore the first.
- This is with **one user**. 50 users would each want ~1 s of server work plus 2.9 MB of bandwidth, and `runserver` would queue them (to be measured with k6 on Day 5).
- Payload grows linearly with rows: 100k PRs ≈ 29 MB per request.

**Metrics table, "Before" column** (to fill in as we go): avg latency ≈ 1.07 s (1 user) · payload 2.9 MB · DB queries = ? (Day 3) · P95 / RPS / error rate = ? (k6, Day 5)

**Open questions:**
1. What does `bulk_create` skip compared with `.save()`?
2. Of the ~1.07 s, how much is the SQL query and how much is turning 10k rows into JSON? (Make a guess first, then measure it on Day 3.)

## Day 3: SQL, `EXPLAIN ANALYZE`, indexes

### ✅ Step 3.1: Where does the ~1.07 s go? (24 Nov 2026)
Django shell, 10,000 PRs, timed each stage with `time.perf_counter()`:

| Stage | Time | Share |
|---|---|---|
| Build the queryset (`.objects.all()`) | 0.002 s | ~0%: **lazy**, no SQL yet |
| SQL + build 10k model objects (`list(qs)`) | 0.408 s | ~36% |
| DRF serializer (objects → dicts) | **0.671 s** | **~60%** |
| `json.dumps` (dicts → text) | 0.038 s | ~3% |
| **Total** | **≈1.12 s** | matches the curl number of ~1.07 s |

**Lessons:**
- **The biggest cost is Python, not the database.** The serializer runs field-by-field for 10k objects (60%). Even the 0.408 s "SQL" stage is mostly Python creating 10k model instances; Postgres's own share is checked with `EXPLAIN ANALYZE` in step 3.2.
- **So an index would NOT fix this endpoint.** An index speeds up *finding* rows in Postgres. The cost here is *how many rows we return and turn into JSON*. The fix is **pagination** (return 20, not 10k), which cuts all three stages at once. This is why Copilot's "add indexes first" was the wrong order.
- **Lazy querysets:** `.objects.all()` builds the query but doesn't run it (like an Observable before `subscribe()`). SQL runs when the queryset is consumed by `list()`, iteration, slicing with a step, `len()`, etc.
- General rule: **measure each stage before choosing a fix.** "Slow API" ≠ "slow DB".

### ✅ Step 3.2: `EXPLAIN ANALYZE` baseline (24 Nov 2026)
**Query A** (what the endpoint runs today): `SELECT * ... ORDER BY created_at DESC`
```
Sort (quicksort, Memory: 1904kB)            actual 5.7..6.2 ms   rows=10000
  -> Seq Scan on procurement_purchaserequisition   actual 1.3..2.6 ms   rows=10000
Execution Time: 8.264 ms
```
**Query B** (future page with filters): `WHERE department='Finance' AND status='APPROVED' ORDER BY created_at DESC LIMIT 20`
```
Limit                                        rows=20
  -> Sort (top-N heapsort, Memory: 33kB)     rows=20
     -> Seq Scan  Filter: department/status  rows=417, Rows Removed by Filter: 9583
Execution Time: 3.553 ms
```
**Reading it (bottom-up):**
- A: Postgres read all 10k rows (Seq Scan) and sorted them in memory. **8 ms in Postgres vs 408 ms for "SQL + rows" in Django**, so ~98% of that stage was Python building model objects. Postgres is <1% of the whole 1.07 s request.
- B: it still read **all 10,000 rows** to keep 417 (4.2%) and return 20. 9,583 rows were read for nothing. That's a full table scan, and an index would fix it.
- `top-N heapsort`: with a `LIMIT`, Postgres only keeps the best 20 while scanning (33 kB vs 1.9 MB). LIMIT helps even without an index.

**My answers + review:**
- Q: does B read all 10k? ✅ Yes, Seq Scan + `Rows Removed by Filter: 9583`. ⚠️ Terminology: the fix is a **composite (multi-column) index**, not a "join index". Joins are about combining tables.
- Q: what does `bulk_create` skip? ⚠️ Partly. It skips the model's **custom `save()` method** and the **`pre_save`/`post_save` signals** (that's where an audit log or "notify on create" would live, so they silently wouldn't run). It also doesn't run `full_clean()` validation, but plain `.save()` doesn't either.
- Q: would an index make it faster? ✅ For B, yes: a B-tree jumps straight to the matching rows. ⚠️ But at 10k rows, B is only 3.5 ms, so **the user won't feel it** (the request is dominated by ~1 s of Python). Indexes matter when the table is large (millions of rows) or under **concurrency** (3 ms × 1,000 req/s = a busy DB CPU). And for query A (no WHERE, all rows), an index barely helps, because it has to return everything anyway.

### ✅ Step 3.3: Composite index (24 Nov 2026)
Written by the learner in `PurchaseRequisition.Meta`:
```python
indexes = [
    models.Index(fields=['department', 'status', 'created_at'], name='pr_dept_status_created_idx'),
]
```
| | Before (Step 3.2) | After |
|---|---|---|
| Query A (all rows, `ORDER BY created_at DESC`) | Seq Scan + Sort, 8.3 ms | **unchanged**: Seq Scan + Sort |
| Query B (`department` + `status`, `LIMIT 20`) | Seq Scan (9,583 rows thrown away) + Sort, 3.55 ms | **Index Scan on `pr_dept_status_created_idx`**, execution time **3.55 ms → 0.105 ms** (measured in Step 4.3), planning time about the same |

**Mistakes on the first try:**
- `fields=[department='Engineering', status='APPROVED']`: an index is built on **columns**, not values. One index serves every department/status combination; the values belong in the `WHERE`. (An index on some values only is a **partial index**, `condition=Q(...)`, for later.)
- `fields` takes a list of **strings**: `['department', 'status', 'created_at']`.
- Forgot the sort column at the end. Without it, Postgres finds the rows but still has to sort them.

**Prediction vs result:** I predicted query A would change "because of created_at". ❌ It didn't. Why:
- **Leftmost-prefix rule:** an index on `(a, b, c)` helps filters on `a`, `a+b`, `a+b+c`, but **not** `b` or `c` alone. `created_at` is only ordered *within* each department/status group (phone book: city → surname, so you can't list everyone by surname).
- Query A returns **all** rows: a sequential read + in-memory sort is cheaper than 10k separate index lookups, so the planner would likely ignore even a standalone `created_at` index here. Indexes pay off when you need **a few** rows.

**Column-order rule:** equality filters first → then the sort column. Then Postgres jumps to the group, reads the rows already in date order (it can read a B-tree backwards for `DESC`), and stops after 20: no Sort, no thrown-away rows.

**Trade-off (write cost):** every INSERT/UPDATE now also updates this index. More indexes = slower writes + more disk. Only index what your real queries need.

### ✅ Step 3.4: When an index is ignored: `ILIKE '%fin%'` (25 Nov 2026)
`WHERE department ILIKE '%fin%' AND status = 'APPROVED' ... LIMIT 20` → **Seq Scan again**, even with `pr_dept_status_created_idx`. Prediction ✅ correct.

**Why:** a B-tree is sorted from the **first character**. `'%fin%'` (leading wildcard, "contains") can match anywhere in the string, so there's no starting point to jump to. Phone book: you can't find every city *containing* "bad" (Hyderabad, Ahmedabad) without reading every page. And because `department` is the **leftmost** column, the `status` part of the index can't be used either.

Copilot's `department__icontains` filter (reverted) would have done a full table scan on every request. Its index wouldn't have helped.

**Fixes, best first:**
1. **Product fix:** department is a fixed list, so use a dropdown + **exact match** (`department=Finance`) → uses the index. Better still: a `Department` table + ForeignKey.
2. **Prefix search** (`istartswith` → `LIKE 'fin%'`): can use a B-tree, but needs a `varchar_pattern_ops` / `Lower()` functional index.
3. **Real "contains" search:** `pg_trgm` + a **GIN trigram index**, or Postgres full-text search. In large systems, a separate search engine (Elasticsearch/OpenSearch).

**My idea:** "If the 'ends with bad' query repeats, build an index for it, and accept that every update costs more write time." ✅ Right trade-off thinking: **index what your frequent queries need, and pay for it on writes.** How it's actually done:
- **Ends with** → a functional index on `reverse(lower(city))`. Then `ends with 'bad'` becomes `reverse(city) LIKE 'dab%'`, a prefix search the B-tree can use. One index covers every suffix (`bad`, `pur`, `nagar`...).
- One index **per value** (a partial index for "ends with bad") doesn't scale: you'd need a new index for every suffix anyone searches.
- **Contains anywhere** → a trigram GIN index (`pg_trgm`). It's bigger and costs more on writes, which is exactly the trade-off I named.

**Interview line:** "Leading-wildcard `LIKE` can't use a B-tree index. I'd change the UX to an exact-match filter, or add a trigram GIN index if users really need substring search."

### ✅ Step 3.5: RFQ + PO APIs → N+1 (26–27 Nov 2026)
**Written by Claude** (repeated pattern): serializers, viewsets and routes for RFQs and POs.
- `RequestForQuotationSerializer` adds `requisition_title = CharField(source='requisition.title')`, one hop to the PR.
- `PurchaseOrderSerializer` adds `rfq_number` (`source='rfq.rfq_number'`) and `department` (`source='rfq.requisition.department'`), two hops.
- Viewsets use plain `.objects.all()`, **N+1 on purpose**.
- New endpoints: `/api/rfqs/`, `/api/purchase-orders/`.

**Why N+1 happens:** `RequestForQuotation.objects.all()` fetches only the RFQ table. When the serializer reads `rfq.requisition.title`, Django **lazily** runs `SELECT ... FROM purchaserequisition WHERE id = X` for that one RFQ, so 1 query for the list + N queries for the PRs. Angular analogy: every row component calling its own HTTP request in `ngOnInit` instead of the parent fetching the data once.

**Prediction:** RFQ list = 1 + 5,000 = **5,001 queries**. PO list = 1 + 2,500 (RFQs) + 2,500 (PRs) = **5,001 queries**.

**Measure** (Django shell):
```python
import time
from django.db import connection
from django.test.utils import CaptureQueriesContext
from procurement.models import RequestForQuotation, PurchaseOrder
from procurement.serializers import RequestForQuotationSerializer, PurchaseOrderSerializer

for name, qs, ser in [("RFQs", RequestForQuotation.objects.all(), RequestForQuotationSerializer),
                      ("POs", PurchaseOrder.objects.all(), PurchaseOrderSerializer)]:
    with CaptureQueriesContext(connection) as ctx:
        t = time.perf_counter()
        data = ser(qs, many=True).data
        print(f"{name}: {len(data)} rows | {len(ctx.captured_queries)} queries | {time.perf_counter()-t:.2f}s")
```

**Results (before the fix):**
| List | Rows | Queries | Time |
|---|---|---|---|
| RFQs | 5,000 | **5,001** (1 + 5,000) | **3.89 s** |
| POs | 2,500 | **5,001** really (1 + 2,500 + 2,500); the shell showed 3,999 | **3.85 s** |

- Compare: the PR list (10k rows, **1 query**) took ~1.1 s. The RFQ list has half the rows but takes **3.5× longer**, all from extra round trips.
- The PO count showed 3,999 because Django's query log keeps only the last **9,000** queries (see the `UserWarning`). The RFQ run (5,001) + the PO run (5,001) = 10,002 > 9,000, so it got cut off. Measure one list per shell session to get exact counts.

**Kid version:** a teacher has 5,000 homework sheets, and each needs the student's name from the office. N+1 = walking to the office **5,000 times**, once per sheet. The fix = taking the whole list to the office **once** and bringing back all the names together. The walk (round trip) is the expensive part, not the reading.

**Fix (written by the learner) in `views.py`:**
```python
queryset = RequestForQuotation.objects.select_related('requisition')
queryset = PurchaseOrder.objects.select_related('rfq__requisition')   # __ = follow the chain one more hop
```
**After:**
| List | Queries before → after | Time before → after |
|---|---|---|
| RFQs (5,000) | 5,001 → **1** | 3.89 s → **0.77 s** (5× faster) |
| POs (2,500) | 5,001 → **1** | 3.85 s → **0.39 s** (10× faster) |

The single query is `SELECT po.*, rfq.*, pr.* FROM purchaseorder INNER JOIN requestforquotation ... INNER JOIN purchaserequisition ...`: one trip, all data.

**Domain model (finally clicked):** PR = "I need this" (internal, no vendor) → RFQ = "vendors, quote me" (1 PR → many RFQs, e.g. a retry round) → PO = "deal, vendor X deliver" (1 RFQ → at most 1 PO, otherwise you pay twice). The **child stores only the parent's id** (`rfq.requisition_id`, `po.rfq_id`), like an Angular form saving `departmentId` instead of the whole object.

**Interview answer:** "N+1 = 1 query for the list + 1 per row when code reads a related object lazily. I had 5,001 queries / 3.9 s on the RFQ list. `select_related` (a SQL JOIN, for ForeignKey/OneToOne going *up* to the parent) made it 1 query / 0.77 s. For reverse or many-to-many relations (e.g. a PR's list of RFQs) use `prefetch_related`: 2 queries, joined in Python."

**Gotcha:** my first re-test still used `.objects.all()` in the shell snippet, so it measured the old code. Always check you're measuring the code you changed.

## Day 4: Pagination & filtering

### ✅ Step 4.1: Pagination (27 Nov 2026)
Learner added to `config/settings.py`:
```python
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}
```
| PR list | Before (Step 2.3 D) | After |
|---|---|---|
| Time (1 user) | 1.07 s | **0.25 s** (single run, possibly not warmed up; re-run for a steady number) |
| Payload | 2,906,483 bytes (2.9 MB) | **5,906 bytes (5.9 KB), ~490× smaller** |

**Response shape changed** (API contract!): `[...]` → `{"count": 10000, "next": "...?page=3", "previous": "...", "results": [20 items]}`.

**Q&A:**
- *Is `REST_FRAMEWORK` in settings the standard way?* Yes, it's the project-wide default (like a root provider in `app.config.ts`). Override per viewset with `pagination_class = ...` (like component-level `providers`).
- *Custom page length?* Subclass `PageNumberPagination` with `page_size_query_param = 'page_size'` and **`max_page_size = 100`**. Always cap client-controlled sizes, or `?page_size=100000` brings back the 2.9 MB problem (easy DoS).
- 3 types: **PageNumber** (`?page=3`, admin tables), **LimitOffset** (`?limit=&offset=`), **Cursor** (`?cursor=`, infinite scroll/feeds). Page/offset get slow on deep pages: `OFFSET 9980` still reads and throws away 9,980 rows. A cursor uses an index to jump straight to "after this created_at".
- Hidden cost: every page also runs `SELECT COUNT(*)` for `"count"`, which is slow on huge tables.

**Connection to Step 3.3:** the list now runs `ORDER BY created_at DESC LIMIT 20 OFFSET n`. With a LIMIT, an index on `created_at` **would now help** (read 20 entries in order instead of scanning 10k + top-N sort). In Step 3.3 it wouldn't, because the query returned *all* rows. The same index can be useless or useful depending on the query.

### ✅ Step 4.2: Angular adapts to the paginated API (27 Nov 2026)
**My diagnosis ✅:** Angular expected an array (`get<PurchaseRequisition[]>`) but now gets an object, so `@for` has nothing to loop over and the table shows nothing. Fix: read `response.results`.

**Done by Claude** (Angular = home ground) in `frontend/procure-scale-ui/src/app/`:
- `Page<T>` interface = the DRF envelope `{count, next, previous, results}`.
- `page = signal(1)` → `toObservable(page).pipe(switchMap(p => http.get(..., {params: {page: p}})))` → `toSignal`. Changing the page fires a new request; `switchMap` cancels a stale in-flight one.
- `computed()` for `prs` (results), `total` (count), `totalPages`, `hasPrev`/`hasNext` (from `previous`/`next`).
- Prev/Next pager in `app.html`. `ng build` ✅, `ng test` ✅ (the spec flushes the paginated shape; it needed `fixture.detectChanges()` first because `toObservable` emits from an effect).

**System design lesson: an API contract change breaks clients.** Pagination changed the response *shape*, so every consumer (this Angular app, mobile apps, partner integrations) breaks at deploy time. In real systems: add pagination **from day one**, or ship it as a **new API version** (`/api/v2/...`, a roadmap Week 2 topic: versioning) and keep v1 alive while clients migrate.

### ✅ Step 4.3: Exact-match filter `?department=&status=` (3 Dec 2026)
Written in `PurchaseRequisitionViewSet.get_queryset()`: start from `super().get_queryset()`, read `self.request.query_params`, add `.filter(department=...)` / `.filter(status=...)` only when present (exact match, not `__icontains`).

| Query | Plan | Rows read | Execution time |
|---|---|---|---|
| `department='Finance' AND status='APPROVED' LIMIT 20` | **Index Scan Backward** on `pr_dept_status_created_idx` | 20 | **0.105 ms** |
| Unfiltered default page `ORDER BY created_at DESC LIMIT 20` | Seq Scan + top-N heapsort | 10,000 | **19.4 ms** |

- "Backward" = Postgres reads the B-tree in reverse to get `created_at DESC`, with no Sort step.
- **My prediction ❌:** I said the unfiltered page would use the composite index. It can't: leftmost-prefix rule (the index is ordered by department first; `created_at` is only sorted inside each group).
- **Decision:** no standalone `created_at` index yet. 19 ms vs ~250 ms request = not the bottleneck. Revisit if the table grows or k6 shows DB pressure (measure first).

**Q: "`queryset = PR.objects.all()` fetches everything and DRF filters it afterwards, so the DB work is the same?"** No. Querysets are **lazy**: `.all()`, `.filter()`, slicing only build the SQL. It runs once, when the serializer reads the rows, as one `SELECT ... WHERE ... LIMIT 20`. Proof: `Index Cond` in the plan + only 20 rows read. Filtering in Python (`[p for p in qs if ...]`) is the mistake that *would* load everything. See the SQL with `print(qs.query)`.

### ✅ Step 4.4: Award RFQ → PO, race condition (3 Dec 2026)
`POST /api/rfqs/{id}/award/` (`@action(detail=True)` on `RequestForQuotationViewSet`): validate body → `transaction.atomic()` → load RFQ → 409 if not `SENT` or already has a PO → create PO → set RFQ `CLOSED` (`save(update_fields=['status'])`). A temporary `time.sleep(2)` widens the race window.

**A, without a lock:** two parallel POSTs on RFQ 23064 → **`HTTP 201` + `HTTP 500`**. Both requests read "no PO yet", both INSERT, and the second hits the UNIQUE `rfq_id` constraint → `IntegrityError` → 500. The DB constraint saved the money, but as a crash, and any side effects before the INSERT would run twice.
- My first guess ("Python returns the error before touching the DB") ❌: without a lock, both Python checks pass. Only the DB catches it.
- Mistakes: pasted PowerShell commands into `views.py` and into the Python shell (`>>>` = Python only, `PS>` = PowerShell); commented out `queryset`/`serializer_class` instead of adding `award` below them.

**B, with `select_for_update()`** (`get_object_or_404(RequestForQuotation.objects.select_for_update(), pk=pk)`): two parallel POSTs on RFQ 23066 → **`HTTP 201` + `HTTP 409`**, total **~4 s**. Prediction ✅.
- SQL gets `FOR UPDATE`: Postgres locks the RFQ row until `atomic()` commits. B **waits** at that line (~2 s), then reads the fresh row (`CLOSED`) → clean 409. No crash, no double side effects.
- ~4 s instead of ~2 s = the lock **serializes** requests on the same row. Correctness costs waiting, so keep the locked block short: no emails/HTTP/PDF inside `atomic()` (→ Celery, 14–18 Dec).
- `select_for_update()` only works inside a transaction (the lock lives until commit/rollback).
- Lock only what you need: used `RequestForQuotation.objects` instead of the viewset queryset, because `select_related('requisition')` + `FOR UPDATE` would lock the PR row too.
- Layers of defense: **row lock** (clean 409) → **UNIQUE constraint** (last line, crash instead of double payment).

| | Without lock | With `select_for_update` |
|---|---|---|
| Result of 2 parallel awards | 201 + **500** (IntegrityError) | 201 + **409** (clean) |
| Time | ~2 s (in parallel) | ~4 s (B waits for A) |

**Pessimistic vs optimistic (Q&A):**
- **Optimistic** = a `version` column; `UPDATE ... SET ..., version = version + 1 WHERE id = 7 AND version = 3`. 0 rows changed → someone else won → 409/retry. Check and write in **one statement**, so there's no race gap. Same idea as HTTP ETag / `If-Match` ("this record was changed by someone else, reload?").
- My answer: flash sale → optimistic "so nobody waits in line". ⚠️ Partly. No waiting is right, but with 10,000 buyers on one stock row each round has 1 winner + 9,999 failures → **retry storm**. Optimistic is cheap only when conflicts are **rare**. Pessimistic is also bad there (10k requests holding DB connections in a lock queue → pool exhausted).
- Flash sale for real: **conditional atomic update** `UPDATE item SET stock = stock - 1 WHERE id = 42 AND stock > 0` (`filter(stock__gt=0).update(stock=F('stock') - 1)`). 0 rows = sold out, final, no retry. Bigger scale: **Redis `DECR`** or a **queue**.
- **Rule:** low contention → optimistic · moderate + multi-step logic → pessimistic (`select_for_update`) · one extremely hot row → conditional update / Redis / queue. RFQ award: either works (rare conflicts); the lock fits because several checks + writes must see a stable row.

**Interview line:** "Check-then-act races: two requests both pass the check. I reproduced it (201 + 500), then wrapped it in `transaction.atomic()` with `select_for_update()` so the second request waits for the row lock and gets a 409. The UNIQUE constraint stays as a safety net. Alternatives: optimistic locking (a `version` column, `UPDATE ... WHERE version = n`), better when conflicts are rare and you don't want waiting."

## Day 5: k6 load testing (4 Dec 2026)

### ✅ Step 5.1: Baseline, realistic users (`loadtest/pr_list.js`)
k6 installed with `winget install k6 --source winget`. Script: `GET /api/purchase-requisitions/` (paginated, 20 rows), stages 0→10 VUs (20 s) → 50 VUs (30 s) → 0 (10 s), `sleep(1)` think time, thresholds `p(95)<500`, `http_req_failed rate<0.01`. Server: `runserver` in Docker.

| Metric | Value |
|---|---|
| Requests | 1,249 in 60 s = **20.6 req/s** |
| Median / avg | 9.7 ms / 11.5 ms |
| **P90 / P95** | 15.5 ms / **23.6 ms** ✓ |
| Max | 86 ms |
| Errors | **0%** |

**P95 explained:** sort all request times; 95% are at or below P95. The average hides slow outliers (one 2 s request among 19 fast ones); users feel the slow ones, so SLAs use percentiles (P95/P99).

**My take:** "runserver handles it perfectly." ⚠️ Partly. The threshold passed, but the server was ~**20% busy**: 20 req/s × ~10 ms of work = 0.2 s of work per second. Requests almost never queued. This proves *50 relaxed users are fine*, not where the limit is.
- **Utilization = arrival rate × service time.** Near 100%, requests queue and P95 explodes even though each request alone is still ~10 ms.
- Earlier 0.25 s (Step 4.1) was a single cold curl; warm paginated page ≈ 10 ms.

### ✅ Step 5.2: Stress test: `runserver` breaks (4 Dec 2026)
Removed `sleep(1)`; stages 0→50 (20 s) → **200 VUs** (30 s) → 0 (10 s).

| | 5.1 (50 VUs, think time) | 5.2 (200 VUs, no think time) |
|---|---|---|
| Throughput | 20.6 req/s | **58 req/s** (plateau) |
| Median | 9.7 ms | 440 ms |
| **P95** | 23.6 ms | **9.58 s** ❌ (P95 of successful only: 1.52 s) |
| Max | 86 ms | **26 s** |
| Errors | 0% | **7.01% (246 of 3,505)** ❌ |

**My prediction:** "200 users × 10 ms = 2 s of work per second → overloaded" ✅. Correction: k6 VUs are a **closed loop** (each waits for its response before the next request), so arrivals can't exceed what the server finishes. **RPS plateaus and the extra users queue.** Little's Law: latency ≈ users ÷ throughput = 200 ÷ 58 ≈ 3.4 s.
- RPS plateaued at 58 (not ~100): under load each request takes longer than 10 ms (CPU/GIL/DB contention).
- Errors weren't 0%: the slow requests are the ones that failed (P95 of all ≫ P95 of successful).

**Root cause (from the backend logs):** 246 × `500` = 246 × `psycopg.OperationalError: FATAL: sorry, too many clients already`. `runserver` = **a new thread per request, unbounded** → each thread opens its own Postgres connection → past Postgres `max_connections = 100` → refused → 500. The first limit hit was **DB connections**, not CPU. `CONN_MAX_AGE: 60` doesn't help, because runserver's threads are short-lived (nothing to reuse).

**Fix:** gunicorn with a **fixed number of workers** → at most N concurrent DB connections, the excess waits in gunicorn's cheap queue, and long-lived workers make `CONN_MAX_AGE` actually reuse connections. At bigger scale: **PgBouncer** (a connection pooler in front of Postgres).

**Servers vs workers vs connections (restaurant):** server/container = the restaurant · worker = a **waiter** serving one customer (request) at a time · DB connection = a **phone line** from a waiter to the kitchen (Postgres, 100 lines, each line = a dedicated Postgres process) · `CONN_MAX_AGE` = keep the line open between orders. runserver = a new temp waiter per customer, unlimited → 200 calls → busy signal. gunicorn = 4 permanent waiters, the rest wait in the lobby (cheap), 4 lines kept open all day. Angular: unlimited `mergeMap` vs `mergeMap(fn, 4)`. Starting rule: workers = 2 × CPU cores + 1.

### ✅ Step 5.3: gunicorn with 4 workers (4 Dec 2026)
`gunicorn==23.0.0` in `requirements.txt`; `docker-compose.yml` backend `command: gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4` (overrides the Dockerfile `CMD`; delete it to go back to runserver). No auto-reload → `docker compose restart backend` after code changes.

| 200 VUs, no think time | runserver (5.2) | **gunicorn ×4 (5.3)** |
|---|---|---|
| Throughput | 58 req/s | **260 req/s** (4.5×) |
| Median | 440 ms | 314 ms |
| **P95** | 9.58 s | **732 ms** (13× better) |
| Max | 26 s | 798 ms |
| Errors | 7% | **0%** |
| Postgres connections | >100 → refused | **4 idle** (+1 active = my `psql` session) |

- **My prediction:** errors disappear ✅; "P95 a little up" ❌. It dropped 13×: no connection fights + warm reused connections → much higher throughput → shorter queue. Little's Law: 200 ÷ 260 ≈ 0.77 s ≈ P95 732 ms.
- `pg_stat_activity` proved it: 4 workers = 4 persistent connections, `idle` between queries. Like a pool, but each connection is tied to its worker (not shared). Real pools: Django 5.1+ `OPTIONS: {'pool': True}` (in-process), PgBouncer (shared across app servers).
- Still fails `p(95)<500` at 200 users: requests wait ~0.7 s in gunicorn's queue. Needs > 400 req/s → more workers (if CPU allows) or **less work per request (Redis cache, 7–11 Dec)**. This run is the "before" number for caching.

### ✅ Step 5.4: More workers ≠ more throughput (7 Dec 2026)
`nproc` = 8 → rule 2 × 8 + 1 = **17 workers**. Same 200-VU test:

| 200 VUs | 4 workers | 17 workers |
|---|---|---|
| Throughput | 260 req/s | **255 req/s** (flat) |
| P95 | 732 ms | 657 ms |
| Max | 798 ms | **2.05 s** (worse tail) |
| Postgres connections | 4 | **17** idle |

- 4× the workers → 0× more throughput, 4× the connections and RAM, a worse max. **Workers weren't the bottleneck.**
- Likely limit: **CPU on one machine**. k6 (200 VUs) + Postgres + 17 Python processes + Docker Desktop networking all share 8 cores. Prod would put the load generator and DB elsewhere, so local numbers understate a real server.
- "2 × cores + 1" assumes workers spend time waiting on I/O; it's a starting point to tune by measurement, not a rule.
- **Rule:** find the bottleneck (CPU / DB / network / workers) and scale *that*. Scaling a non-bottleneck only adds cost. (Confirm with `docker stats` during the test.)
- **Decision:** back to `--workers 4`: same throughput, fewer DB connections.

**Interview line:** "Under 200 concurrent users, Django's dev server opened a DB connection per thread and hit Postgres's 100-connection limit: 7% errors, P95 9.6 s. Switching to gunicorn with 4 workers capped connections at 4, reused them, and gave 4.5× throughput, P95 0.73 s, 0 errors. Next levers: worker count by CPU, a pooler like PgBouncer, and caching."

### Next up
See **section 0 (Resume here)** at the top: it is always the current source of truth.
