# TaskKernel

**A workflow execution engine powered by FlowScript, a custom domain-specific language for defining, running, and inspecting multi-step workflows.**

TaskKernel combines a programming language interpreter with an asynchronous backend and an interactive browser-based playground. It separates workflow submission from execution, records execution progress in a persistent database, and provides structured traces that explain what happened inside each step.

Built to explore programming language design, asynchronous task processing, failure handling, backend reliability, and execution observability in a single system.

[Language reference](GRAMMAR.md) · [Examples](examples/) · [Engineering concepts](#engineering-concepts-demonstrated) · [Getting started](#getting-started) · [API](#api-reference)

**Live Demo:** [Explore TaskKernel](https://taskkernel.malaysiawest.cloudapp.azure.com)

**Video Walkthrough:** [Watch TaskKernel in Action](https://youtu.be/XtFgVLZYkR4)

[![TaskKernel Video Demonstration](https://img.youtube.com/vi/XtFgVLZYkR4/maxresdefault.jpg)](https://youtu.be/XtFgVLZYkR4)


![TaskKernel Homepage](docs/screenshots/homepage.png)

## Key features

- **Custom language runtime:** Handwritten lexer, parser, abstract syntax tree (AST), and interpreter with variables, expressions, reusable tasks, loops, conditions, and scoped environments.
- **Workflow orchestration:** Sequential named steps, built-in operations, explicit failure handlers, and bounded retries with exponential backoff.
- **Asynchronous execution:** FastAPI submits workflows to Celery workers through Redis, allowing clients to retrieve execution status independently of the original request.
- **Execution observability:** PostgreSQL-backed structured logs, step and attempt timelines, execution durations, error categories, source-level error locations, and a trace completeness indicator. Logging is best-effort; not every event is guaranteed to be persisted.
- **Interactive playground:** Monaco code editor with FlowScript syntax highlighting, examples, `.flow` import/export, real recorded output, logs, traces, execution history, and source error highlighting after failed executions.
- **Restricted playground mode:** Anonymous visitor isolation, built-in allowlisting, request and execution limits, and queue admission controls.
- **Containerized backend:** Docker Compose services for the API, worker, PostgreSQL, Redis, and database migrations.

## Screenshots

### Interactive Playground
Write and execute FlowScript workflows directly in the browser.

![Playground](docs/screenshots/playground.png)

### Execution Trace
Inspect step-level execution, structured events and operation durations.

![Execution Trace](docs/screenshots/execution-trace.png)

### Error and Failure Handling
Inspect workflow failures and runtime diagnostics.

![Error Handling](docs/screenshots/error.png)

### Execution History
Browse previous executions and inspect their results.

![Execution History](docs/screenshots/execution-history.png)

### API Documentation
Interactive REST API documentation powered by FastAPI and Swagger UI.

![Swagger Documentation](docs/screenshots/api-docs.png)

## FlowScript in action

```text
flow fetch_a_todo {
    step "Request public data" {
        let result = http_get("https://jsonplaceholder.typicode.com/todos/1")
        print(result.status)
        print(result.body)
    } on_fail {
        log("Request failed")
        retry(2)
    }

    step "Finished" {
        log("The API request is complete")
    }
}
```

The first step calls an approved demo API. If an operation raises a runtime error, its failure handler requests up to two additional attempts. If all retries fail, the execution fails and the next step does not run. A successful failure handler without a retry request instead marks the step as recovered and allows execution to continue.

Note that an HTTP response with an error status is still a response; the HTTP built-in returns that status to the script rather than automatically treating every non-2xx response as a runtime exception.

See [GRAMMAR.md](GRAMMAR.md) for the language specification and [examples/](examples/) for additional scripts. Some examples require trusted self-hosted mode.

### Supported operations

| Mode | Built-ins |
| --- | --- |
| Playground and self-hosted | `print`, `log`, `wait`, `retry`, `http_get` |
| Trusted self-hosted only | `http_post`, `http_put`, `http_patch`, `http_delete`, `db_query`, `db_insert`, `db_update`, `db_delete`, `publish_event`, `notify` |

The self-hosted integrations use configured services: PostgreSQL for database operations, Redis Pub/Sub for events, and optional Slack or Discord webhooks for notifications. They are intentionally unavailable to public playground visitors. Retries rerun the step; they do not roll back external side effects.

## Architecture

```mermaid
flowchart TD
    UI["React + Monaco playground"] -->|"HTTP / JSON"| API["FastAPI"]
    API -->|"Submit task"| Redis[("Redis broker")]
    Redis -->|"Deliver task"| Worker["Celery worker"]
    Worker --> Lexer["FlowScript lexer"]
    Lexer --> Parser["Parser → AST"]
    Parser --> Interpreter["Interpreter / built-ins"]
    API <-->|"Scripts and execution queries"| PG[("PostgreSQL")]
    Worker -->|"Read source; write status, logs, errors"| PG
    Migrate["Alembic migrations"] --> PG
```

### Execution lifecycle

1. The client saves a FlowScript source and requests execution.
2. In playground mode, the API checks ownership, rate limits, and queue capacity.
3. An execution record is created with the `submitted` status, and a Celery task is dispatched.
4. A worker atomically claims the execution, marks it `running`, and interprets the saved script.
5. The worker attempts to persist structured events and records the final state when possible. A worker killed abruptly may leave a stale running record.
6. The client retrieves the output, logs, and grouped step/attempt trace.

```mermaid
stateDiagram-v2
    [*] --> submitted
    submitted --> running
    submitted --> failed
    running --> succeeded
    running --> failed
    running --> timed_out
    succeeded --> [*]
    failed --> [*]
    timed_out --> [*]
```

## Engineering concepts demonstrated

TaskKernel's engineering focus extends beyond CRUD endpoints: it connects language design, asynchronous processing, persistence, concurrency control, and execution diagnostics.

### Language and runtime design

| Concept | How it is demonstrated |
| --- | --- |
| **Recursive-descent parsing and ASTs** | The handwritten [lexer](flowscript/lexer.py) and [parser](flowscript/parser.py) convert source text into typed [AST node classes](flowscript/ast_nodes.py), separating syntax processing from execution. |
| **Dynamic dispatch** | The tree-walking [interpreter](flowscript/interpreter.py) selects `eval_*` and `exec_*` handlers using the AST node type and `getattr`, rather than a single large conditional dispatcher. |
| **Function registry** | The [built-in registry](flowscript/builtins.py) maps operation names to callables; task calls resolve separately through the interpreter's task registry. Built-in policy and logging are applied at runtime. |
| **Hierarchical scoping and symbol lookup** | The [environment](flowscript/environment.py) maintains local values and a parent reference; lookup and assignment walk the scope chain. Task parameters are bound in a separate task environment. |
| **Exception-based control flow** | `ReturnSignal` unwinds nested blocks back to the task caller, while `RetrySignal` communicates a retry request to the step executor. Language/runtime errors retain source line and column information. |

### Backend engineering concepts

| Concept | Implementation in TaskKernel |
| --- | --- |
| **Asynchronous task processing** | FastAPI submits execution IDs to a Redis-backed Celery queue. Separate API and worker processes decouple HTTP requests from workflow execution. |
| **Execution state machine and duplicate-delivery protection** | [Worker tasks](worker/tasks.py) atomically claim `submitted` records with conditional SQL updates and guard terminal transitions. Celery uses late acknowledgment and worker-loss rejection; this does not guarantee exactly-once delivery or execution. |
| **Concurrency control and backpressure** | [Queue admission](api/queue_limits.py) uses a PostgreSQL transaction-level advisory lock to serialize capacity checks and execution creation in playground mode. Per-visitor and global limits bound outstanding executions. |
| **Retry policy and failure classification** | The interpreter implements bounded step retries with exponential backoff, explicit recovery, and retry exhaustion. The worker distinguishes script errors, internal errors and soft timeouts. API-driven cleanup can mark stale running records failed after 360 seconds and stale submitted records after 900 seconds when new playground submissions are processed. |
| **Database modeling and transaction management** | [SQLAlchemy models](models/models.py) represent scripts, executions and logs with UUIDs, relationships, foreign keys and JSONB event metadata. Worker updates use commit/rollback, and trusted database write built-ins use transaction context managers. |
| **Connection lifecycle and pooling** | [Database sessions](db/session.py) are injected through FastAPI dependencies and closed after requests. The workflow database connection manager lazily initializes and reuses a SQLAlchemy engine with `pool_pre_ping`. |
| **Indexing and efficient API queries** | The backend uses an owner index, execution-status index, composite execution and log indexes, deterministic ordering, selected-field queries with `load_only`, offset pagination for lists, and sequence-cursor pagination for logs. |
| **Event-driven integrations** | The trusted self-hosted runtime supports Redis Pub/Sub through `publish_event`, HTTP integrations, SQLAlchemy-backed database operations, and configurable Slack/Discord notifications. Redis Pub/Sub is distinct from the Celery task queue and is not a durable event log. |
| **API contracts and error handling** | FastAPI routers, Pydantic [schemas](api/schemas.py), dependency injection, OpenAPI, typed query validation and a consistent [error envelope](api/exception_handlers.py) define the HTTP boundary. |
| **Structured observability and trace reconstruction** | Interpreter events reach the worker through a log callback. Persisted sequence numbers, step indices, attempt numbers and timing metadata allow the [trace builder](api/services/trace_builder.py) to reconstruct nested execution timelines and check their structural completeness. |
| **Data protection and resource limits** | Visitor-scoped queries, hashed cookie identities, [atomic Redis rate limiting using Lua](api/rate_limiter.py), log sanitization, built-in/URL allowlisting, response-size limits, and interpreter execution budgets reduce misuse. |
| **Testability and reproducible infrastructure** | pytest regression tests use mocked worker database sessions and captured interpreter events. Docker Compose health checks, non-root application containers, isolated service networking and Alembic migrations support reproducible startup. |

The worker's conditional claim prevents a record that has already been claimed from being executed again through ordinary duplicate task delivery. There is no exactly-once guarantee, automatic checkpoint/resume mechanism, or atomic transaction spanning PostgreSQL and the Redis queue. The API handles reported dispatch failures; stale record cleanup covers abandoned states when the relevant API operations run.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Language runtime | Python 3.10, custom lexer/parser/interpreter |
| REST API | FastAPI, Pydantic, Uvicorn |
| Task processing | Celery, Redis |
| Persistence | PostgreSQL 16, SQLAlchemy, Alembic |
| Frontend | React 18, Vite, Monaco Editor, React Router |
| Testing | pytest |
| Infrastructure | Docker, Docker Compose; Nginx and Azure Linux VM used for deployment setup |

## Getting started

### Prerequisites

- Git
- Docker with Docker Compose v2 (Docker Desktop on Windows is fine)
- Node.js 22 and npm, or a compatible Node.js version

### 1. Clone and configure

```powershell
git clone https://github.com/Taranjeet303/taskkernel.git
cd taskkernel
Copy-Item .env.example .env
```

On Linux/macOS, use `cp .env.example .env` instead.

Edit the new root `.env` file for **local HTTP development**:

```dotenv
APP_ENV=development
EXECUTION_MODE=playground
COOKIE_SECURE=false
```

Leave the other example settings in place for a disposable local setup. The Compose services override the database and Redis addresses for their internal network. Use a unique PostgreSQL password for any non-disposable deployment, and do not commit `.env`.

### 2. Start the backend

From the repository root:

```bash
docker compose up -d --build
docker compose ps -a
curl http://127.0.0.1:8000/health
```

On Windows PowerShell, use `Invoke-RestMethod http://127.0.0.1:8000/health` for the health check.

Expected response:

```json
{"status":"ok","checks":{"postgres":"up","redis":"up"}}
```

The migration container should exit successfully after applying the database schema. The API, PostgreSQL, and Redis should become healthy, and the worker should remain running. The health endpoint checks PostgreSQL and Redis, not worker readiness.

### 3. Start the frontend

In a second terminal, from the repository root:

```bash
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open **http://127.0.0.1:5173/** and navigate to the Playground. Select an example, run it, and inspect the Output, Logs, and Trace tabs.

The Vite proxy forwards `/api/*` to the local backend. Keep the browser hostname consistent so the visitor cookie is preserved.

### 4. Stop the backend

```bash
docker compose down
```

This retains the PostgreSQL named volume.

## API reference

Interactive Swagger UI: **http://127.0.0.1:8000/docs**

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/health` | Check PostgreSQL and Redis connectivity |
| POST | `/scripts` | Create a script |
| GET | `/scripts` | List scripts with pagination and name filtering |
| GET | `/scripts/{script_id}` | Retrieve script source and metadata |
| DELETE | `/scripts/{script_id}` | Delete a script, subject to ownership and playground restrictions |
| POST | `/scripts/{script_id}/run` | Queue a workflow execution |
| GET | `/executions` | List executions with status, script ID, error type and start-time filters; offset pagination |
| GET | `/executions/{execution_id}` | Retrieve execution status and error details |
| GET | `/executions/{execution_id}/logs` | Retrieve sequence-cursor-paginated events with status and event-type filters |
| GET | `/executions/{execution_id}/trace` | Retrieve a structured step/attempt timeline |

In playground mode, requests that access saved resources must reuse the same visitor cookie. The application uses structured JSON errors, and inaccessible script/execution IDs return 404. A script with execution history cannot be deleted in playground mode (409).

The execution history UI provides status filtering and pagination; the additional filters listed above are available through the backend API.

## Playground safety and resource management

TaskKernel supports two execution modes:

- **`playground`** — restricted functionality for browser visitors.
- **`self_hosted`** — expanded built-ins for trusted scripts, including database operations, additional HTTP methods, events, and notifications. Do not expose this mode to untrusted users.

The playground includes the following application-level controls:

| Control | Limit |
| --- | --- |
| Script source | 20 KiB |
| HTTP request body | 128 KiB |
| Script creation | 10 per minute per client IP |
| Execution submission | 5 per minute per client IP |
| Active executions (`submitted` or `running`) | 2 per visitor, 20 globally |
| Interpreter statement budget | 10,000 |
| Individual wait | 5 seconds |
| Additional retry attempts | Up to 2 per step |
| HTTP response body | 256 KiB |
| Log event budget | Up to 500 emitted events per execution |
| Celery task time limits (both modes) | 50-second soft / 60-second hard |

Playground HTTP access is restricted to three exact demo URLs, with redirects and compressed responses disabled and a configured 5-second HTTP timeout. Anonymous visitor identity uses a random HttpOnly, SameSite=Strict cookie with a seven-day browser lifetime; the database stores a hash of the visitor token for ownership checks. Production configuration requires playground mode and secure cookies. IP-based limits depend on correct proxy configuration when deployed behind Nginx.

These controls reduce resource abuse and cross-visitor access risks. They are not a hardened sandbox or a guarantee against denial of service. A public deployment also requires HTTPS, trusted reverse-proxy configuration, network restrictions, monitoring, and appropriate infrastructure capacity.

## Repository structure

```text
taskkernel/
├── flowscript/       # Lexer, parser, AST, interpreter, built-ins and policies
├── api/              # REST endpoints, schemas, traces and safeguards
├── worker/           # Celery task processing and execution logging
├── models/           # SQLAlchemy database models
├── db/               # Database connection and sessions
├── alembic/          # Schema migrations
├── frontend/        # React application and FlowScript playground
├── examples/        # FlowScript examples
├── tests/           # Automated tests
├── docker/          # Database initialization
├── docker-compose.yml
├── Dockerfile
├── GRAMMAR.md
└── run.py           # Standalone interpreter entry point
```

## Testing

With Python 3.10 installed, the root `.env` configured as above, and a virtual environment activated:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests/test_interpreter_logging.py tests/test_worker_logging.py tests/test_trace_builder.py tests/test_trace_schemas.py tests/test_sanitization.py -q
```

The assertion-based regression tests cover runtime logging and retry semantics, worker log persistence with mocked database sessions, trace assembly, schemas, and sanitization. Earlier lexer, parser, and interpreter smoke checks are also present in `tests/` and can be run separately:

```bash
python -m pytest tests/test_lexer.py tests/test_parser.py tests/test_interpreter.py -s
```

These are not a comprehensive language conformance suite or a distributed-system load test.

Frontend production build:

```bash
npm --prefix frontend run build
```

Manual integration checks during development covered local execution, visitor isolation, per-visitor queue capacity, request-size limits, blocked built-ins, and a successful queued workflow on Azure. These checks are distinct from automated tests.

## Deployment status

**Status:** Live and publicly accessible.

**Live Demo:** [TaskKernel Playground](https://taskkernel.malaysiawest.cloudapp.azure.com)

TaskKernel is deployed on a Microsoft Azure Ubuntu VM using Docker Compose and Nginx as a reverse proxy. The React frontend is served through Nginx, while the FastAPI backend, Celery worker, PostgreSQL, and Redis run in Docker containers.

### Deployment infrastructure

- Microsoft Azure Virtual Machine (Malaysia West)
- Docker Compose for backend service orchestration
- Nginx reverse proxy and static frontend hosting
- Azure-provided DNS hostname
- HTTPS with Let's Encrypt TLS certificates
- Automatic certificate renewal through Certbot
- Restricted network access with Azure Network Security Groups
- Secure visitor cookies and trusted reverse proxy configuration

### Deployment verification

The following checks have been completed:

- Public HTTPS accessibility and HTTP-to-HTTPS redirection
- PostgreSQL and Redis health checks
- Successful workflow execution through the deployed playground
- Runtime failure handling and retry execution
- Visitor isolation across independent browser sessions
- Rate-limit enforcement and recovery
- Desktop and mobile browser accessibility
- TLS certificate renewal dry run

The VM-specific production Compose override and Nginx configuration are maintained on the deployment server and are not currently included in the repository.

The deployment is intended for demonstration and portfolio purposes. Comprehensive production load testing and security auditing have not been performed.

## Current limitations

| Area | Current limitation |
| --- | --- |
| Workflow model | Named steps run sequentially within an execution. There is no DAG scheduler, parallel-step execution, recurring schedule, or execution cancellation endpoint. |
| Failure recovery | Retries repeat a step, not a durable checkpoint. External side effects are not automatically undone. Worker loss may leave records pending until API-driven cleanup; exactly-once execution is not guaranteed. |
| Visitor identity | No account registration, login, or cross-device synchronization. Losing or expiring the visitor cookie can make previous scripts and history inaccessible. Cookie expiry does not itself delete server-side records. |
| Script management | No in-place update endpoint. Changed source creates a new script, and running a new or changed draft also saves it. Automatic snapshots and explicitly saved scripts appear together. |
| Observability | Logs are best-effort and capped in playground mode. A parse failure, interrupted execution, logging error, or event truncation can produce an incomplete trace. Error highlighting is based on execution feedback, not live semantic validation. |
| Public integrations | Only allowlisted demo HTTP URLs and a small set of built-ins are available. Arbitrary SQL, notifications, additional HTTP methods and event publishing are for trusted self-hosted scripts only. |
| Resource management | Statement, request, queue and time limits are application-level protections, not a hardened execution sandbox. Sustained load capacity has not been established through comprehensive load testing. |
| Data retention | Stale status reconciliation exists, but there is no scheduled retention or automatic deletion policy for old scripts, executions and logs. Avoid submitting private credentials or sensitive data. |
| Deployment | Public HTTPS and browser verification remain pending. The Azure VM is a small deployment for demonstration, not a verified high-availability cluster. |

## Future improvements (not implemented)

- Separate explicitly saved scripts from automatic execution snapshots.
- Reduce the frontend bundle size with editor-specific code splitting.
- Add scheduled cleanup and retention policies for old data.
- Expand concurrent-load and worker-failure integration tests.
- Complete public HTTPS deployment and operational monitoring.

## Author

**Taranjeet Kaur** — B.Tech Computer Science and Engineering

[GitHub profile](https://github.com/Taranjeet303)
