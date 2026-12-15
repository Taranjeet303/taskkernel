# TaskKernel — Rose & Brass frontend

A standalone React + Vite frontend for the existing TaskKernel FastAPI + FlowScript backend. This folder does **not** modify your Python backend, Docker Compose setup, or database.

## Run locally (Windows PowerShell)

1. Copy this entire `frontend/` folder into your existing `TaskKernel/` repository root.
2. In the **TaskKernel root**, start the backend (if not already running):
   ```powershell
   docker compose up -d
   docker compose ps
   Invoke-RestMethod http://localhost:8000/health
   ```
3. In a **new terminal**:
   ```powershell
   cd frontend
   node -v
   npm install
   npm run dev
   ```
4. Open **http://127.0.0.1:5173/**. Keep the URL host consistent. Vite serves `/api/*` via its development proxy to `127.0.0.1:8000`, so HTTP-only visitor cookies work locally without CORS changes.

## What's included

- Home — Rose & Brass editorial landing page with illustrative code preview (clearly labelled)
- Playground — Monaco editor with bundled FlowScript token highlighting, four policy-compliant examples, local `.flow` import/export, Save and Run, live execution polling, real backend output/logs/trace/error views
- Executions — visitor-owned execution history, status filter, pagination, real step traces and paginated logs
- Docs — syntax, built-ins, public restrictions, examples and current API endpoints
- Behind TaskKernel — project/creator page

## Important current backend behavior

- The backend offers POST create and GET script, but **no update endpoint**. Saving modified source creates a **new script**, not an in-place edit. Re-running the same unchanged saved script reuses its ID.
- The public visitor cookie is `HttpOnly`, `SameSite=Strict`, seven-day lifetime. Losing it loses access to that session's scripts and history. There is no login or account recovery.
- The server rate-limits script creation to 10/min/IP and execution submission to 5/min/IP. The UI displays server errors. Do not hammer Run.
- Only `print`, `log`, `wait`, `retry`, and `http_get` are permitted in public playground mode. HTTP GET supports three exact JSONPlaceholder demo URLs. The UI does not offer unsafe self-host-only demos.
- Backend examples in `/examples` may target self-hosted mode. The frontend's examples are separate and public-safe.
- A trace may be partial (`trace_complete: false`), especially during execution or after truncated logging; this is explicitly displayed.
- Runs are polled for up to ~3 minutes in the UI. You can inspect long-running or stuck executions via Executions.
- The Output view renders actual logs; it never fabricates execution output.

## Build

```powershell
npm run build
```

Production deployment **is not configured**. For deployment, serve the static `dist` through a same-origin host/reverse proxy and route `/api/*` to the FastAPI service (strip `/api` before forwarding). Enable HTTPS with `COOKIE_SECURE=true`, production environment validation, trusted proxy configuration, and proper isolation and resource controls. Do not expose the host API publicly just because this frontend builds.

## Font note

The design loads Instrument Serif, DM Sans, and JetBrains Mono from Google Fonts. If these are unavailable, system fallback fonts render; you may self-host appropriately licensed font assets in a future deployment.

## Stack

React 18 · Vite 6 · @monaco-editor/react · monaco-editor · lucide-react · React Router · plain CSS.

## Source

Read-only integration research: https://github.com/Taranjeet303/taskkernel (main branch, reviewed Dec 15, 2026).
