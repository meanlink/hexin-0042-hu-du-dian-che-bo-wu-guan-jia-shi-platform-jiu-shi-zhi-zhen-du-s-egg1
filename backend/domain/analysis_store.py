from core.errors import DomainError


def get(conn, key):
    row = conn.execute("SELECT * FROM dial_analyses WHERE id=%s", (key,)).fetchone()
    if row is None:
        raise DomainError(404, "Dial fit not found")
    return row


def for_revision(conn, session_id, revision):
    return conn.execute(
        "SELECT * FROM dial_analyses WHERE session_id=%s AND revision=%s", (session_id, revision),
    ).fetchone()


def knots(conn, analysis_id):
    rows = conn.execute(
        "SELECT rpm,direction,source_deg,fitted_deg FROM fitted_steps WHERE analysis_id=%s ORDER BY rpm",
        (analysis_id,),
    ).fetchall()
    return {direction: [r for r in rows if r["direction"] == direction] for direction in ("up", "down")}


def persist(conn, key, curves, peak, rmse, issue):
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO fitted_steps(analysis_id,direction,rpm,source_deg,fitted_deg) "
            "VALUES (%s,%s,%s,%s,%s) "
            "ON CONFLICT (analysis_id,direction,rpm) DO UPDATE SET "
            "source_deg=EXCLUDED.source_deg, fitted_deg=EXCLUDED.fitted_deg",
            [(key, direction, *p) for direction, curve in curves.items() for p in curve],
        )
    return conn.execute(
        "UPDATE dial_analyses SET state=%s,peak_hysteresis_deg=%s,max_rmse_deg=%s,issue=%s WHERE id=%s RETURNING *",
        ("needs_adjustment" if issue else "usable", peak, rmse, issue, key),
    ).fetchone()
