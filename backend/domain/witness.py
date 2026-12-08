from core.errors import DomainError

from domain import analysis_store, blind_store, dial_curve, registry, scale_sheet


def view(conn, card_id, actor):
    card = blind_store.get(conn, card_id)
    if card["witness_id"] != actor:
        raise DomainError(403, "Only the assigned witness may handle this blind card")
    readings = blind_store.points(conn, card_id)
    return {**card, "points": [{"rpm": x["rpm"]} for x in readings] if card["state"] == "issued" else readings}


def start(conn, session_id, actor):
    session = registry.session(conn, session_id, lock=True)
    registry.working(session)
    if actor == session["assembler_id"]:
        raise DomainError(403, "The instrument assembler cannot be its blind witness")
    fit = analysis_store.for_revision(conn, session_id, session["revision"])
    if not fit or fit["state"] != "usable":
        raise DomainError(409, "Both directional curves must meet the display tolerance before issuing a blind card")
    card = blind_store.find(conn, fit["id"])
    if card is None:
        knots = analysis_store.knots(conn, fit["id"])
        card = blind_store.create(
            conn, fit["id"], actor,
            dial_curve.blind_points(knots["up"], knots["down"], session["sweep_deg"]),
        )
    return view(conn, card["id"], actor)


def submit(conn, card_id, actor, inputs):
    card = blind_store.get(conn, card_id)
    session = registry.session(conn, card["session_id"], lock=True)
    current = view(conn, card_id, actor)
    if current["state"] != "issued":
        return current
    registry.working(session)
    if card["revision"] != session["revision"]:
        raise DomainError(409, "The staircase changed after this card was issued; issue a new card for the new fit")
    wanted = blind_store.points(conn, card_id)
    entered = {point.rpm: point for point in inputs}
    if set(entered) != {p["rpm"] for p in wanted}:
        raise DomainError(422, "Submit both assigned intermediate speeds in one blind reading")
    verdict = True
    for point in wanted:
        measured = entered[point["rpm"]]
        if max(measured.observed_up, measured.observed_down) > session["sweep_deg"]:
            raise DomainError(422, "Observed blind point exceeds the dial arc")
        error = max(abs(measured.observed_up - point["expected_up"]),
                    abs(measured.observed_down - point["expected_down"]))
        actual_gap = abs(measured.observed_up - measured.observed_down)
        verdict &= error <= 2 and actual_gap <= session["allowed_hysteresis_deg"]
        conn.execute("UPDATE witness_points SET observed_up=%s,observed_down=%s WHERE card_id=%s AND rpm=%s",
                     (measured.observed_up, measured.observed_down, card_id, point["rpm"]))
    conn.execute("UPDATE blind_cards SET state=%s,decided_at=now() WHERE id=%s",
                 ("passed" if verdict else "failed", card_id))
    if verdict:
        conn.execute("UPDATE dial_sessions SET state='released' WHERE id=%s", (card["session_id"],))
        # Freeze the gallery issuance against this exact card before responding;
        # later fit retries/interruptions keep this old issued version.
        scale_sheet.freeze(conn, card_id)
    return view(conn, card_id, actor)
