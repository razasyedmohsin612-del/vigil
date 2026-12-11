"""Post-Quantum Cryptography (PQC) demonstration service.

Uses verified NIST-standardized implementations:
- ML-KEM-768 (FIPS 203) via `kyber_py.ml_kem.ML_KEM_768`
- ML-DSA-65 (FIPS 204) via `dilithium_py.ml_dsa.ML_DSA_65`

Note: Clearly labeled as a PQC demonstration module, not a certified
production cryptographic system. Private keys are never returned by APIs.
"""
from __future__ import annotations

import base64
import hashlib

from dilithium_py.ml_dsa import ML_DSA_65
from kyber_py.ml_kem import ML_KEM_768

PQC_DEMO_NOTICE = (
    "PQC demonstration using ML-KEM-768 (FIPS 203) and ML-DSA-65 (FIPS 204); "
    "not a certified production cryptographic system."
)


def generate_keypair(algorithm: str) -> tuple[str, str, str]:
    """Generate (public_key_b64, private_key_b64, sha256_fingerprint)."""
    if algorithm == "ML-KEM-768":
        pk, sk = ML_KEM_768.keygen()
    elif algorithm == "ML-DSA-65":
        pk, sk = ML_DSA_65.keygen()
    else:
        raise ValueError(f"Unsupported PQC algorithm: {algorithm}")

    fp = hashlib.sha256(pk).hexdigest()
    return (
        base64.b64encode(pk).decode("ascii"),
        base64.b64encode(sk).decode("ascii"),
        fp,
    )


def demonstrate_kem(public_key_b64: str, private_key_b64: str) -> dict:
    """Perform ML-KEM-768 encapsulation and decapsulation and verify shared-secret match."""
    ek = base64.b64decode(public_key_b64.encode("ascii"))
    dk = base64.b64decode(private_key_b64.encode("ascii"))
    shared_enc, ciphertext = ML_KEM_768.encaps(ek)
    shared_dec = ML_KEM_768.decaps(dk, ciphertext)
    return {
        "algorithm": "ML-KEM-768",
        "encapsulation_key_bytes": len(ek),
        "ciphertext_bytes": len(ciphertext),
        "shared_secret_bytes": len(shared_enc),
        "shared_secret_match": shared_enc == shared_dec,
        "shared_secret_sha256": hashlib.sha256(shared_enc).hexdigest(),
        "is_demonstration": True,
        "notice": PQC_DEMO_NOTICE,
    }


def sign_message(private_key_b64: str, message: str) -> str:
    """Sign a UTF-8 message with ML-DSA-65 and return base64 signature."""
    sk = base64.b64decode(private_key_b64.encode("ascii"))
    sig = ML_DSA_65.sign(sk, message.encode("utf-8"))
    return base64.b64encode(sig).decode("ascii")


def verify_signature(public_key_b64: str, message: str, signature_b64: str) -> bool:
    """Verify an ML-DSA-65 base64 signature against a UTF-8 message."""
    pk = base64.b64decode(public_key_b64.encode("ascii"))
    sig = base64.b64decode(signature_b64.encode("ascii"))
    return bool(ML_DSA_65.verify(pk, message.encode("utf-8"), sig))
