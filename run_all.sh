#!/bin/bash
# Move to the project root directory
cd "$(dirname "$0")"
# Start Master Agent on port 8000
echo "Starting Master Agent on 8000..."
(
    cd master_agent
    source .venv/bin/activate
    uvicorn app.main:app --host 127.0.0.1 --port 8000
) &
MASTER_PID=$!
# Start RAG Backend on port 8001
echo "Starting RAG Backend on 8001..."
(
    cd rag-chatbot/backend
    source ../.venv/bin/activate
    uvicorn main:app --host 127.0.0.1 --port 8001
) &
RAG_PID=$!
# Start Text-to-SQL Backend on port 8002
echo "Starting Text-to-SQL Backend on 8002..."
(
    cd text-to-sql
    source .venv/bin/activate
    uvicorn app.main:app --host 127.0.0.1 --port 8002
) &
SQL_PID=$!
# Wait for backend services to start
sleep 4
# Start Streamlit frontend
echo "Starting Frontend..."
(
    cd master_agent
    source .venv/bin/activate
    streamlit run frontend/app.py
) &
FRONTEND_PID=$!
# Display service URLs
echo ""
echo "======================================"
echo "SQLPilot started"
echo "======================================"
echo "Master   : http://127.0.0.1:8000"
echo "RAG      : http://127.0.0.1:8001"
echo "SQL      : http://127.0.0.1:8002"
echo "Frontend : http://localhost:8501"
echo "======================================"
echo "CTRL+C = stop all"
echo ""
# Stop all services when the script receives CTRL+C or termination signal
trap '
kill $MASTER_PID $RAG_PID $SQL_PID $FRONTEND_PID 2>/dev/null
exit 0
' INT TERM
# Keep the startup script running
wait