from core.errors import DomainError
from core.jobs import enqueue

from domain import analysis_store, dial_curve, registry, sweeps

TASK = "fit_dial_directions"


def request(conn, session_id):
    session = registry.session(conn, session_id, lock=True)
    registry.working(session)
    revision = session["revision"]
    existing = analysis_store.for_revision(conn, session_id, revision)
    if existing:
        job = conn.execute("SELECT status FROM jobs WHERE id=%s", (existing["job_id"],)).fetchone()
        if job["status"] == "failed":
            retry = enqueue(conn, TASK, {"session_id": session_id, "revision": revision})
            return conn.execute("UPDATE dial_analyses SET job_id=%s WHERE id=%s RETURNING *",
                                (retry["id"], existing["id"])).fetchone()
        return existing
    data = sweeps.at_revision(conn, session_id, revision)
    if set(data) != {"up", "down"}:
        raise DomainError(409, "Both travel directions must be measured")
    speed = {direction: [p["rpm"] for p in rows] for direction, rows in data.items()}
    if speed["up"] != speed["down"]:
        raise DomainError(409, "Up and down sheets must use identical RPM steps")
    if sum(b - a >= 2 for a, b in zip(speed["up"], speed["up"][1:])) < 2:
        raise DomainError(409, "The staircase needs two unmeasured intermediate blind speeds")
    job = enqueue(conn, TASK, {"session_id": session_id, "revision": revision})
    return conn.execute(
        "INSERT INTO dial_analyses(session_id,revision,job_id) VALUES (%s,%s,%s) RETURNING *",
        (session_id, revision, job["id"]),
    ).fetchone()


def execute(conn, session_id, revision):
    dial = registry.session(conn, session_id)
    current = analysis_store.for_revision(conn, session_id, revision)
    curves, gap, rmse, issue = dial_curve.assemble(
        sweeps.at_revision(conn, session_id, revision), dial["allowed_hysteresis_deg"],
    )
    return analysis_store.persist(conn, current["id"], curves, gap, rmse, issue)


def detail(conn, key, actor):
    row = analysis_store.get(conn, key)
    session = registry.session(conn, row["session_id"])
    reveal = actor["id"] == session["assembler_id"] or session["state"] == "released"
    return {**row, "current_revision": row["revision"] == session["revision"],
            "knots": analysis_store.knots(conn, key) if reveal else None}
