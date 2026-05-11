"""risk-manager — gatekeeper between strategy decisions and the broker.

This package exposes a single public function, `validate_and_execute()`,
which is the ONLY supported path from a `Decision` to an order on the
broker. Calls to the executor's `_place_order()` from anywhere else are
considered a bug.

Implementation lands in M6.
"""
from risk_manager.gatekeeper import validate_and_execute

__all__ = ["validate_and_execute"]
