from contextvars import ContextVar


_session_id = ContextVar(
    "sqlpilot_session_id",
    default=None,
)


def set_session_id(session_id: str):
    return _session_id.set(session_id)


def get_session_id():
    return _session_id.get()


def reset_session_id(token):
    _session_id.reset(token)
