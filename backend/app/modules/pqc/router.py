"""Post-Quantum Cryptography (ML-KEM-768 & ML-DSA-65) demonstration routes."""
from __future__ import annotations

import datetime as dt
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models import AuditLog, PQCKey, PQCOperation, User
from app.modules.pqc.service import (
    PQC_DEMO_NOTICE,
    demonstrate_kem,
    generate_keypair,
    sign_message,
    verify_signature,
)

router = APIRouter(prefix="/api/pqc", tags=["pqc"])


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _key_out(k: PQCKey) -> dict:
    # Never expose private_key_b64 in any API response.
    return {
        "id": k.id,
        "algorithm": k.algorithm,
        "label": k.label,
        "fingerprint": k.fingerprint,
        "public_key_b64": k.public_key_b64,
        "created_by": k.created_by,
        "created_at": k.created_at.isoformat(),
    }


class KeyGenIn(BaseModel):
    algorithm: Literal["ML-KEM-768", "ML-DSA-65"]
    label: str = Field(min_length=2, max_length=120)


class KemDemoIn(BaseModel):
    key_id: int


class DsaSignIn(BaseModel):
    key_id: int
    message: str = Field(min_length=1, max_length=4000)


class DsaVerifyIn(BaseModel):
    key_id: int
    message: str = Field(min_length=1, max_length=4000)
    signature_b64: str = Field(min_length=10, max_length=16000)


@router.get("/status")
def pqc_status(_: User = Depends(require_roles("security_analyst", "administrator"))) -> dict:
    return {
        "algorithms": ["ML-KEM-768", "ML-DSA-65"],
        "is_demonstration": True,
        "notice": PQC_DEMO_NOTICE,
    }


@router.get("/keys")
def list_keys(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> list[dict]:
    keys = db.scalars(select(PQCKey).order_by(PQCKey.id.desc())).all()
    return [_key_out(k) for k in keys]


@router.post("/keys/generate", status_code=status.HTTP_201_CREATED)
def create_pqc_key(
    body: KeyGenIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("administrator", "security_analyst")),
) -> dict:
    pk_b64, sk_b64, fp = generate_keypair(body.algorithm)
    k = PQCKey(
        organization_id=user.organization_id,
        algorithm=body.algorithm,
        label=body.label.strip(),
        public_key_b64=pk_b64,
        private_key_b64=sk_b64,
        fingerprint=fp,
        created_by=user.email,
    )
    db.add(k)
    db.flush()
    db.add(
        PQCOperation(
            key_id=k.id,
            algorithm=k.algorithm,
            operation="keygen",
            status="success",
            summary=f"Generated {k.algorithm} keypair (fp={fp[:16]}...)",
            actor=user.email,
        )
    )
    db.add(AuditLog(at=_utc_now(), actor=user.email, action="pqc_keygen", target=f"pqc:{k.id}", detail=k.algorithm))
    db.commit()
    return {**_key_out(k), "is_demonstration": True, "notice": PQC_DEMO_NOTICE}


@router.post("/kem/demonstrate")
def kem_demo(
    body: KemDemoIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    k = db.get(PQCKey, body.key_id)
    if k is None or k.algorithm != "ML-KEM-768":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ML-KEM-768 key not found")

    result = demonstrate_kem(k.public_key_b64, k.private_key_b64)
    db.add(
        PQCOperation(
            key_id=k.id,
            algorithm=k.algorithm,
            operation="kem_encaps_decaps",
            status="success" if result["shared_secret_match"] else "failed",
            summary=f"shared_secret_match={result['shared_secret_match']}, ct={result['ciphertext_bytes']}B",
            actor=user.email,
        )
    )
    db.add(AuditLog(at=_utc_now(), actor=user.email, action="pqc_kem_demo", target=f"pqc:{k.id}", detail="ML-KEM-768"))
    db.commit()
    return result


@router.post("/dsa/sign")
def dsa_sign(
    body: DsaSignIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    k = db.get(PQCKey, body.key_id)
    if k is None or k.algorithm != "ML-DSA-65":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ML-DSA-65 key not found")

    sig_b64 = sign_message(k.private_key_b64, body.message)
    db.add(
        PQCOperation(
            key_id=k.id,
            algorithm=k.algorithm,
            operation="dsa_sign",
            status="success",
            summary=f"Signed message ({len(body.message)} chars)",
            actor=user.email,
        )
    )
    db.add(AuditLog(at=_utc_now(), actor=user.email, action="pqc_dsa_sign", target=f"pqc:{k.id}", detail="ML-DSA-65"))
    db.commit()
    return {
        "key_id": k.id,
        "algorithm": "ML-DSA-65",
        "signature_b64": sig_b64,
        "is_demonstration": True,
        "notice": PQC_DEMO_NOTICE,
    }


@router.post("/dsa/verify")
def dsa_verify(
    body: DsaVerifyIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("security_analyst", "administrator")),
) -> dict:
    k = db.get(PQCKey, body.key_id)
    if k is None or k.algorithm != "ML-DSA-65":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ML-DSA-65 key not found")

    valid = verify_signature(k.public_key_b64, body.message, body.signature_b64)
    db.add(
        PQCOperation(
            key_id=k.id,
            algorithm=k.algorithm,
            operation="dsa_verify",
            status="valid" if valid else "invalid",
            summary=f"Signature valid={valid}",
            actor=user.email,
        )
    )
    db.commit()
    return {
        "key_id": k.id,
        "algorithm": "ML-DSA-65",
        "valid": valid,
        "is_demonstration": True,
        "notice": PQC_DEMO_NOTICE,
    }


@router.get("/operations")
def list_operations(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("security_analyst", "administrator")),
) -> list[dict]:
    ops = db.scalars(select(PQCOperation).order_by(PQCOperation.id.desc()).limit(50)).all()
    return [
        {
            "id": o.id,
            "key_id": o.key_id,
            "algorithm": o.algorithm,
            "operation": o.operation,
            "status": o.status,
            "summary": o.summary,
            "actor": o.actor,
            "created_at": o.created_at.isoformat(),
        }
        for o in ops
    ]
