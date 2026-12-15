"""CLI entry point for JFET Analyzer (Lab 05).

Examples:
  python main.py transfer --idss 8 --vp -4
  python main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
  python main.py demo
"""

from __future__ import annotations

import argparse
import os
import sys

# Make src importable when running from project root.
if getattr(sys, "frozen", False):
    # Running as PyInstaller exe
    PROJECT_ROOT = os.path.dirname(os.path.abspath(sys.executable))
else:
    PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.jfet_model import transfer_curve, validate_jfet_params
from src.self_bias import solve_self_bias


def cmd_transfer(args: argparse.Namespace) -> int:
    params = validate_jfet_params(args.idss, args.vp)
    if not params.ok:
        print(f"ERROR: {params.message}")
        return 1

    points = transfer_curve(args.idss, args.vp, step_v=args.step)
    print("=== JFET Transfer Characteristic (N-channel, Shockley) ===")
    print(f"Input: IDSS = {args.idss} mA, VP = {args.vp} V")
    print("Model: ID = IDSS * (1 - VGS/VP)^2 for VP <= VGS <= 0; ID=0 for VGS <= VP")
    print()
    print(f"{'VGS (V)':>10} {'ID (mA)':>12}")
    print("-" * 24)
    for p in points:
        print(f"{p['vgs_v']:>10.2f} {p['id_ma']:>12.4f}")

    # Plot
    try:
        import matplotlib
        import matplotlib.pyplot as plt

        vgs = [p["vgs_v"] for p in points]
        ids = [p["id_ma"] for p in points]
        plt.figure(figsize=(7, 4.5))
        plt.plot(vgs, ids, marker="o", linewidth=1.8, markersize=3.5, color="#0b6b63", label="Shockley curve")

        # Optional: mark Q-point on the transfer curve when bias params are provided.
        q_result = None
        vdd = getattr(args, "vdd", None)
        rd = getattr(args, "rd", None)
        rs = getattr(args, "rs", None)
        if vdd is not None and rd is not None and rs is not None:
            q_result = solve_self_bias(vdd, rd, rs, args.idss, args.vp)
            if q_result.idq_ma is not None and q_result.vgsq_v is not None:
                q_vgs = q_result.vgsq_v
                q_id = q_result.idq_ma
                # guide lines through Q-point
                plt.plot([q_vgs, q_vgs], [0, q_id], linestyle="--", color="#888888", linewidth=1)
                plt.plot([min(vgs), q_vgs], [q_id, q_id], linestyle="--", color="#888888", linewidth=1)
                plt.scatter([q_vgs], [q_id], color="#c0392b", s=70, zorder=5, label="Q-point")
                plt.annotate(
                    f"Q ({q_vgs:.2f} V, {q_id:.2f} mA)\n{q_result.status}",
                    xy=(q_vgs, q_id),
                    xytext=(10, -25),
                    textcoords="offset points",
                    fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", alpha=0.8),
                    arrowprops=dict(arrowstyle="->", color="#555"),
                )
                print()
                print("Q-point (for plot):")
                print(f"  IDQ  = {q_result.idq_ma:.6f} mA")
                print(f"  VGSQ = {q_result.vgsq_v:.6f} V")
                print(f"  VDSQ = {q_result.vdsq_v:.6f} V")
                print(f"  Status: {q_result.status}")
                print(f"  {q_result.message}")

        plt.title(f"N-channel JFET Transfer Curve (IDSS={args.idss} mA, VP={args.vp} V)")
        plt.xlabel("VGS (V)")
        plt.ylabel("ID (mA)")
        plt.grid(True, alpha=0.3)
        plt.xlim(min(vgs), max(vgs))
        plt.ylim(bottom=0)
        if q_result is not None:
            plt.legend()
        plt.tight_layout()

        out_dir = os.path.join(PROJECT_ROOT, "outputs")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "transfer_curve.png")
        plt.savefig(out_path, dpi=150)
        print()
        print(f"Plot saved to: {out_path}")

        # Always open the saved graph on screen (works on Windows).
        print("Opening graph...")
        opened = False
        # Method 1: PowerShell Start-Process (reliable on Windows)
        try:
            import subprocess
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command", f'Start-Process -FilePath "{out_path}"'],
                capture_output=True,
                text=True,
            )
            if r.returncode == 0:
                opened = True
        except Exception:
            pass
        # Method 2: os.startfile
        if not opened:
            try:
                os.startfile(out_path)  # type: ignore[attr-defined]
                opened = True
            except Exception:
                pass
        # Method 3: explorer
        if not opened:
            try:
                import subprocess
                subprocess.Popen(["explorer", out_path])
                opened = True
            except Exception:
                pass
        if not opened:
            backend = matplotlib.get_backend().lower()
            if "agg" not in backend:
                plt.show()
            else:
                print(f"Could not open graph window automatically. Open this file manually: {out_path}")
    except Exception as e:
        print()
        print(f"WARNING: Could not generate plot ({e}).")
        print("Install matplotlib with: python -m pip install matplotlib")
    return 0


def cmd_bias(args: argparse.Namespace) -> int:
    print("=== JFET Self-Bias Q-Point (N-channel) ===")
    print(
        "Input: "
        f"VDD={args.vdd} V, RD={args.rd} kOhm, RS={args.rs} kOhm, "
        f"IDSS={args.idss} mA, VP={args.vp} V"
    )
    print("Equations: VGS = -ID*RS, VS=ID*RS, VD=VDD-ID*RD, VDS=VDD-ID*(RD+RS)")
    print("Saturation check: VDS >= VGS - VP")
    print()

    result = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)

    if result.idq_ma is not None:
        print(f"IDQ  = {result.idq_ma:.6f} mA")
        print(f"VGSQ = {result.vgsq_v:.6f} V")
        print(f"VS   = {result.vs_v:.6f} V")
        print(f"VD   = {result.vd_v:.6f} V")
        print(f"VDSQ = {result.vdsq_v:.6f} V")
        print(f"Check (VGS - VP) = {(result.vgsq_v - args.vp):.6f} V")
    print(f"Status: {result.status}")
    print(f"Message: {result.message}")
    return 0 if result.valid else 2


def cmd_demo(_: argparse.Namespace) -> int:
    print("========== DEMO: Transfer (IDSS=8 mA, VP=-4 V) ==========")
    demo_transfer = argparse.Namespace(idss=8.0, vp=-4.0, step=0.5)
    cmd_transfer(demo_transfer)

    print()
    print("========== DEMO: Self-Bias Case J4 (VDD=15V, RD=2k, RS=1k, IDSS=8mA, VP=-4V) ==========")
    cmd_bias(argparse.Namespace(vdd=15.0, rd=2.0, rs=1.0, idss=8.0, vp=-4.0))

    print()
    print("========== DEMO: Self-Bias Case J5 (VDD=6V, others same) ==========")
    cmd_bias(argparse.Namespace(vdd=6.0, rd=2.0, rs=1.0, idss=8.0, vp=-4.0))

    print()
    print("========== DEMO: Invalid case (VP >= 0) ==========")
    cmd_bias(argparse.Namespace(vdd=15.0, rd=2.0, rs=1.0, idss=8.0, vp=4.0))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "JFET Analyzer (N-channel, DC). "
            "If no command is given, opens the default transfer graph with a Q-point."
        )
    )
    sub = p.add_subparsers(dest="command", required=False)

    pt = sub.add_parser("transfer", help="Generate transfer curve data and plot")
    pt.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    pt.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative for N-channel")
    pt.add_argument("--step", type=float, default=0.1, help="VGS step in V (default: 0.1)")
    pt.add_argument("--vdd", type=float, default=None, help="(optional) VDD in V to mark Q-point")
    pt.add_argument("--rd", type=float, default=None, help="(optional) RD in kOhm to mark Q-point")
    pt.add_argument("--rs", type=float, default=None, help="(optional) RS in kOhm to mark Q-point")
    pt.set_defaults(func=cmd_transfer)

    pb = sub.add_parser("bias", help="Solve self-bias Q-point")
    pb.add_argument("--vdd", type=float, required=True, help="VDD in V")
    pb.add_argument("--rd", type=float, required=True, help="RD in kOhm")
    pb.add_argument("--rs", type=float, required=True, help="RS in kOhm")
    pb.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    pb.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative")
    pb.set_defaults(func=cmd_bias)

    pd = sub.add_parser("demo", help="Run demo cases used in validation")
    pd.set_defaults(func=cmd_demo)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if getattr(args, "command", None) is None:
        # Double-click / no-argument launch: show the default graph immediately.
        print("No command given - opening the default transfer graph with Q-point.")
        args = argparse.Namespace(
            command="transfer",
            idss=8.0,
            vp=-4.0,
            step=0.1,
            vdd=15.0,
            rd=2.0,
            rs=1.0,
            func=cmd_transfer,
        )
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
