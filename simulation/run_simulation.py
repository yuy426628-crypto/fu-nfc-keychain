"""Run an AC port-impedance sweep with the Windows NGspice DLL shipped by EasyEDA."""

import argparse
import cmath
import csv
import ctypes as ct
import hashlib
import math
from pathlib import Path


EXPECTED_SHA256 = "5c846c55d043a9cda783ef9d4cdb8cfca449276a4eb4946f3c3c9c1a07de821e"
ROOT = Path(__file__).resolve().parent
# As-routed V6 chip port from extract_coil.cjs (see geometry.txt).
# Free-space inductance at 0.375 mm integration spacing and DC series R.
L_COIL = 2.10696508e-6
R_COIL = 0.907092073
C_TUNE_PF = 8.2
RF_HZ = 13_560_000


class ComplexValue(ct.Structure):
    _fields_ = [("real", ct.c_double), ("imag", ct.c_double)]


class VectorInfo(ct.Structure):
    _fields_ = [
        ("name", ct.c_char_p), ("type", ct.c_int), ("flags", ct.c_short),
        ("real", ct.POINTER(ct.c_double)), ("complex", ct.POINTER(ComplexValue)),
        ("length", ct.c_int),
    ]


def load_engine(path, messages):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA256:
        raise ValueError(f"Unexpected engine SHA-256: {digest}")
    dll = ct.CDLL(str(path.resolve()))

    @ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
    def log_line(line, ident, user):
        messages.append(line.decode(errors="replace"))
        return 0

    @ct.CFUNCTYPE(ct.c_int, ct.c_int, ct.c_bool, ct.c_bool, ct.c_int, ct.c_void_p)
    def on_exit(status, immediate, quit_exit, ident, user):
        messages.append(f"controlled exit: {status}")
        return 0

    dll.ngSpice_Init.argtypes = [ct.c_void_p] * 7
    dll.ngSpice_Init.restype = ct.c_int
    dll.ngSpice_Circ.argtypes = [ct.POINTER(ct.c_char_p)]
    dll.ngSpice_Circ.restype = ct.c_int
    dll.ngSpice_Command.argtypes = [ct.c_char_p]
    dll.ngSpice_Command.restype = ct.c_int
    dll.ngGet_Vec_Info.argtypes = [ct.c_char_p]
    dll.ngGet_Vec_Info.restype = ct.POINTER(VectorInfo)
    if dll.ngSpice_Init(log_line, None, on_exit, None, None, None, None):
        raise RuntimeError("ngSpice_Init failed")
    # Keep Python callback objects alive as long as the engine can call them.
    dll.callbacks = (log_line, on_exit)
    dll.ngSpice_Command(b"version")
    return dll


def netlist(chip_pf, stray_pf, tune_pf=C_TUNE_PF):
    lines = [
        "* Fu NFC keychain V6 - unloaded two-terminal RF model",
        "* 1 mA small-signal current flows from ground to the antenna port.",
        "Itest 0 rf DC 0 AC 1m",
        f"Rcoil rf winding {R_COIL:.9g}",
        f"Lcoil winding 0 {L_COIL * 1e6:.9g}u",
        f"Cchip rf 0 {chip_pf:g}p",
        f"C1 rf 0 {tune_pf:g}p",
    ]
    if stray_pf:
        lines.append(f"Cstray rf 0 {stray_pf:g}p")
    lines.extend([".ac lin 8001 10Meg 18Meg", ".end"])
    return lines


def impedance_sweep(dll, lines):
    data = [line.encode("ascii") for line in lines]
    deck = (ct.c_char_p * (len(data) + 1))(*data, None)
    if dll.ngSpice_Circ(deck) or dll.ngSpice_Command(b"run"):
        raise RuntimeError("NGspice failed to run the AC netlist")
    # ngGet_Vec_Info reuses its result structure on the next lookup.
    f_ptr = dll.ngGet_Vec_Info(b"frequency")
    if not f_ptr or f_ptr.contents.length != 8001:
        raise RuntimeError("Missing or truncated NGspice frequency axis")
    f = f_ptr.contents
    frequencies = [f.complex[i].real if f.complex else f.real[i] for i in range(f.length)]
    v_ptr = dll.ngGet_Vec_Info(b"v(rf)")
    if not v_ptr or v_ptr.contents.length != len(frequencies) or not v_ptr.contents.complex:
        raise RuntimeError("Missing or truncated NGspice AC voltage")
    voltage = v_ptr.contents.complex
    points = [(hz, complex(voltage[i].real, voltage[i].imag) / 0.001)
              for i, hz in enumerate(frequencies)]
    dll.ngSpice_Command(b"destroy all")
    dll.ngSpice_Command(b"remcirc")
    return points


def check_and_summarize(points, chip_pf, stray_pf, tune_pf):
    total_pf = chip_pf + stray_pf + tune_pf
    for hz, z in points:
        w = 2 * math.pi * hz
        reference = 1 / (1 / complex(R_COIL, w * L_COIL) + 1j * w * total_pf * 1e-12)
        if abs(z - reference) > 2e-6 * abs(reference):
            raise ValueError(f"Engine/reference mismatch at {hz:g} Hz")
    freq, peak = max(points, key=lambda pair: abs(pair[1]))
    rf, zrf = min(points, key=lambda pair: abs(pair[0] - RF_HZ))
    if abs(rf - RF_HZ) > 0.5:
        raise ValueError("Carrier frequency is missing from the AC grid")
    return [chip_pf, stray_pf, tune_pf, f"{total_pf:.2f}", round(freq), f"{abs(peak):.7f}",
            f"{abs(zrf):.7f}", f"{math.degrees(cmath.phase(zrf)):.7f}"]


def run(dll_path):
    messages = []
    dll = load_engine(dll_path, messages)
    baseline = netlist(50, 2)
    (ROOT / "baseline.cir").write_text("\n".join(baseline) + "\n", encoding="ascii")
    case_dir = ROOT / "netlists"
    case_dir.mkdir(exist_ok=True)
    columns = ["frequency_Hz", "Re_Z_ohm", "Im_Z_ohm", "abs_Z_ohm", "phase_deg"]
    summary_columns = ["chip_pF", "stray_pF", "tune_pF", "total_pF", "peak_Hz_grid",
                       "peak_abs_Z_ohm", "abs_Z_at_13p56MHz_ohm", "phase_at_13p56MHz_deg"]
    with (ROOT / "sweep.csv").open("w", newline="", encoding="ascii") as sweep_file, \
         (ROOT / "baseline.csv").open("w", newline="", encoding="ascii") as base_file, \
         (ROOT / "summary.csv").open("w", newline="", encoding="ascii") as summary_file:
        sweep = csv.writer(sweep_file)
        base = csv.writer(base_file)
        summary = csv.writer(summary_file)
        sweep.writerow(["chip_pF", "stray_pF", *columns])
        base.writerow(columns)
        summary.writerow(summary_columns)
        for chip in (50, 47.5, 52.5):
            for stray in (2, 5, 8):
                lines = netlist(chip, stray)
                filename = f"chip_{chip:g}pF_stray_{stray:g}pF.cir"
                (case_dir / filename).write_text("\n".join(lines) + "\n", encoding="ascii")
                points = impedance_sweep(dll, lines)
                for hz, z in points:
                    row = [f"{hz:.0f}", f"{z.real:.7f}", f"{z.imag:.7f}",
                           f"{abs(z):.7f}", f"{math.degrees(cmath.phase(z)):.7f}"]
                    sweep.writerow([chip, stray, *row])
                    if (chip, stray) == (50, 2):
                        base.writerow(row)
                summary.writerow(check_and_summarize(points, chip, stray, C_TUNE_PF))
    with (ROOT / "tuning.csv").open("w", newline="", encoding="ascii") as f:
        writer = csv.writer(f)
        writer.writerow(summary_columns)
        for stray in (2, 5, 8):
            for tune in (6.8, 8.2, 10, 12):
                lines = netlist(50, stray, tune)
                points = impedance_sweep(dll, lines)
                writer.writerow(check_and_summarize(points, 50, stray, tune))
    (ROOT / "engine.log").write_text("\n".join(messages) + "\n", encoding="utf-8")
    print("Completed 9 tolerance cases and 12 C1 comparisons, 8001 verified points per run.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dll", type=Path, required=True, help="Official Windows x64 ngspice.dll")
    run(parser.parse_args().dll)
