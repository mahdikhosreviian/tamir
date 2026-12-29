# Tamir — Digital Operating System for Modern Auto Repair Shops

Independent project. Persian / RTL-first. Modular monolith.

## Layout

```text
tamir/
├── landing/      Static RTL landing (index.html + styles.css + app.js + shop.config.json)
├── dashboard/    Static owner dashboard demo (index.html + styles.css + app.js + demo-data.json)
├── board/        Static workshop kanban demo (index.html + styles.css + app.js + board-data.json)
├── backend/      Django 6.1 + DRF (SQLite dev / Postgres prod, 16 apps, /api/v1/)
├── deploy/       nginx + systemd production configs
├── frontend/     React 19 + Vite (SPA; build -> frontend/dist)
├── docs/         Living project documentation (this system)
├── landing.txt   Landing master prompt (FA)
└── tamirgah.txt  Platform master spec (FA) + PM/QA system (EN)
```

## Backend quick start

```text
cd backend
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py test
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

API base: `http://127.0.0.1:8001/api/v1/` — token auth (`/api/v1/auth/token/`).

## Status

See `docs/PROJECT_STATUS.md` (single source of truth), `docs/ROADMAP.md`,
`docs/TODO.md`, `docs/CHANGELOG.md`.
