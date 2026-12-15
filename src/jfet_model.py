"""JFET transfer characteristic model (N-channel, Shockley equation).

Units convention (used consistently across the project):
- current: mA
- voltage: V
- resistance: kOhm
Because mA * kOhm = V, Ohm's-law products are numerically consistent.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ValidationResult:
    ok: bool
    message: str = ""


def validate_jfet_params(idss_ma: float, vp_v: float) -> ValidationResult:
    """Validate basic N-channel JFET parameters."""
    if idss_ma <= 0:
        return ValidationResult(False, f"IDSS must be > 0 mA (got {idss_ma}).")
    if vp_v >= 0:
        return ValidationResult(
            False,
            f"VP must be negative for an N-channel JFET in this lab convention (got {vp_v} V).",
        )
    return ValidationResult(True, "OK")


def validate_vgs(vgs_v: float, vp_v: float) -> ValidationResult:
    """Validate VGS against the model range used in this lab."""
    if vgs_v > 0:
        return ValidationResult(
            False,
            f"VGS={vgs_v} V is outside this lab scope (VGS > 0 would forward-bias the gate junction).",
        )
    # VGS <= VP is cutoff (allowed as an input case; current becomes ~0), not an invalid parameter.
    if vp_v >= 0:
        return ValidationResult(False, "VP must be negative.")
    return ValidationResult(True, "OK")


def shockley_id_ma(vgs_v: float, idss_ma: float, vp_v: float) -> float:
    """Return drain current ID in mA using Shockley equation.

    Model:
        ID = IDSS * (1 - VGS/VP)^2, valid for VP <= VGS <= 0
        ID = 0,                        for VGS <= VP (cutoff)
    Assumes the device is in pinch-off/saturation region where Shockley applies.
    """
    params = validate_jfet_params(idss_ma, vp_v)
    if not params.ok:
        raise ValueError(params.message)
    vgs_check = validate_vgs(vgs_v, vp_v)
    if not vgs_check.ok:
        raise ValueError(vgs_check.message)

    if vgs_v <= vp_v:
        return 0.0
    # VP <= VGS <= 0
    id_ma = idss_ma * (1.0 - (vgs_v / vp_v)) ** 2
    # numerical guard
    if id_ma < 0:
        return 0.0
    return id_ma


def transfer_curve(
    idss_ma: float,
    vp_v: float,
    vgs_start_v: float | None = None,
    vgs_end_v: float = 0.0,
    step_v: float = 0.1,
) -> list[dict[str, float]]:
    """Generate transfer-curve data points as a list of dicts.

    Each point contains: {"vgs_v": ..., "id_ma": ...}
    Default sweep is from VP to 0 V.
    """
    params = validate_jfet_params(idss_ma, vp_v)
    if not params.ok:
        raise ValueError(params.message)
    if step_v <= 0:
        raise ValueError("step_v must be > 0.")

    start = vp_v if vgs_start_v is None else vgs_start_v
    end = vgs_end_v
    if start > end:
        raise ValueError("vgs_start_v must be <= vgs_end_v.")

    points: list[dict[str, float]] = []
    # Use an index-based loop to avoid floating-point drift.
    n_steps = int(round((end - start) / step_v))
    for i in range(n_steps + 1):
        vgs = start + i * step_v
        # clamp small float noise
        if vgs > end:
            vgs = end
        vgs = round(vgs, 10)
        id_ma = shockley_id_ma(vgs, idss_ma, vp_v)
        points.append({"vgs_v": vgs, "id_ma": id_ma})

    # ensure endpoint included
    if not points or points[-1]["vgs_v"] < end:
        points.append({"vgs_v": end, "id_ma": shockley_id_ma(end, idss_ma, vp_v)})
    return points
