"""SQLite persistence for agents, commands, results, and beacon timestamps."""

import math
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "c2.db"

# Any gap between consecutive beacon timestamps larger than this value
# (in seconds) is treated as a SESSION BOUNDARY and excluded from the
# interval calculation.  This prevents a long server-down period from
# producing a falsely huge average interval.
SESSION_GAP_THRESHOLD = 300  # 5 minutes


# ── Connection helpers ──────────────────────────────────────────────────────

def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# ── Schema ──────────────────────────────────────────────────────────────────

def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS agents (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id    TEXT UNIQUE NOT NULL,
                hostname    TEXT,
                platform    TEXT,
                ip_address  TEXT,
                first_seen  TEXT NOT NULL,
                last_seen   TEXT NOT NULL,
                status      TEXT DEFAULT 'active'
            );

            CREATE TABLE IF NOT EXISTS commands (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id     TEXT NOT NULL,
                command_text TEXT NOT NULL,
                command_type TEXT DEFAULT 'shell',
                status       TEXT DEFAULT 'queued',
                created_at   TEXT NOT NULL,
                executed_at  TEXT
            );

            CREATE TABLE IF NOT EXISTS results (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                command_id  INTEGER,
                agent_id    TEXT NOT NULL,
                output      TEXT,
                received_at TEXT NOT NULL,
                FOREIGN KEY (command_id) REFERENCES commands(id)
            );

            CREATE TABLE IF NOT EXISTS beacons (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id  TEXT NOT NULL,
                timestamp TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_beacons_agent
                ON beacons (agent_id, timestamp);
            """
        )


# ── Utilities ───────────────────────────────────────────────────────────────

def now_iso() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _parse_ts(ts_str: str) -> datetime:
    return datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")


# ── Agents ──────────────────────────────────────────────────────────────────

def upsert_agent(agent_id, hostname, platform, ip_address):
    ts = now_iso()
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM agents WHERE agent_id = ?", (agent_id,)
        ).fetchone()
        if existing:
            conn.execute(
                """UPDATE agents
                   SET hostname=?, platform=?, ip_address=?,
                       last_seen=?, status='active'
                   WHERE agent_id=?""",
                (hostname, platform, ip_address, ts, agent_id),
            )
        else:
            conn.execute(
                """INSERT INTO agents
                   (agent_id, hostname, platform, ip_address, first_seen, last_seen)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (agent_id, hostname, platform, ip_address, ts, ts),
            )


def list_agents():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM agents ORDER BY last_seen DESC"
        ).fetchall()
        return [dict(r) for r in rows]


# ── Commands ─────────────────────────────────────────────────────────────────

def queue_command(agent_id, command_text, command_type="shell"):
    ts = now_iso()
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO commands
               (agent_id, command_text, command_type, status, created_at)
               VALUES (?, ?, ?, 'queued', ?)""",
            (agent_id, command_text, command_type, ts),
        )
        return cur.lastrowid


def pop_queued_command(agent_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT * FROM commands
               WHERE agent_id=? AND status='queued'
               ORDER BY id ASC LIMIT 1""",
            (agent_id,),
        ).fetchone()
        if not row:
            return None
        conn.execute(
            "UPDATE commands SET status='sent', executed_at=? WHERE id=?",
            (now_iso(), row["id"]),
        )
        return dict(row)


def store_result(command_id, agent_id, output):
    ts = now_iso()
    with get_db() as conn:
        conn.execute(
            """INSERT INTO results (command_id, agent_id, output, received_at)
               VALUES (?, ?, ?, ?)""",
            (command_id, agent_id, output, ts),
        )
        if command_id:
            conn.execute(
                "UPDATE commands SET status='completed' WHERE id=?",
                (command_id,),
            )


def get_command_history(agent_id=None, limit=50):
    with get_db() as conn:
        if agent_id:
            rows = conn.execute(
                """SELECT c.*, r.output, r.received_at AS result_at
                   FROM commands c
                   LEFT JOIN results r ON c.id = r.command_id
                   WHERE c.agent_id=?
                   ORDER BY c.id DESC LIMIT ?""",
                (agent_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT c.*, r.output, r.received_at AS result_at
                   FROM commands c
                   LEFT JOIN results r ON c.id = r.command_id
                   ORDER BY c.id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]


# ── Beacons ──────────────────────────────────────────────────────────────────

def log_beacon(agent_id: str) -> None:
    """Record a beacon timestamp for *agent_id*."""
    with get_db() as conn:
        conn.execute(
            "INSERT INTO beacons (agent_id, timestamp) VALUES (?, ?)",
            (agent_id, now_iso()),
        )


def get_beacon_timestamps(agent_id: str, limit: int = 200) -> list[str]:
    """Return the most recent *limit* beacon timestamps for *agent_id*, oldest first."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT timestamp FROM beacons
               WHERE agent_id = ?
               ORDER BY timestamp DESC LIMIT ?""",
            (agent_id, limit),
        ).fetchall()
    # Reverse so list is chronological (oldest → newest)
    return [r["timestamp"] for r in reversed(rows)]


def compute_beacon_stats(agent_id: str) -> dict:
    """
    Calculate beacon statistics for *agent_id*.

    Interval handling
    -----------------
    Consecutive beacon timestamps are subtracted to produce intervals.
    Any interval > SESSION_GAP_THRESHOLD seconds is treated as a session
    boundary (e.g., server restart) and excluded, so old history does not
    contaminate the current-session statistics.

    Risk classification (rule-based)
    ---------------------------------
    std_dev < 0.5  → HIGH   (very regular — textbook C2 signature)
    std_dev < 2.0  → MEDIUM (slightly irregular)
    std_dev >= 2.0 → LOW    (high variability — harder to detect)

    Returns a dict with keys:
        beacon_count, intervals_used, avg_interval, std_dev,
        risk, min_interval, max_interval, session_gaps_excluded
    """
    timestamps = get_beacon_timestamps(agent_id)
    beacon_count = len(timestamps)

    base = {
        "beacon_count":           beacon_count,
        "intervals_used":         0,
        "avg_interval":           None,
        "std_dev":                None,
        "risk":                   "UNKNOWN",
        "min_interval":           None,
        "max_interval":           None,
        "session_gaps_excluded":  0,
    }

    if beacon_count < 2:
        return base   # not enough data for interval calculation

    # Build list of valid (intra-session) intervals
    dts = [_parse_ts(ts) for ts in timestamps]
    intervals: list[float] = []
    gaps_excluded = 0

    for i in range(1, len(dts)):
        delta = (dts[i] - dts[i - 1]).total_seconds()
        if delta > SESSION_GAP_THRESHOLD:
            gaps_excluded += 1
        else:
            intervals.append(delta)

    base["session_gaps_excluded"] = gaps_excluded

    if not intervals:
        return base   # all gaps were session boundaries

    n = len(intervals)
    avg = sum(intervals) / n

    if n >= 2:
        variance = sum((x - avg) ** 2 for x in intervals) / (n - 1)  # sample std dev
        std_dev  = math.sqrt(variance)
    else:
        std_dev = 0.0   # only one interval; std dev undefined → treat as 0

    # Risk classification
    if std_dev < 0.5:
        risk = "HIGH"
    elif std_dev < 2.0:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    base.update({
        "intervals_used": n,
        "avg_interval":   round(avg, 2),
        "std_dev":        round(std_dev, 3),
        "risk":           risk,
        "min_interval":   round(min(intervals), 2),
        "max_interval":   round(max(intervals), 2),
    })
    return base
