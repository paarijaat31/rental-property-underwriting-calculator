"""Independent calculation engine for the rental underwriting workbook."""

from typing import Any

__all__ = ["UnderwritingResult", "load_case", "run_underwriting"]


def __getattr__(name: str) -> Any:
    """Lazy public imports keep ``python -m src.underwriting`` warning-free."""
    if name == "load_case":
        from .data_loader import load_case

        return load_case
    if name in {"UnderwritingResult", "run_underwriting"}:
        from .underwriting import UnderwritingResult, run_underwriting

        return {"UnderwritingResult": UnderwritingResult, "run_underwriting": run_underwriting}[name]
    raise AttributeError(name)
