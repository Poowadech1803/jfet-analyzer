"""N-channel JFET self-bias DC operating-point solver.

Circuit (self-bias):
    VG ~ 0 V (gate through RG, IG ~ 0)
    VS = ID * RS
    VGS = VG - VS = -ID * RS
    VD = VDD - ID * RD
    VDS = VD - VS = VDD - ID * (RD + RS)

Units convention:
- current: mA
- voltage: V
- resistance: kOhm
(mA * kOhm = V)

The Q-point is found by solving:
    f(ID) = ID - IDSS * (1 - (-ID*RS)/VP)^2 = 0
for the physically valid root with VP <= VGS <= 0.
Saturation-model check (N-channel JFET): VDS >= VGS - VP.
"""

from __future__ import annotations

from dataclasses import dataclass

from .jfet_model import shockley_id_ma, validate_jfet_params


@dataclass
class BiasResult:
    valid: bool
    status: str
    idq_ma: float | None = None
    vgsq_v: float | None = None
    vdsq_v: float | None = None
    vs_v: float | None = None
    vd_v: float | None = None
    message: str = ""


def _f(id_ma: float, idss_ma: float, vp_v: float, rs_kohm: float) -> float:
    """Equation to root-find: ID - Shockley(ID via VGS)."""
    vgs_v = -id_ma * rs_kohm
    return id_ma - shockley_id_ma(vgs_v, idss_ma, vp_v)


def solve_self_bias(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
    tol_ma: float = 1e-6,
    max_iter: int = 200,
) -> BiasResult:
    """Solve self-bias Q-point for an N-channel JFET.

    Returns BiasResult with status:
    - "OK"                   : valid Q-point in saturation model range
    - "WARNING_NOT_SAT"      : root found but VDS < VGS - VP (model not applicable)
    - "INVALID_PARAM"        : bad input
    - "NO_PHYSICAL_ROOT"     : no root in physical range
    """
    # Input validation
    params = validate_jfet_params(idss_ma, vp_v)
    if not params.ok:
        return BiasResult(False, "INVALID_PARAM", message=params.message)
    if vdd_v <= 0:
        return BiasResult(False, "INVALID_PARAM", message=f"VDD must be > 0 V (got {vdd_v}).")
    if rd_kohm < 0 or rs_kohm <= 0:
        return BiasResult(
            False,
            "INVALID_PARAM",
            message=f"RD must be >= 0 kOhm and RS must be > 0 kOhm (got RD={rd_kohm}, RS={rs_kohm}).",
        )

    # Physical range for self-bias: VGS = -ID*RS must be within [VP, 0]
    # => ID in [0, -VP/RS]
    id_min = 0.0
    id_max = min(idss_ma, (-vp_v) / rs_kohm)  # also cannot exceed IDSS
    if id_max <= 0:
        return BiasResult(False, "NO_PHYSICAL_ROOT", message="No physical current range available.")

    f_min = _f(id_min, idss_ma, vp_v, rs_kohm)
    f_max = _f(id_max, idss_ma, vp_v, rs_kohm)

    # Check endpoints / root existence
    root: float | None = None
    if abs(f_min) <= tol_ma:
        root = id_min
    elif abs(f_max) <= tol_ma:
        root = id_max
    elif f_min * f_max > 0:
        # No sign change in the physical range.
        # This can happen for some parameter sets; report clearly.
        return BiasResult(
            False,
            "NO_PHYSICAL_ROOT",
            message=(
                "No sign change found for ID in the physical range "
                f"[{id_min:.6g}, {id_max:.6g}] mA. "
                "Check parameters (IDSS, VP, RS)."
            ),
        )
    else:
        # Bisection
        lo, hi = id_min, id_max
        for _ in range(max_iter):
            mid = (lo + hi) / 2.0
            f_mid = _f(mid, idss_ma, vp_v, rs_kohm)
            if abs(f_mid) <= tol_ma or (hi - lo) / 2.0 <= tol_ma:
                root = mid
                break
            if f_min * f_mid < 0:
                hi = mid
                f_max = f_mid
            else:
                lo = mid
                f_min = f_mid
        if root is None:
            root = (lo + hi) / 2.0

    # Compute operating point
    idq = root
    vgsq = -idq * rs_kohm
    vs = idq * rs_kohm
    vd = vdd_v - idq * rd_kohm
    vdsq = vdd_v - idq * (rd_kohm + rs_kohm)

    # Physical range checks
    if not (vp_v <= vgsq <= 0.0 + 1e-9):
        return BiasResult(
            False,
            "NO_PHYSICAL_ROOT",
            idq_ma=idq,
            vgsq_v=vgsq,
            vdsq_v=vdsq,
            vs_v=vs,
            vd_v=vd,
            message=f"Computed root gives VGSQ={vgsq:.6g} V outside [VP, 0].",
        )

    # Saturation (pinch-off) condition for N-channel JFET: VDS >= VGS - VP
    vds_min = vgsq - vp_v
    if vdsq < vds_min - 1e-9:
        return BiasResult(
            False,
            "WARNING_NOT_SAT",
            idq_ma=idq,
            vgsq_v=vgsq,
            vdsq_v=vdsq,
            vs_v=vs,
            vd_v=vd,
            message=(
                "WARNING: VDSQ is below the saturation-model requirement "
                f"(VDSQ={vdsq:.6g} V < VGSQ-VP={vds_min:.6g} V). "
                "Shockley/saturation assumption may not apply; result is not a reliable Q-point."
            ),
        )

    return BiasResult(
        True,
        "OK",
        idq_ma=idq,
        vgsq_v=vgsq,
        vdsq_v=vdsq,
        vs_v=vs,
        vd_v=vd,
        message="Q-point is within the Shockley self-bias model assumptions.",
    )
