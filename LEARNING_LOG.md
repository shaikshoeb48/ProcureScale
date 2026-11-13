# ProcureScale — Learning Log

> A hands-on system design journey: build a real B2B procurement app, introduce scaling problems, measure, fix, and document trade-offs.
>
> **Started:** 11 Nov 2026 · **Learner background:** Strong Angular dev, new to Django/Python backend & Docker
> **History:** Days 1 planning + steps 1–9.3 done with ChatGPT; continued with Claude Code from step 9.3.

---

## Table of contents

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
| Day 1 | Project setup + first API ← **in progress** |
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
| Frontend | Angular | not started |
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

---

## 11. Current status & next steps

**Day 1 progress:** backend + Postgres running in Docker, PR model migrated, CRUD API live at `/api/purchase-requisitions/`.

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
- [ ] Initialize Angular application (`npx @angular/cli new procure-scale-ui --routing --style=scss` in `frontend/`)
- [ ] Configure Angular API proxy (`proxy.conf.json`: `/api` → `http://localhost:8000`, run `ng serve --proxy-config proxy.conf.json`)

### Remaining Day 1 housekeeping
- [ ] Register model in `admin.py` + `createsuperuser`
- [ ] Root `.gitignore`:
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
- [ ] `git init` → `git add .` → `git commit -m "Day 1: Initialize ProcureScale architecture"` (never commit `.env`)
- [ ] Note: API is intentionally **unauthenticated** for now — auth, permissions, validation, tenant isolation come before exposing it.

### Day 1 submission (for review)
Share: folder structure, `docker-compose.yml`, first API response, errors encountered.

### Next up
**Day 2:** complete PR CRUD + database design (relationships: PR → RFQ → PO).
