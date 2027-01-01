"""Shared HTTP helpers for polite scientific API access."""

import os


def ncbi_polite_params() -> dict[str, str]:
    """Return NCBI E-utilities identification parameters recommended by NCBI policy."""
    params: dict[str, str] = {
        "tool": os.getenv("BIOREVERSE_NCBI_TOOL", "BioReverseAI"),
    }
    email = os.getenv("BIOREVERSE_NCBI_EMAIL", "").strip()
    if email:
        params["email"] = email
    return params
