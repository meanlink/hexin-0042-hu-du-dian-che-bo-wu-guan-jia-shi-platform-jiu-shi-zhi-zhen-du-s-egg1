from psycopg.types.json import Jsonb

from core.errors import DomainError

from domain import analysis_store, blind_store, registry


def display_steps(curves):
    return [
        {"rpm": up["rpm"], "up_deg": up["fitted_deg"], "down_deg": down["fitted_deg"],
         "hysteresis_deg": round(abs(up["fitted_deg"] - down["fitted_deg"]), 5)}
        for up, down in zip(curves["up"], curves["down"], strict=True)
    ]


def build_payload(conn, session, card):
    """Build the issuance payload from the exact analysis bound to the card."""
    fit = analysis_store.get(conn, card["analysis_id"])
    curves = analysis_store.knots(conn, fit["id"])
    return {
        "accession": session["accession"],
        "label": session["label"],
        "session_id": session["id"],
        "revision": session["revision"],
        "blind_card_id": card["id"],
        "analysis_id": fit["id"],
        "scale_version": f"card-{card['id']}-rev-{session['revision']}",
        "peak_hysteresis_deg": fit["peak_hysteresis_deg"],
        "display_steps": display_steps(curves),
    }


def freeze(conn, card_id):
    """Freeze the issued scale for a passing card. Idempotent: the first
    issuance wins, so a fit retry can never replace an already issued scale."""
    card = blind_store.get(conn, card_id)
    if card["scale_snapshot"] is not None:
        return dict(card["scale_snapshot"])
    session = registry.session(conn, card["session_id"])
    payload = build_payload(conn, session, card)
    conn.execute(
        "UPDATE blind_cards SET scale_snapshot=%s, issued_at=now() WHERE id=%s",
        (Jsonb(payload), card_id),
    )
    return payload


def _released_card(conn, session_id, card_id=None):
    session = registry.session(conn, session_id)
    if session["state"] != "released":
        raise DomainError(409, "The dial needs a successful blind card before exposing its gallery scale sheet")
    if card_id is not None:
        card = blind_store.get(conn, card_id)
        if card["session_id"] != session_id:
            raise DomainError(404, "Blind card does not belong to this bench session")
        if card["state"] != "passed":
            raise DomainError(409, "This blind card has not issued a gallery scale")
        return session, card
    card = conn.execute(
        "SELECT b.* FROM blind_cards b "
        "JOIN dial_analyses a ON a.id = b.analysis_id "
        "WHERE a.session_id = %s AND b.state = 'passed' "
        "ORDER BY b.decided_at DESC, b.id DESC LIMIT 1",
        (session_id,),
    ).fetchone()
    if card is None:
        raise DomainError(409, "No passed blind card issues a scale sheet for this session")
    return session, card


def final(conn, session_id, card_id=None):
    """Gallery lookup for a session.  When ``card_id`` is given the sheet is
    read back from that exact card's issuance result; otherwise the session's
    single passed (releasing) card is used."""
    session, card = _released_card(conn, session_id, card_id)
    if card["scale_snapshot"] is not None:
        payload = dict(card["scale_snapshot"])
        payload["blind_card_id"] = card["id"]
        return payload
    payload = build_payload(conn, session, card)
    conn.execute(
        "UPDATE blind_cards SET scale_snapshot=%s, issued_at=coalesce(issued_at, now()) WHERE id=%s",
        (Jsonb(payload), card["id"]),
    )
    return payload


def by_card(conn, card_id):
    """Exhibition re-check: the scale is only ever read by the same card that
    carried the successful blind witness."""
    card = blind_store.get(conn, card_id)
    if card["state"] != "passed":
        raise DomainError(409, "The blind card has not passed; no scale is issued from it")
    if card["scale_snapshot"] is not None:
        return dict(card["scale_snapshot"])
    return final(conn, card["session_id"], card["id"])
