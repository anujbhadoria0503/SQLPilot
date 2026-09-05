from fastapi import (
    APIRouter,
    File,
    UploadFile,
    HTTPException,
)

import os
import shutil
from pathlib import Path

from app.services.embedding import create_embeddings
from app.services.qdrant_service import save_embeddings
from app.services.document_parser import parse_document


router = APIRouter()


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    session_id: str | None = None,
):
    if not session_id or not session_id.strip():
        raise HTTPException(
            status_code=400,
            detail="session_id is required.",
        )

    allowed_extensions = {
        ".pdf",
        ".docx",
    }

    filename = file.filename or ""

    extension = os.path.splitext(
        filename
    )[1].lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported file type. "
                "Only PDF and DOCX files are allowed."
            ),
        )

    safe_filename = Path(
        filename
    ).name

    base_dir = Path(
        __file__
    ).resolve().parents[3]

    upload_dir = (
        base_dir
        / "uploads"
        / "sessions"
        / session_id
    )

    upload_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    file_path = (
        upload_dir / safe_filename
    )

    with open(
        file_path,
        "wb",
    ) as buffer:

        shutil.copyfileobj(
            file.file,
            buffer,
        )

    print(
        "\n=========================================="
    )

    print(
        "DOCUMENT UPLOAD"
    )

    print(
        "=========================================="
    )

    print(
        f"Session ID: {session_id}"
    )

    print(
        f"Filename: {safe_filename}"
    )

    print(
        f"Type: {extension}"
    )

    try:
        chunks = parse_document(
            str(file_path)
        )

    except Exception as e:

        print(
            f"Document parsing failed: {e}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                f"Document parsing failed: {e}"
            ),
        )

    if not chunks:

        return {
            "message":
                "No content found in document",

            "filename":
                safe_filename,

            "session_id":
                session_id,

            "chunks":
                0,
        }

    paragraph_count = sum(
        1
        for chunk in chunks
        if chunk.get("type") == "paragraph"
    )

    table_count = sum(
        1
        for chunk in chunks
        if chunk.get("type") == "table"
    )

    print(
        f"Created {len(chunks)} document chunks."
    )

    print(
        f"Paragraph chunks: {paragraph_count}"
    )

    print(
        f"Table chunks: {table_count}"
    )

    print(
        "Creating embeddings..."
    )

    embeddings = create_embeddings(
        chunks
    )

    print(
        f"Created {len(embeddings)} embeddings."
    )

    print(
        "Saving embeddings..."
    )

    save_embeddings(
        chunks,
        embeddings,
        safe_filename,
        session_id,
    )

    print(
        "Document indexing completed."
    )

    print(
        "==========================================\n"
    )

    return {
        "message":
            "Document uploaded successfully",

        "filename":
            safe_filename,

        "file_type":
            extension,

        "session_id":
            session_id,

        "chunks":
            len(chunks),

        "paragraph_chunks":
            paragraph_count,

        "table_chunks":
            table_count,
    }
