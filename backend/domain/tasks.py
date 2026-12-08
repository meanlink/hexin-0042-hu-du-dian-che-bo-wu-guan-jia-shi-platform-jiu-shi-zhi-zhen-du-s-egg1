from core.errors import DomainError

from domain import analyses


def run(conn, kind, payload):
    if kind != analyses.TASK:
        raise DomainError(422, "Unknown dial bench task")
    return analyses.execute(conn, payload["session_id"], payload["revision"])
