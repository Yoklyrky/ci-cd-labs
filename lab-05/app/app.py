"""
Marsik's spaceship shop, now with more than one of it.

Lab 4 ran this somewhere. Lab 5 runs it TWICE, in two environments, from one
image, and the only difference between the two is what the environment handed
it. Lab 6 adds Prometheus metrics and structured JSON logging.

    /health    nothing            is the process alive
    /ready     THE CONFIGURATION  a hash of what this copy was started with
    /whoami    WHICH COPY         the hostname answering
    /version   WHICH BYTES        the digest this image was deployed as
    /visits    OUR state          a counter, in this environment's own database
    /cats      the shop           the catalogue, with this environment's greeting
    /metrics   OBSERVABILITY      Prometheus text format metrics
"""
import hashlib
import json
import os
import socket
import time
import uuid
from pathlib import Path

from flask import Flask, Response, g, has_request_context, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from werkzeug.exceptions import HTTPException

app = Flask(__name__)

# ── what the environment decides ─────────────────────────────────────────────
APP_ENV = os.environ.get("APP_ENV", "local")

LOG_LEVEL = os.environ.get("LOG_LEVEL", "info")
CAT_GREETING = os.environ.get("CAT_GREETING", "meow")
CATS_PER_PAGE = int(os.environ.get("CATS_PER_PAGE", "3"))

APP_SECRET = os.environ.get("APP_SECRET", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

GIT_SHA = os.environ.get("GIT_SHA", "unknown")
IMAGE_DIGEST = os.environ.get("IMAGE_DIGEST", "unknown")

DB_RETRIES = int(os.environ.get("DB_RETRIES", "30"))
COUNTER_FILE = Path(os.environ.get("COUNTER_FILE", "/tmp/visits.txt"))

CATALOGUE = [
    {"sku": "cat-001", "name": "Marsik", "price": 42.0},
    {"sku": "cat-002", "name": "Sirko", "price": 37.5},
    {"sku": "cat-003", "name": "Barsik", "price": 55.0},
    {"sku": "cat-004", "name": "Murchyk", "price": 29.0},
    {"sku": "cat-005", "name": "Lapka", "price": 61.0},
]

# ── observability metrics (bounded labels only, never request_id) ────────────
# Custom buckets tuned for a fast Flask API + single local Postgres query:
# finer resolution between 5ms and 100ms than Prometheus defaults.
LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5)

REQUESTS_TOTAL = Counter(
    "app_requests_total",
    "Total HTTP requests handled by the application.",
    ["method", "route", "status"],
)

ERRORS_TOTAL = Counter(
    "app_errors_total",
    "Total HTTP 5xx server errors handled by the application.",
    ["method", "route"],
)

REQUEST_SECONDS = Histogram(
    "app_request_seconds",
    "HTTP request latency in seconds.",
    ["method", "route"],
    buckets=LATENCY_BUCKETS,
)


def log_json(level, message, **extra):
    """Write a single structured JSON log line to stdout."""
    record = {
        "level": level,
        "message": message,
        "request_id": getattr(g, "request_id", None) if has_request_context() else None,
        "env": APP_ENV,
    }
    record.update(extra)
    print(json.dumps(record, separators=(",", ":")), flush=True)


def _route_label():
    """Return the matched Flask URL rule, or 'unmatched' for unknown paths."""
    if request.url_rule is not None:
        return request.url_rule.rule
    return "unmatched"


@app.before_request
def _start_request():
    g.start_time = time.perf_counter()
    g.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    log_json(
        "info",
        "request started",
        method=request.method,
        path=request.path,
        route=_route_label(),
        forwarded_for=request.headers.get("X-Forwarded-For"),
    )


@app.after_request
def _finish_request(response):
    request_id = getattr(g, "request_id", None)
    if request_id:
        response.headers["X-Request-ID"] = request_id

    duration = time.perf_counter() - getattr(g, "start_time", time.perf_counter())
    route = _route_label()
    status = response.status_code

    if route != "/metrics":
        REQUESTS_TOTAL.labels(method=request.method, route=route, status=str(status)).inc()
        REQUEST_SECONDS.labels(method=request.method, route=route).observe(duration)
        if status >= 500:
            ERRORS_TOTAL.labels(method=request.method, route=route).inc()

    level = "error" if status >= 500 else "info"
    log_json(
        level,
        "request finished",
        method=request.method,
        path=request.path,
        route=route,
        status=status,
        duration_ms=round(duration * 1000, 3),
    )
    return response


@app.errorhandler(HTTPException)
def _handle_http_exception(exc):
    """Preserve real HTTP status codes (e.g. 404) so they never become 500."""
    log_json(
        "warning",
        exc.description,
        status=exc.code,
        route=_route_label(),
    )
    return jsonify(error=exc.name, message=exc.description), exc.code


@app.errorhandler(Exception)
def _handle_unexpected_exception(exc):
    """Log unexpected server errors as JSON and return 500."""
    log_json(
        "error",
        f"unhandled exception: {exc}",
        status=500,
        route=_route_label(),
        error_type=type(exc).__name__,
    )
    return jsonify(error="Internal Server Error"), 500


# ── config helpers ───────────────────────────────────────────────────────────
def fingerprint(value):
    if not value:
        return "unset"
    return hashlib.sha256(value.encode()).hexdigest()[:12]


def config_hash():
    material = {
        "log_level": LOG_LEVEL,
        "cat_greeting": CAT_GREETING,
        "cats_per_page": CATS_PER_PAGE,
        "app_secret": fingerprint(APP_SECRET),
        "database": fingerprint(DATABASE_URL),
    }
    blob = json.dumps(material, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


# ── storage ──────────────────────────────────────────────────────────────────
def _db():
    import psycopg

    return psycopg.connect(DATABASE_URL, connect_timeout=3)


def init_db():
    for attempt in range(1, DB_RETRIES + 1):
        try:
            with _db() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS visits ("
                    "  id serial PRIMARY KEY, at timestamptz DEFAULT now())"
                )
            log_json("info", f"db ready after {attempt} attempt(s)")
            return True
        except Exception as exc:  # noqa: BLE001
            log_json("warning", f"db not ready ({attempt}/{DB_RETRIES}): {exc}")
            time.sleep(1)
    log_json("error", "giving up on the database — /visits will answer 503")
    return False


def bump_db():
    with _db() as conn:
        conn.execute("INSERT INTO visits DEFAULT VALUES")
        return conn.execute("SELECT count(*) FROM visits").fetchone()[0]


def bump_file():
    COUNTER_FILE.parent.mkdir(parents=True, exist_ok=True)
    n = int(COUNTER_FILE.read_text().strip() or 0) if COUNTER_FILE.exists() else 0
    n += 1
    COUNTER_FILE.write_text(str(n))
    return n


# ── routes ───────────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return "ok\n"


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.get("/ready")
def ready():
    body = {
        "env": APP_ENV,
        "config": config_hash(),
        "greeting": CAT_GREETING,
        "log_level": LOG_LEVEL,
        "cats_per_page": CATS_PER_PAGE,
        "secret": fingerprint(APP_SECRET),
        "database": fingerprint(DATABASE_URL),
        "store": "postgres" if DATABASE_URL else "file",
    }
    try:
        if DATABASE_URL:
            with _db() as conn:
                conn.execute("SELECT 1")
        return jsonify(ready=True, **body)
    except Exception as exc:  # noqa: BLE001
        log_json("error", f"readiness check failed: {exc}")
        return jsonify(ready=False, error=str(exc)[:200], **body), 503


@app.get("/whoami")
def whoami():
    return jsonify(
        host=socket.gethostname(),
        env=APP_ENV,
        instance=os.environ.get("INSTANCE_ID", socket.gethostname()),
        forwarded_for=request.headers.get("X-Forwarded-For"),
        request_id=g.request_id,
    )


@app.get("/version")
def version():
    return jsonify(sha=GIT_SHA, digest=IMAGE_DIGEST, env=APP_ENV)


@app.get("/visits")
def visits():
    try:
        n = bump_db() if DATABASE_URL else bump_file()
        return jsonify(visits=n, store="postgres" if DATABASE_URL else "file", env=APP_ENV)
    except Exception as exc:  # noqa: BLE001
        log_json("error", f"visits query failed: {exc}")
        return jsonify(error=str(exc)[:200], store="postgres" if DATABASE_URL else "file"), 503


@app.get("/cats")
def cats():
    page = max(1, int(request.args.get("page", "1")))
    start = (page - 1) * CATS_PER_PAGE
    return jsonify(
        greeting=CAT_GREETING,
        env=APP_ENV,
        page=page,
        per_page=CATS_PER_PAGE,
        total=len(CATALOGUE),
        cats=CATALOGUE[start : start + CATS_PER_PAGE],
    )


if __name__ == "__main__":
    if DATABASE_URL:
        init_db()
    port = int(os.environ.get("PORT", "8080"))
    log_json(
        "info",
        f"catshop up on {port}",
        port=port,
        config=config_hash(),
        store="postgres" if DATABASE_URL else str(COUNTER_FILE),
    )
    app.run(host="0.0.0.0", port=port, threaded=True)