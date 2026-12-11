"""Knowledge base (RAG) document upload, retrieval, re-indexing, and deletion routes."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import AuditLog, KnowledgeDocument, User
from app.modules.knowledge.rag import (
    delete_document,
    ingest_document,
    reindex_document,
    retrieve_knowledge,
    retrieve_operational_context,
)

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _doc_out(d: KnowledgeDocument) -> dict:
    return {
        "id": d.id,
        "title": d.title,
        "filename": d.filename,
        "content_type": d.content_type,
        "category": d.category,
        "sha256": d.sha256,
        "chunk_count": d.chunk_count,
        "uploaded_by": d.uploaded_by,
        "created_at": d.created_at.isoformat(),
    }


@router.get("/documents")
def list_documents(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> list[dict]:
    docs = db.scalars(select(KnowledgeDocument).order_by(KnowledgeDocument.id.desc())).all()
    return [_doc_out(d) for d in docs]


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(
    title: str = Form(..., min_length=2, max_length=200),
    category: str = Form("policy", max_length=64),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    raw = await file.read()
    try:
        doc = ingest_document(
            db,
            organization_id=user.organization_id,
            title=title,
            filename=file.filename or "document.txt",
            content_type=file.content_type or "text/plain",
            category=category,
            raw_bytes=raw,
            uploaded_by=user.email,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc

    db.add(
        AuditLog(
            at=_utc_now(),
            actor=user.email,
            action="knowledge_doc_uploaded",
            target=f"doc:{doc.id}",
            detail=f"{doc.filename} ({doc.chunk_count} chunks)",
        )
    )
    db.commit()
    return _doc_out(doc)


@router.post("/documents/{doc_id}/reindex")
def reindex(
    doc_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "security_analyst")),
) -> dict:
    doc = db.get(KnowledgeDocument, doc_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    count = reindex_document(db, doc)
    db.add(AuditLog(at=_utc_now(), actor=user.email, action="knowledge_doc_reindexed", target=f"doc:{doc.id}", detail=f"chunks={count}"))
    db.commit()
    return {"ok": True, "id": doc.id, "chunk_count": count}


@router.delete("/documents/{doc_id}")
def remove_document(
    doc_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "security_analyst")),
) -> dict:
    doc = db.get(KnowledgeDocument, doc_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    fname = doc.filename
    delete_document(db, doc)
    db.add(AuditLog(at=_utc_now(), actor=user.email, action="knowledge_doc_deleted", target=f"doc:{doc_id}", detail=fname))
    db.commit()
    return {"ok": True, "id": doc_id}


@router.get("/search")
def search_rag(
    q: str = Query(..., min_length=2, max_length=500),
    include_operational: bool = True,
    top_k: int = Query(5, ge=1, le=10),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    knowledge_hits = retrieve_knowledge(db, q, top_k=top_k)
    operational_hits = retrieve_operational_context(db, user_role=user.role, query=q, top_k=top_k) if include_operational else []
    return {"query": q, "knowledge": knowledge_hits, "operational": operational_hits}
