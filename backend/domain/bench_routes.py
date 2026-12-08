from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import analyses, registry, scale_sheet, sweeps
from domain.contracts import DialInput, Direction, SweepInput

router = APIRouter(tags=["Museum instrument bench"])


@router.get("/dials")
def dials(_user=Depends(allow())):
    with transaction() as conn:
        return registry.dials(conn)


@router.post("/dials", status_code=201)
def create(body: DialInput, _user=Depends(allow("admin"))):
    with transaction() as conn:
        return registry.create(conn, body)


@router.post("/dials/{dial_id}/sessions", status_code=201)
def session(dial_id: int, user=Depends(allow("operator"))):
    with transaction() as conn:
        return registry.open_session(conn, dial_id, user["id"])


@router.get("/dial-sessions/{session_id}")
def summary(session_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return registry.session(conn, session_id)


@router.post("/dial-sessions/{session_id}/sweeps/{direction}", status_code=201)
def sweep(session_id: int, direction: Direction, body: SweepInput, _user=Depends(allow("operator"))):
    with transaction() as conn:
        return sweeps.record(conn, session_id, direction, body)


@router.post("/dial-sessions/{session_id}/fit", status_code=202)
def fit(session_id: int, _user=Depends(allow("operator"))):
    with transaction() as conn:
        return analyses.request(conn, session_id)


@router.get("/dial-analyses/{analysis_id}")
def result(analysis_id: int, user=Depends(allow())):
    with transaction() as conn:
        return analyses.detail(conn, analysis_id, user)


@router.get("/dial-sessions/{session_id}/scale-sheet")
def sheet(session_id: int, card_id: int | None = None, _user=Depends(allow())):
    with transaction() as conn:
        return scale_sheet.final(conn, session_id, card_id)


@router.get("/blind-cards/{card_id}/scale-sheet")
def card_sheet(card_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return scale_sheet.by_card(conn, card_id)
