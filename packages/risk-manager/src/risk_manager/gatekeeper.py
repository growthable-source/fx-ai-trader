"""The single public entry point of the risk-manager package.

Lives here so that downstream packages can import the function without
pulling in the full validation engine until it exists.
"""
from __future__ import annotations

from common import Decision, RiskCheck, get_logger

log = get_logger(__name__)


def validate_and_execute(decision: Decision) -> RiskCheck:
    """Validate a Decision and, if it passes, execute it via the executor.

    Real implementation lands in M6. Until then, this stub raises so any
    accidental wiring of the pipeline before risk checks exist will fail
    loudly rather than silently route trades.
    """
    log.error(
        "risk_manager.validate_and_execute called but not yet implemented",
        decision=decision.model_dump(mode="json"),
    )
    raise NotImplementedError(
        "risk_manager.validate_and_execute is the M6 milestone. "
        "Refusing to forward decisions to the broker until risk logic exists."
    )
