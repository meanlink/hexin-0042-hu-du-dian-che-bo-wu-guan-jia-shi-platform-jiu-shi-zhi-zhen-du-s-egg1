from core.errors import DomainError


def find(conn, analysis_id):
    return conn.execute("SELECT * FROM blind_cards WHERE analysis_id=%s", (analysis_id,)).fetchone()


def get(conn, card_id):
    card = conn.execute(
        "SELECT b.*,a.session_id,a.revision FROM blind_cards b JOIN dial_analyses a ON a.id=b.analysis_id WHERE b.id=%s",
        (card_id,),
    ).fetchone()
    if card is None:
        raise DomainError(404, "Blind witness card not found")
    return card


def points(conn, card_id):
    return conn.execute("SELECT * FROM witness_points WHERE card_id=%s ORDER BY rpm", (card_id,)).fetchall()


def create(conn, analysis_id, actor, pairs):
    card = conn.execute(
        "INSERT INTO blind_cards(analysis_id,witness_id) VALUES (%s,%s) RETURNING *", (analysis_id, actor),
    ).fetchone()
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO witness_points(card_id,rpm,expected_up,expected_down) VALUES (%s,%s,%s,%s)",
                           [(card["id"], *row) for row in pairs])
    return card
