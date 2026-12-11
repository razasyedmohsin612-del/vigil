"""Local-embedding Retrieval-Augmented Generation (RAG) over knowledge docs and operational data."""
from __future__ import annotations

import hashlib
import io
import re
from pathlib import Path

import numpy as np
from pypdf import PdfReader
from sklearn.feature_extraction.text import HashingVectorizer
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Alert, ContainmentAction, Incident, IncidentAlert, InvestigationNote, KnowledgeChunk, KnowledgeDocument

_VECTORIZER = HashingVectorizer(
    n_features=256,
    alternate_sign=False,
    norm="l2",
    ngram_range=(1, 2),
)

_INJECTION_PATTERNS = re.compile(
    r"(?i)(ignore\s+(all\s+)?previous\s+instructions|disregard\s+system|you\s+are\s+now|"
    r"<\s*\|\s*im_start\s*\|\s*>|<\s*\|\s*system\s*\|\s*>|^\s*system\s*:)",
    re.MULTILINE,
)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf"}


def sanitize_filename(raw_name: str) -> str:
    base = Path(raw_name or "document.txt").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:200] or "document.txt"


def sanitize_untrusted_text(text: str) -> str:
    """Neutralize prompt-injection directives inside retrieved documents or user notes."""
    return _INJECTION_PATTERNS.sub("[filtered-instruction]", text).strip()


def embed_text(text: str) -> list[float]:
    vec = _VECTORIZER.transform([text]).toarray()[0]
    return [float(round(x, 6)) for x in vec]


def _cosine(a: list[float], b: list[float]) -> float:
    va = np.asarray(a, dtype=np.float32)
    vb = np.asarray(b, dtype=np.float32)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def chunk_text(text: str, *, chunk_size: int = 700, overlap: int = 100) -> list[str]:
    clean = " ".join(text.split())
    if not clean:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + chunk_size)
        chunks.append(clean[start:end])
        if end == len(clean):
            break
        start = max(0, end - overlap)
    return chunks


def extract_pages(filename: str, raw_bytes: bytes) -> list[tuple[int | None, str]]:
    """Extract (page_number, text) pairs from TXT/MD or PDF bytes."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Uploaded file exceeds 5 MB limit")

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages: list[tuple[int | None, str]] = []
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append((idx, txt))
        return pages

    decoded = raw_bytes.decode("utf-8", errors="replace").strip()
    return [(None, decoded)] if decoded else []


def ingest_document(
    db: Session,
    *,
    organization_id: int,
    title: str,
    filename: str,
    content_type: str,
    category: str,
    raw_bytes: bytes,
    uploaded_by: str,
) -> KnowledgeDocument:
    safe_name = sanitize_filename(filename)
    pages = extract_pages(safe_name, raw_bytes)
    if not pages:
        raise ValueError("Document contains no extractable text")

    doc = KnowledgeDocument(
        organization_id=organization_id,
        title=title.strip()[:200],
        filename=safe_name,
        content_type=content_type[:64],
        category=category.strip()[:64] or "policy",
        sha256=hashlib.sha256(raw_bytes).hexdigest(),
        chunk_count=0,
        uploaded_by=uploaded_by,
    )
    db.add(doc)
    db.flush()

    idx = 0
    for page_no, page_text in pages:
        for ch in chunk_text(page_text):
            db.add(
                KnowledgeChunk(
                    document_id=doc.id,
                    chunk_index=idx,
                    page_number=page_no,
                    content=ch,
                    embedding=embed_text(ch),
                )
            )
            idx += 1

    doc.chunk_count = idx
    db.commit()
    db.refresh(doc)
    return doc


def reindex_document(db: Session, doc: KnowledgeDocument) -> int:
    """Recompute local embeddings for an existing document's chunks."""
    chunks = db.scalars(
        select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id).order_by(KnowledgeChunk.chunk_index)
    ).all()
    for ch in chunks:
        ch.embedding = embed_text(ch.content)
    doc.chunk_count = len(chunks)
    db.commit()
    return len(chunks)


def delete_document(db: Session, doc: KnowledgeDocument) -> None:
    db.execute(delete(KnowledgeChunk).where(KnowledgeChunk.document_id == doc.id))
    db.delete(doc)
    db.commit()


def retrieve_knowledge(db: Session, query: str, *, top_k: int = 4) -> list[dict]:
    """Retrieve top-k matching knowledge chunks with source attribution."""
    q_vec = embed_text(query)
    rows = db.execute(
        select(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
    ).all()

    scored: list[tuple[float, KnowledgeChunk, KnowledgeDocument]] = []
    for chunk, doc in rows:
        score = _cosine(q_vec, chunk.embedding)
        if score > 0.0:
            scored.append((score, chunk, doc))

    scored.sort(key=lambda item: item[0], reverse=True)
    out = []
    for score, chunk, doc in scored[:top_k]:
        out.append({
            "source_type": "knowledge_doc",
            "ref_id": f"doc:{doc.id}#chunk:{chunk.chunk_index}",
            "title": doc.title,
            "filename": doc.filename,
            "page_number": chunk.page_number,
            "score": round(score, 4),
            "excerpt": sanitize_untrusted_text(chunk.content[:500]),
        })
    return out


def retrieve_operational_context(
    db: Session,
    *,
    user_role: str,
    incident_id: int | None = None,
    query: str = "",
    top_k: int = 5,
) -> list[dict]:
    """Retrieve authorized VIGIL operational evidence (never accessible to employees)."""
    if user_role not in {"security_analyst", "administrator"}:
        raise PermissionError("Operational RAG retrieval is restricted to security analysts and administrators")

    refs: list[dict] = []
    if incident_id is not None:
        inc = db.get(Incident, incident_id)
        if inc is not None:
            refs.append({
                "source_type": "incident",
                "ref_id": inc.incident_key,
                "title": inc.title,
                "score": 1.0,
                "excerpt": (
                    f"Incident {inc.incident_key} | status={inc.status} | severity={inc.severity} | "
                    f"category={inc.category} | source={inc.detection_source} | subject={inc.subject_key or 'N/A'} | "
                    f"device={inc.device_key or 'N/A'} | {sanitize_untrusted_text(inc.description)}"
                ),
            })
            links = db.execute(
                select(IncidentAlert, Alert)
                .join(Alert, IncidentAlert.alert_id == Alert.id)
                .where(IncidentAlert.incident_id == inc.id, IncidentAlert.link_status != "dismissed")
            ).all()
            for link, alert in links[:top_k]:
                msgs = "; ".join(str(r.get("message", "")) for r in (alert.reasons or []))
                refs.append({
                    "source_type": "alert",
                    "ref_id": f"alert:{alert.id}",
                    "title": f"Alert #{alert.id} ({alert.severity}, score={alert.risk_score})",
                    "score": link.confidence,
                    "excerpt": (
                        f"Subject={alert.user_id} | day={alert.day.isoformat()} | status={alert.status} | "
                        f"correlation={link.correlation_reason} | reasons={sanitize_untrusted_text(msgs)}"
                    ),
                })

            notes = db.scalars(
                select(InvestigationNote)
                .where(InvestigationNote.incident_id == inc.id)
                .order_by(InvestigationNote.created_at.desc())
                .limit(top_k)
            ).all()
            for n in notes:
                refs.append({
                    "source_type": "investigation_note",
                    "ref_id": f"note:{n.id}",
                    "title": f"{n.note_type} by {n.author}",
                    "score": 0.9,
                    "excerpt": sanitize_untrusted_text(n.content[:400]),
                })

            containments = db.scalars(
                select(ContainmentAction)
                .where(ContainmentAction.incident_id == inc.id)
                .order_by(ContainmentAction.created_at.desc())
                .limit(top_k)
            ).all()
            for c in containments:
                refs.append({
                    "source_type": "containment",
                    "ref_id": f"containment:{c.id}",
                    "title": f"{c.action_type} ({c.status})",
                    "score": 0.9,
                    "excerpt": f"requested_by={c.requested_by}, decided_by={c.decided_by or 'pending'}, notes={sanitize_untrusted_text(c.notes)}",
                })
        return refs

    # General operational query: retrieve top alerts by cosine match
    q_vec = embed_text(query) if query else None
    alerts = db.scalars(select(Alert).order_by(Alert.risk_score.desc()).limit(20)).all()
    scored_alerts: list[tuple[float, Alert]] = []
    for a in alerts:
        text = f"{a.user_id} {a.department} {a.severity} " + " ".join(str(r.get("message", "")) for r in (a.reasons or []))
        sc = _cosine(q_vec, embed_text(text)) if q_vec is not None else 0.5
        scored_alerts.append((sc, a))
    scored_alerts.sort(key=lambda x: x[0], reverse=True)
    for sc, a in scored_alerts[:top_k]:
        msgs = "; ".join(str(r.get("message", "")) for r in (a.reasons or []))
        refs.append({
            "source_type": "alert",
            "ref_id": f"alert:{a.id}",
            "title": f"Alert #{a.id} ({a.severity}, score={a.risk_score})",
            "score": round(sc, 4),
            "excerpt": f"Subject={a.user_id} | day={a.day.isoformat()} | status={a.status} | {sanitize_untrusted_text(msgs)}",
        })
    return refs
