from contextvars import ContextVar
# Store the current SQLPilot session ID
_session_id = ContextVar(
    "sqlpilot_session_id",
    default=None,
)
# Set the current session ID
def set_session_id(session_id: str):
    return _session_id.set(session_id)
# Get the current session ID
def get_session_id():
    return _session_id.get()
# Reset the session ID using the saved token
def reset_session_id(token):
    _session_id.reset(token)