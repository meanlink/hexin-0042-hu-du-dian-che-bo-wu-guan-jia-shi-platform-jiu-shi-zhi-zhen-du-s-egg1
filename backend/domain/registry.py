from core.errors import DomainError


def dials(conn):
    return conn.execute("SELECT * FROM dial_instruments ORDER BY accession").fetchall()


def create(conn, body):
    return conn.execute(
        "INSERT INTO dial_instruments(accession,label,top_rpm,sweep_deg,allowed_hysteresis_deg) "
        "VALUES (%s,%s,%s,%s,%s) RETURNING *",
        (body.accession, body.label, body.top_rpm, body.sweep_deg, body.allowed_hysteresis_deg),
    ).fetchone()


def open_session(conn, dial_id, actor):
    if conn.execute("SELECT id FROM dial_instruments WHERE id=%s", (dial_id,)).fetchone() is None:
        raise DomainError(404, "Dial not found")
    return conn.execute(
        "INSERT INTO dial_sessions(dial_id,assembler_id) VALUES (%s,%s) RETURNING *", (dial_id, actor),
    ).fetchone()


def session(conn, key, *, lock=False):
    query = (
        "SELECT s.*, d.accession,d.label,d.top_rpm,d.sweep_deg,d.allowed_hysteresis_deg "
        "FROM dial_sessions s JOIN dial_instruments d ON d.id=s.dial_id WHERE s.id=%s"
    )
    if lock:
        query += " FOR UPDATE OF s"
    found = conn.execute(query, (key,)).fetchone()
    if found is None:
        raise DomainError(404, "Dial bench session not found")
    return found


def working(session):
    if session["state"] != "bench":
        raise DomainError(409, "A released exhibit dial cannot be recalibrated in this session")
