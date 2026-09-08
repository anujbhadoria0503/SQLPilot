import json
import shutil
from datetime import datetime
from pathlib import Path
# Set base project directory
BASE_DIR = Path(__file__).resolve().parents[2]
# Set sessions storage directory
SESSIONS_DIR = BASE_DIR / "runtime" / "sessions"
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
# Create and return session directory
def _session_dir(session_id: str) -> Path:
    path = SESSIONS_DIR / session_id
    path.mkdir(parents=True, exist_ok=True)
    return path
# Get history file path
def _history_file(session_id: str) -> Path:
    return _session_dir(session_id) / "history.json"
# Get files metadata file path
def _files_file(session_id: str) -> Path:
    return _session_dir(session_id) / "files.json"
# Read JSON data from a file
def _read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception:
        return default
# Write JSON data safely using a temporary file
def _write_json(path: Path, data):
    temp = path.with_suffix(".tmp")
    with open(temp, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    temp.replace(path)
# Get conversation history for a session
def get_history(session_id: str):
    return _read_json(_history_file(session_id), [])
# Add a message to session history
def add_message(session_id: str, role: str, content: str):
    history = get_history(session_id)
    history.append({
        "role": role,
        "content": content,
        "created_at": datetime.utcnow().isoformat(),
    })
    _write_json(_history_file(session_id), history)
# Get uploaded files for a session
def get_files(session_id: str):
    return _read_json(_files_file(session_id), [])
# Add or update a file for a session
def add_file(session_id: str, filename: str, file_type: str):
    files = get_files(session_id)
    for existing in files:
        if existing.get("filename") == filename:
            existing["file_type"] = file_type
            break
    else:
        files.append({
            "filename": filename,
            "file_type": file_type,
            "uploaded_at": datetime.utcnow().isoformat(),
        })
    _write_json(_files_file(session_id), files)
# Permanently delete Master Agent session data
def delete_session(session_id: str):
    session_id = session_id.strip()
    if not session_id:
        raise ValueError("session_id is required.")
    session_path = SESSIONS_DIR / session_id
    if session_path.exists():
        if not session_path.is_dir():
            raise ValueError("Session path is not a directory.")
        shutil.rmtree(session_path)
# Get all active sessions
def get_sessions():
    result = []
    if not SESSIONS_DIR.exists():
        return result
    for session_dir in SESSIONS_DIR.iterdir():
        if not session_dir.is_dir():
            continue
        session_id = session_dir.name
        history = get_history(session_id)
        files = get_files(session_id)
        if not history and not files:
            continue
        title = "New Chat"
        for message in history:
            if message.get("role") == "user":
                content = message.get("content", "").strip()
                if content:
                    title = content[:50]
                    break
        result.append({
            "session_id": session_id,
            "title": title,
            "messages": history,
            "files": files,
        })
    # Sort sessions by latest message time
    result.sort(
        key=lambda item: item["messages"][-1].get("created_at", "") if item["messages"] else "",
        reverse=True,
    )
    return result