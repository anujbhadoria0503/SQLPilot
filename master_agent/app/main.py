from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from .graph.workflow import master_graph
from .services.logger import get_logger
app = FastAPI(
    title="Master Agent API",
    version="1.0.0",
)
logger = get_logger(__name__)
class QueryRequest(BaseModel):
    query: str
@app.get("/")
def home():
    return {
        "message": "Master Agent API is running"
    }
@app.post("/query")
def query(request: QueryRequest):
    if not request.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty.",
        )
    try:
        initial_state = {
            "messages": [
                {
                    "role": "user",
                    "content": request.query,
                }
            ],
            "sql_query": None,
        }
        logger.info(
            "Starting master query: %s",
            request.query,
        )
        result = master_graph.invoke(
            initial_state
        )
        messages = result.get(
            "messages",
            []
        )
        if not messages:
            raise HTTPException(
                status_code=500,
                detail="No response generated.",
            )
        final_message = messages[-1]
        response_text = getattr(
            final_message,
            "content",
            str(final_message),
        )
        sql_query = result.get(
            "sql_query"
        )
        logger.info(
            "Master query completed"
        )
        return {
            "query": request.query,
            "response": response_text,
            "sql_query": sql_query,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(
            "Master query failed"
        )
        raise HTTPException(
            status_code=500,
            detail=str(e),
        )
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
    )
