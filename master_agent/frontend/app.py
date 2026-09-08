import uuid
from pathlib import Path
import requests
import streamlit as st
import pandas as pd
import re
# Backend service URLs
MASTER_URL = "http://127.0.0.1:8000"
RAG_URL = "http://127.0.0.1:8001"
SQL_URL = "http://127.0.0.1:8002"
st.set_page_config(
    page_title="SQLPilot",
    page_icon="🤖",
    layout="wide",
)
# Create a unique chat session
def create_session():
    return str(
        uuid.uuid4()
    )
# Initialize session ID
if "session_id" not in st.session_state:
    st.session_state.session_id = create_session()
# Initialize chat messages
if "messages" not in st.session_state:
    st.session_state.messages = []
# Initialize uploaded files
if "files" not in st.session_state:
    st.session_state.files = []
# Initialize previous sessions
if "sessions" not in st.session_state:
    st.session_state.sessions = []
# Track the last uploaded file
if "last_uploaded_name" not in st.session_state:
    st.session_state.last_uploaded_name = None
# Load previous chat sessions
def load_sessions():
    try:
        response = requests.get(
            f"{MASTER_URL}/sessions",
            timeout=20,
        )
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.RequestException:
        pass
    return []
# Load messages and files for a session
def load_history(session_id):
    try:
        response = requests.get(
            f"{MASTER_URL}/history/{session_id}",
            timeout=20,
        )
        if response.status_code == 200:
            data = response.json()
            return (
                data.get(
                    "messages",
                    [],
                ),
                data.get(
                    "files",
                    [],
                ),
            )
    except requests.exceptions.RequestException:
        pass
    return [], []
# Send user query to Master Agent
def ask_master_agent(query):
    try:
        response = requests.post(
            f"{MASTER_URL}/query",
            json={
                "query": query,
                "session_id": st.session_state.session_id,
            },
            timeout=180,
        )
        if response.status_code == 200:
            data = response.json()
            return {
                "answer": data.get(
                    "response",
                    "No response generated.",
                ),
                "sql_query": data.get(
                    "sql_query"
                ),
                "sql_result": data.get(
                    "sql_result"
                ),
            }
        st.error(
            f"Backend error: "
            f"{response.status_code}"
        )
        st.code(
            response.text
        )
        return None
    except requests.exceptions.ConnectionError:
        st.error(
            "Could not connect to Master Agent backend."
        )
        return None
    except requests.exceptions.Timeout:
        st.error(
            "Request timed out."
        )
        return None
    except requests.exceptions.RequestException as e:
        st.error(
            f"Request failed: {e}"
        )
        return None
# Register uploaded file metadata
def register_file(
    filename,
    file_type,
):
    try:
        response = requests.post(
            f"{MASTER_URL}/register-file",
            json={
                "session_id": st.session_state.session_id,
                "filename": filename,
                "file_type": file_type,
            },
            timeout=20,
        )
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False
# Upload file to the appropriate backend
def upload_file(uploaded_file):
    filename = Path(
        uploaded_file.name
    ).name
    extension = Path(
        filename
    ).suffix.lower()
    # Upload CSV files to SQL backend
    if extension == ".csv":
        upload_url = (
            f"{SQL_URL}/upload"
        )
        file_type = "SQL"
    # Upload PDF and DOCX files to RAG backend
    elif extension in {
        ".pdf",
        ".docx",
    }:
        upload_url = (
            f"{RAG_URL}/upload"
        )
        file_type = "RAG"
    else:
        st.error(
            "Only CSV, PDF and DOCX files are supported."
        )
        return False
    try:
        response = requests.post(
            upload_url,
            files={
                "file": (
                    filename,
                    uploaded_file.getvalue(),
                    uploaded_file.type,
                )
            },
            params={
                "session_id": st.session_state.session_id,
            },
            timeout=180,
        )
        if response.status_code != 200:
            st.error(
                f"Upload failed: "
                f"HTTP {response.status_code}"
            )
            st.code(
                response.text
            )
            return False
        # Register file metadata with Master Agent
        if not register_file(
            filename,
            file_type,
        ):
            st.warning(
                "File uploaded, but "
                "metadata registration failed."
            )
        existing_names = [
            item.get("filename")
            for item in st.session_state.files
        ]
        if filename not in existing_names:
            st.session_state.files.append(
                {
                    "filename": filename,
                    "file_type": file_type,
                }
            )
        st.success(
            f"{filename} uploaded successfully."
        )
        return True
    except requests.exceptions.ConnectionError:
        st.error(
            "Required backend is not reachable."
        )
        return False
    except requests.exceptions.Timeout:
        st.error(
            "Upload timed out."
        )
        return False
    except requests.exceptions.RequestException as e:
        st.error(
            f"Upload failed: {e}"
        )
        return False
# Start a new chat session
def new_chat():
    st.session_state.session_id = (
        create_session()
    )
    st.session_state.messages = []
    st.session_state.files = []
    st.session_state.last_uploaded_name = None
# Open an existing chat session
def open_chat(session_id):
    messages, files = load_history(
        session_id
    )
    st.session_state.session_id = (
        session_id
    )
    st.session_state.messages = (
        messages
    )
    st.session_state.files = (
        files
    )
    st.session_state.last_uploaded_name = None
# Permanently delete a chat session
def delete_chat(session_id):
    try:
        response = requests.delete(
            f"{MASTER_URL}/sessions/{session_id}",
            timeout=90,
        )
        if response.status_code == 200:
            if (
                session_id
                == st.session_state.session_id
            ):
                new_chat()
            st.session_state.sessions = (
                load_sessions()
            )
            return True, ""
        return (
            False,
            response.text,
        )
    except requests.exceptions.ConnectionError:
        return (
            False,
            "Could not connect to Master Agent backend.",
        )
    except requests.exceptions.Timeout:
        return (
            False,
            "Session deletion timed out.",
        )
    except requests.exceptions.RequestException as e:
        return (
            False,
            str(e),
        )
# Refresh available chat sessions
st.session_state.sessions = (
    load_sessions()
)
with st.sidebar:
    st.title(
        "🤖 SQLPilot"
    )
    if st.button(
        "➕ New Chat",
        use_container_width=True,
    ):
        new_chat()
        st.rerun()
    st.divider()
    st.subheader(
        "📁 Upload File"
    )
    uploaded_file = st.file_uploader(
        "CSV / PDF / DOCX",
        type=[
            "csv",
            "pdf",
            "docx",
        ],
    )
    if uploaded_file is not None:
        if (
            st.session_state.last_uploaded_name
            != uploaded_file.name
        ):
            if upload_file(
                uploaded_file
            ):
                st.session_state.last_uploaded_name = (
                    uploaded_file.name
                )
    # Display currently uploaded files
    if st.session_state.files:
        st.subheader(
            "📎 Current Files"
        )
        for file_info in (
            st.session_state.files
        ):
            st.write(
                f"• "
                f"{file_info.get('filename', '')} "
                f"({file_info.get('file_type', '')})"
            )
    st.divider()
    st.subheader(
        "💬 Previous Chats"
    )
    if not st.session_state.sessions:
        st.caption(
            "No previous chats."
        )
    else:
        # Display previous chat sessions
        for session in (
            st.session_state.sessions
        ):
            session_id = session.get(
                "session_id"
            )
            title = session.get(
                "title",
                "Previous Chat",
            )
            if session_id == (
                st.session_state.session_id
            ):
                continue
            chat_col, delete_col = st.columns(
                [5, 1]
            )
            with chat_col:
                if st.button(
                    title,
                    key=f"chat_{session_id}",
                    use_container_width=True,
                ):
                    open_chat(
                        session_id
                    )
                    st.rerun()
            with delete_col:
                if st.button(
                    "🗑️",
                    key=f"delete_{session_id}",
                    help="Permanently delete this chat",
                    use_container_width=True,
                ):
                    success, error = delete_chat(
                        session_id
                    )
                    if success:
                        st.rerun()
                    else:
                        st.error(
                            f"Delete failed: {error}"
                        )
st.title(
    "🤖 SQLPilot"
)
st.caption(
    f"Session ID: {st.session_state.session_id}"
)
st.caption(
    "Ask questions about your database "
    "or uploaded documents."
)
# Display existing chat messages
for message in (
    st.session_state.messages
):
    role = message.get(
        "role",
        "assistant",
    )
    content = message.get(
        "content",
        "",
    )
    with st.chat_message(role):
        st.markdown(
            content
        )
query = st.chat_input(
    "Ask anything..."
)
if query:
    # Add user query to chat history
    st.session_state.messages.append(
        {
            "role": "user",
            "content": query,
        }
    )
    with st.chat_message("user"):
        st.markdown(
            query
        )
    with st.chat_message("assistant"):
        with st.spinner(
            "Thinking..."
        ):
            result = ask_master_agent(
                query
            )
        if result:
            answer = result[
                "answer"
            ]
            sql_query = result[
                "sql_query"
            ]
            sql_result = result.get(
                "sql_result"
            )
            # Render actual SQL execution results as a proper table.
            if sql_result:
                st.markdown(
                    "**📊 Database Results**"
                )
                if isinstance(
                    sql_result,
                    dict,
                ):
                    rows = sql_result.get(
                        "rows",
                        [],
                    )
                    columns = sql_result.get(
                        "columns",
                        [],
                    )
                    if rows:
                        st.dataframe(
                            pd.DataFrame(
                                rows,
                                columns=(
                                    columns
                                    if columns
                                    else None
                                ),
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )
                    elif (
                        sql_result.get(
                            "rows_affected"
                        )
                        is not None
                    ):
                        st.dataframe(
                            pd.DataFrame(
                                [
                                    {
                                        "rows_affected":
                                            sql_result.get(
                                                "rows_affected"
                                            )
                                    }
                                ]
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )
                    else:
                        st.code(
                            sql_result
                        )
                else:
                    st.code(
                        sql_result
                    )
            # Render SQL results from Markdown if needed.
            table_pattern = re.compile(
                r"(\|[^\n]+\|\n\|[-: |]+\|\n(?:\|[^\n]+\|\n?)+)",
                re.MULTILINE,
            )
            table_match = table_pattern.search(
                answer
            )
            if table_match:
                table_text = (
                    table_match.group(1).strip()
                )
                lines = [
                    line.strip()
                    for line in table_text.splitlines()
                    if line.strip()
                ]
                if len(lines) >= 3:
                    headers = [
                        cell.strip()
                        for cell in lines[0]
                        .strip("|")
                        .split("|")
                    ]
                    rows = []
                    for line in lines[2:]:
                        values = [
                            cell.strip()
                            for cell in line
                            .strip("|")
                            .split("|")
                        ]
                        if len(values) == len(headers):
                            rows.append(
                                values
                            )
                    if rows:
                        before_table = (
                            answer[
                                :table_match.start()
                            ].strip()
                        )
                        after_table = (
                            answer[
                                table_match.end():
                            ].strip()
                        )
                        if before_table:
                            st.markdown(
                                before_table
                            )
                        st.dataframe(
                            pd.DataFrame(
                                rows,
                                columns=headers,
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )
                        if after_table:
                            st.markdown(
                                after_table
                            )
                    else:
                        st.markdown(
                            answer
                        )
                else:
                    st.markdown(
                        answer
                    )
            else:
                st.markdown(
                    answer
                )
            # Display generated SQL query
            if sql_query:
                sql_text = (
                    "**🔍 SQL Query**\n\n"
                    "```sql\n"
                    f"{sql_query}\n"
                    "```"
                )
                st.markdown(
                    sql_text
                )
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": (
                            f"{answer}\n\n"
                            f"{sql_text}"
                        ),
                    }
                )
            else:
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": answer,
                    }
                )
        else:
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": (
                        "Sorry, I could not "
                        "generate a response."
                    ),
                }
            )
