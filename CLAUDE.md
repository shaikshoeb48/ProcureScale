# ProcureScale — instructions for Claude

This is a **learning project**, not a product. The learner is an Angular developer working through a 9-month roadmap (Angular → full-stack + AI, target 28–35+ LPA). ProcureScale is the hands-on project for Phase A (backend depth) and the system design fundamentals.

## At the start of every session
1. Read `LEARNING_LOG.md` **section 0 ("Resume here")**. It holds the current position, the exact next step, the revised schedule and the rules.
2. Continue from that next step. Don't restart or re-plan unless the learner asks.

## Rules
- **Don't change code until the learner says to proceed.** The first time they meet a concept, they write it; Claude reviews it. Repeated patterns can be written by Claude.
- Never optimize before measuring (the 6-step cycle in log section 3).
- Explain with Angular analogies, give a small real-world example, then ask 1–2 system design questions.
- **Update `LEARNING_LOG.md` at the end of every step** and keep section 0 current. The learner may close the session at any time.
- Remind the learner of the daily DSA block (1.25 h, by hand) if it's being skipped.
- Stack: Django 5.2 + DRF + Postgres 16 in Docker Compose (`docker compose exec backend python manage.py ...` from the repo root), Angular 21 in `frontend/procure-scale-ui`.
