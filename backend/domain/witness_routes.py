from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import witness
from domain.contracts import BlindInput

router = APIRouter(tags=["Independent gallery witness"])


@router.post("/dial-sessions/{session_id}/blind-card", status_code=201)
def card(session_id: int, user=Depends(allow("admin"))):
    with transaction() as conn:
        return witness.start(conn, session_id, user["id"])


@router.get("/blind-cards/{card_id}")
def view(card_id: int, user=Depends(allow("admin"))):
    with transaction() as conn:
        return witness.view(conn, card_id, user["id"])


@router.post("/blind-cards/{card_id}/observations")
def submit(card_id: int, body: BlindInput, user=Depends(allow("admin"))):
    with transaction() as conn:
        return witness.submit(conn, card_id, user["id"], body.points)
