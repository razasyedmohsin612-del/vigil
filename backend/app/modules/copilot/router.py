"""AI Security Copilot HTTP routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import OPENAI_API_KEY, OPENAI_MAX_OUTPUT_TOKENS, OPENAI_MODEL
from app.core.database import get_db
from app.core.security import require_roles
from app.models import AIInvestigation, Incident, User
from app.modules.copilot.service import run_copilot_analysis

router = APIRouter(prefix="/api/copilot", tags=["copilot"])


class CopilotAskIn(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)


@router.get("/status")
def copilot_status(_: User = Depends(require_roles("security_analyst", "administrator"))) -> dict:
    return {
        "configured": bool(OPENAI_API_KEY),
        "model": OPENAI_MODEL,
        "max_output_tokens": OPENAI_MAX_OUTPUT_TOKENS,
    }


@router.post("/ask")
def ask_copilot(
    body: CopilotAskIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    return run_copilot_analysis(
        db,
        analyst_email=user.email,
        user_role=user.role,
        prompt=body.prompt,
        incident_id=None,
    )


@router.post("/incidents/{incident_id}/analyze")
def analyze_incident(
    incident_id: int,
    body: CopilotAskIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    if db.get(Incident, incident_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Incident not found")
    return run_copilot_analysis(
        db,
        analyst_email=user.email,
        user_role=user.role,
        prompt=body.prompt,
        incident_id=incident_id,
    )


@router.get("/incidents/{incident_id}/history")
def incident_copilot_history(
    incident_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> list[dict]:
    rows = db.scalars(
        select(AIInvestigation)
        .where(AIInvestigation.incident_id == incident_id)
        .order_by(AIInvestigation.id.desc())
        .limit(20)
    ).all()
    return [
        {
            "id": r.id,
            "analyst_email": r.analyst_email,
            "prompt": r.prompt,
            "model_used": r.model_used,
            "status": r.status,
            "analysis": r.response_json,
            "evidence_refs": r.evidence_refs,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
