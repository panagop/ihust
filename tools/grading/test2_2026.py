"""Check Σκυρόδεμα ΙΙ assignment 2 (2026-27): loads, beff, period and seismic force.

The reference solution is the course notebook ``betonII_sap_01_2026.ipynb``, run with each
student's κ, λ (the last two digits of the ΑΕΜ). The student's Excel follows the course template
(values in column B, rows 5-60; column dimensions in F13:F14).

Two kinds of text come out of a check:

* student-facing (per-row hints, ``Result.notes``, ``Result.own_errors``): rules and the
  student's own numbers only, never the solution values;
* teacher-facing (``Result.teacher_notes`` and ``report_md``): with the solution values.

CLI::

    uv run python tools/grading/test2_2026.py report   <submissions dir> <out .md>
    uv run python tools/grading/test2_2026.py feedback <submissions dir> <out dir> [comments.json]
    uv run python tools/grading/test2_2026.py table

``table`` precomputes the solution for all (κ, λ) into ``test2_2026_reference.json``, so the
Streamlit app does not need OpenSees. Rebuild it (and commit it) after changing the notebook.
"""
from __future__ import annotations

import contextlib
import functools
import hashlib
import io
import json
import re
import sys
import threading
import warnings
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import openpyxl  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
NOTEBOOK = (REPO / "ihu-courses-jupyters" / "ihu" / "skyrodema_ii" / "homework_2026-27"
            / "betonII_sap_01_2026.ipynb")
TABLE = Path(__file__).with_name("test2_2026_reference.json")  # built by `table`
G = 9.81

TOL_OK = 0.01      # ≤ 1 %: correct
TOL_ROUND = 0.03   # ≤ 3 %: rounding
TOL_T = 0.10       # period from SAP vs OpenSees
TOL_INPUT = 0.002  # input data must match exactly


# ---------------------------------------------------------------------------------------------
# Template: cell -> quantity
# ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Row:
    addr: str
    label: str
    ref_key: str
    unit: str
    section: str
    hint: str           # rule shown to the student when the value is wrong
    kind: str = "calc"  # input | calc | period | accel_g | accel_ms


SECTIONS = ["Γεωμετρία", "Συνεργαζόμενο πλάτος", "Φορτία πλακών", "Φορτία δοκών",
            "Ιδιοπερίοδος και μάζα", "Σεισμική δράση"]

ROWS = [
    Row("B5", "L", "L", "m", "Γεωμετρία", "L = 18.2 − 0.1·(κ+λ)", "input"),
    Row("B6", "H", "H", "m", "Γεωμετρία", "H = 6.00 − 0.1·(κ+λ)", "input"),
    Row("B7", "α", "α", "m", "Γεωμετρία", "α = L/4", "input"),
    Row("B8", "L1", "L1", "m", "Γεωμετρία", "L1 = L/2", "input"),
    Row("B13", "bw", "bw", "m", "Γεωμετρία", "bw = 0.35m", "input"),
    Row("B14", "hf", "hf", "m", "Γεωμετρία", "hf = 0.18m", "input"),
    Row("B15", "h", "h", "m", "Γεωμετρία", "h από την εκφώνηση (εξαρτάται από το λ)", "input"),
    Row("F13", "bc", "bc", "m", "Γεωμετρία", "bc = 0.35m", "input"),
    Row("F14", "hc", "hc", "m", "Γεωμετρία", "hc από την εκφώνηση (εξαρτάται από το λ)", "input"),
    Row("B19", "b1", "b1", "m", "Συνεργαζόμενο πλάτος", "b1 = (α − bw)/2"),
    Row("B20", "b2", "b1", "m", "Συνεργαζόμενο πλάτος", "b2 = (α − bw)/2"),
    Row("B21", "b", "_b", "m", "Συνεργαζόμενο πλάτος", "b = bw + b1 + b2"),
    Row("B22", "l0", "l0", "m", "Συνεργαζόμενο πλάτος", "l0 = 0.7·L1"),
    Row("B23", "beff1", "beff1", "m", "Συνεργαζόμενο πλάτος",
        "beff,1 = 0.2·b1 + 0.1·l0 ≤ 0.2·l0 και ≤ b1"),
    Row("B24", "beff2", "beff1", "m", "Συνεργαζόμενο πλάτος",
        "beff,2 = 0.2·b2 + 0.1·l0 ≤ 0.2·l0 και ≤ b2"),
    Row("B25", "beff", "beff", "m", "Συνεργαζόμενο πλάτος", "beff = bw + beff1 + beff2 ≤ b"),
    Row("B29", "h_επιστ", "hεπιστ", "m", "Φορτία πλακών", "h_επιστ = 0.05 − 0.002·(κ+λ)", "input"),
    Row("B30", "γ_επιστ", "γεπιστ", "kN/m3", "Φορτία πλακών", "γ_επιστ = 22.4 − 0.4·λ", "input"),
    Row("B31", "h_τοιχ", "hτοιχ", "m", "Φορτία δοκών", "h_τοιχ = 2.4 + 0.05·(κ+λ)", "input"),
    Row("B32", "g_πλ,ιβ", "Gπλ_ιβ", "kN/m2", "Φορτία πλακών", "g_πλ,ιβ = 25·hf"),
    Row("B33", "g_πλ,επιστ", "Gπλ_επιστ", "kN/m2", "Φορτία πλακών", "g_πλ,επιστ = γ_επιστ·h_επιστ"),
    Row("B34", "g_πλ,ολ", "Gπλ_ολ", "kN/m2", "Φορτία πλακών", "g_πλ,ολ = g_πλ,ιβ + g_πλ,επιστ"),
    Row("B35", "q_πλ", "Qπλ", "kN/m2", "Φορτία πλακών", "q_πλ = 5.0 kN/m2", "input"),
    Row("B38", "g_Δ,πλ", "GΔ_πλ", "kN/m", "Φορτία δοκών", "g_Δ,πλ = g_πλ,ολ·(α/2 + α/2)"),
    Row("B39", "g_Δ,ιβ", "GΔ_ιβ", "kN/m", "Φορτία δοκών", "g_Δ,ιβ = 25·bw·(h − hf)"),
    Row("B40", "g_Δ,τοιχ", "GΔ_τοιχ", "kN/m", "Φορτία δοκών", "g_Δ,τοιχ = 3.6·h_τοιχ"),
    Row("B41", "g_Δ,ολ", "GΔ_ολ", "kN/m", "Φορτία δοκών", "g_Δ,ολ = g_Δ,πλ + g_Δ,ιβ + g_Δ,τοιχ"),
    Row("B42", "q_Δ", "QΔ", "kN/m", "Φορτία δοκών", "q_Δ = q_πλ·(α/2 + α/2)"),
    Row("B45", "T", "period", "s", "Ιδιοπερίοδος και μάζα",
        "Έλεγξε το προσομοίωμα στο SAP (διατομές, 0.5·EI, μάζα, constraints, στηρίξεις)", "period"),
    Row("B46", "M", "M", "t", "Ιδιοπερίοδος και μάζα", "M = (g_Δ,ολ + 0.3·q_Δ)·L / g"),
    Row("B47", "γI", "γI", "-", "Σεισμική δράση", "γI = 1.2 (κατηγορία σπουδαιότητας III)", "input"),
    Row("B48", "agR", "agR", "g ή m/s²", "Σεισμική δράση",
        "Ζώνη από το λ: λ ≤ 3 → Ζώνη II, 4 ≤ λ ≤ 7 → Ζώνη III, λ ≥ 8 → Ζώνη I. "
        "Έλεγξε την agR που αντιστοιχεί στη ζώνη.", "accel_g"),
    Row("B49", "ag", "ag", "g ή m/s²", "Σεισμική δράση", "ag = γI·agR", "accel_g"),
    Row("B51", "S", "S", "-", "Σεισμική δράση",
        "Κατηγορία εδάφους από το λ: δες την περιγραφή του εδάφους στην εκφώνηση "
        "και τον Πίνακα 3.1 του EC8"),
    Row("B52", "TB", "TB", "s", "Σεισμική δράση", "TB από την κατηγορία εδάφους"),
    Row("B53", "TC", "TC", "s", "Σεισμική δράση", "TC από την κατηγορία εδάφους"),
    Row("B55", "q", "q", "-", "Σεισμική δράση", "q = 3.3", "input"),
    Row("B57", "Sd(T)", "Sd_T", "m/s² ή g", "Σεισμική δράση",
        "Φάσμα σχεδιασμού EC8 §3.2.2.5", "accel_ms"),
    Row("B58", "Fb", "V", "kN", "Σεισμική δράση", "Fb = M·Sd(T)·λ"),
    Row("B59", "λ", "λ_ec8", "-", "Σεισμική δράση", "λ = 1.0", "input"),
    Row("B60", "Ex", "Ex", "kN", "Σεισμική δράση", "Ex = Fb (μονώροφο)"),
]


# ---------------------------------------------------------------------------------------------
# Reference solution: the notebook, run for κ, λ
# ---------------------------------------------------------------------------------------------
_LOCK = threading.Lock()  # OpenSees keeps global state: one model at a time


def _notebook_sources(path: Path = NOTEBOOK) -> list[str]:
    nb = json.loads(path.read_text(encoding="utf-8"))
    srcs = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    # drop empty cells and the κ, λ cell (we inject them)
    return [s for s in srcs if s.strip() and not re.match(r"^\s*κ\s*=", s)]


def notebook_fingerprint() -> str:
    """sha256 of the notebook's code (outputs excluded, so re-running does not change it)."""
    return hashlib.sha256("\n\0".join(_notebook_sources()).encode("utf-8")).hexdigest()


def run_notebook(k: int, l: int) -> dict:  # noqa: E741
    """Run the notebook for κ, λ (needs openseespy) and return the solution values."""
    ns: dict = {"κ": k, "λ": l}
    with _LOCK, contextlib.redirect_stdout(io.StringIO()):
        for src in _notebook_sources():
            exec(src, ns)  # noqa: S102 - the course notebook, a trusted local file
    spec = ns["specEC8"]
    out = {r.ref_key: float(ns[r.ref_key]) for r in ROWS if r.ref_key in ns}
    out.update(ag=float(ns["agR"] * ns["γI"]), S=float(spec.S), TB=float(spec.TB),
               TC=float(spec.TC), TD=float(spec.TD), ground_type=str(ns["ground_type"]))
    return out


def build_table(path: Path = TABLE) -> None:
    """Precompute the solution for all 100 (κ, λ) pairs, so the web app needs no OpenSees."""
    values = {f"{k},{l}": run_notebook(k, l) for k in range(10) for l in range(10)}  # noqa: E741
    data = {"notebook": NOTEBOOK.name, "notebook_sha256": notebook_fingerprint(),
            "values": values}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


@functools.lru_cache(maxsize=1)
def _table() -> dict | None:
    if not TABLE.exists():
        return None
    data = json.loads(TABLE.read_text(encoding="utf-8"))
    data["fresh"] = data["notebook_sha256"] == notebook_fingerprint()
    return data


@functools.lru_cache(maxsize=128)
def reference(k: int, l: int) -> dict:  # noqa: E741
    """Solution values for κ, λ, keyed as in ``Row.ref_key`` (plus spectrum and ground data).

    From the precomputed table when it matches the notebook's code. Otherwise the notebook is
    run; if that is not possible (no OpenSees, e.g. on Streamlit Cloud), the stale table is
    used with a warning.
    """
    tab = _table()
    if tab is not None and tab["fresh"]:
        return tab["values"][f"{k},{l}"]
    try:
        return run_notebook(k, l)
    except (ImportError, RuntimeError):
        if tab is None:
            raise
        warnings.warn(f"{TABLE.name} is out of date with {NOTEBOOK.name}: rebuild it with "
                      "`test2_2026.py table`.", stacklevel=2)
        return tab["values"][f"{k},{l}"]


def sd_ec8(T, ag, S, TB, TC, TD, q, beta=0.2):
    """EC8 §3.2.2.5 design spectrum (same units as ag)."""
    if T <= TB:
        return ag * S * (2 / 3 + T / TB * (2.5 / q - 2 / 3))
    if T <= TC:
        return ag * S * 2.5 / q
    if T <= TD:
        return max(ag * S * 2.5 / q * TC / T, beta * ag)
    return max(ag * S * 2.5 / q * TC * TD / T**2, beta * ag)


# ---------------------------------------------------------------------------------------------
# Check
# ---------------------------------------------------------------------------------------------
@dataclass
class RowCheck:
    row: Row
    student: float | None
    ref: float
    rel: float | None
    status: str            # ok | round | bad | missing
    own_ok: bool | None    # the student's own step from their own inputs: True/False/None
    hint: str = ""         # student-facing, no solution values

    @property
    def symbol(self) -> str:
        return {"ok": "✅", "round": "≈", "bad": "❌", "missing": "❌"}[self.status]


@dataclass
class Result:
    aem: str
    k: int
    l: int  # noqa: E741
    rows: list[RowCheck]
    notes: list[str] = field(default_factory=list)          # student-facing
    own_errors: list[str] = field(default_factory=list)     # student-facing
    teacher_notes: list[str] = field(default_factory=list)  # with solution values
    ref: dict = field(default_factory=dict)

    @property
    def n_bad(self) -> int:
        return sum(rc.status in ("bad", "missing") for rc in self.rows)

    @property
    def verdict(self) -> str:
        if self.n_bad == 0:
            return "Σωστή"
        fb = next(rc for rc in self.rows if rc.row.addr == "B58")
        if self.n_bad <= 2 and fb.rel is not None and fb.rel <= 0.05:
            return "Σχεδόν σωστή"
        return "Με λάθη"

    def by_addr(self, addr: str) -> RowCheck:
        return next(rc for rc in self.rows if rc.row.addr == addr)


class TemplateError(ValueError):
    """The workbook does not follow the template or has no saved values."""


def _num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _rel(a, b):
    return abs(a) if b == 0 else abs(a - b) / abs(b)


def _load(src, data_only: bool):
    if isinstance(src, (bytes, bytearray)):
        src = io.BytesIO(src)
    return openpyxl.load_workbook(src, data_only=data_only)


def read_aem(ws) -> str:
    for addr in ("A2", "B1", "B2"):
        v = ws[addr].value
        if v is not None and len(re.sub(r"\D", "", str(v))) >= 2:
            return str(v).strip()
    raise TemplateError("Δε βρέθηκε ΑΕΜ στο κελί A2.")


def check_workbook(src) -> Result:
    """Check one submission (path, Path or bytes of an .xlsx)."""
    try:
        wb = _load(src, data_only=True)
    except Exception as exc:  # noqa: BLE001 - any read error means "not a usable xlsx"
        raise TemplateError("Το αρχείο δεν ανοίγει ως .xlsx.") from exc
    ws = wb.worksheets[0]
    aem = read_aem(ws)
    digits = re.sub(r"\D", "", aem)
    k, l = int(digits[-2]), int(digits[-1])  # noqa: E741
    s = {r.addr: _num(ws[r.addr].value) for r in ROWS}
    if sum(v is not None for v in s.values()) < len(ROWS) // 2:
        raise TemplateError("Λείπουν οι περισσότερες τιμές. Συμπλήρωσε το πρότυπο αρχείο και "
                            "αποθήκευσέ το από το Excel, ώστε να αποθηκευτούν και οι τιμές "
                            "των τύπων.")
    ref = reference(k, l)

    # -- comparison with the solution --
    checks: dict[str, RowCheck] = {}
    for r in ROWS:
        rv, sv = ref[r.ref_key], s[r.addr]
        if sv is None:
            checks[r.addr] = RowCheck(r, None, rv, None, "missing", None)
            continue
        cands = [sv]
        if r.kind == "accel_g":
            cands.append(sv / G)
        elif r.kind == "accel_ms":
            cands.append(sv * G)
        rel = min(_rel(c, rv) for c in cands)
        tol = {"input": TOL_INPUT, "period": TOL_T}.get(r.kind, TOL_OK)
        if rel <= tol:
            st = "ok"
        elif r.kind not in ("input", "period") and rel <= TOL_ROUND:
            st = "round"
        else:
            st = "bad"
        checks[r.addr] = RowCheck(r, sv, rv, rel, st, None)

    res = Result(aem, k, l, list(checks.values()), ref=ref)

    # -- the student's own steps, from their own inputs --
    def own(addr, value, label, why):
        given = s[addr]
        if value is None or given is None:
            return
        ok = _rel(given, value) <= TOL_ROUND
        checks[addr].own_ok = ok
        if not ok:
            res.own_errors.append(f"{label}: με τις δικές σου τιμές προκύπτει {value:.4g}, "
                                  f"δίνεις {given:.4g} ({why}).")

    def have(*addrs):
        return all(s[a] is not None for a in addrs)

    l0_typo = s["B22"] is not None and s["B22"] < 1.0 and s["B8"] is not None
    if have("B5"):
        own("B8", s["B5"] / 2, "L1", "L1 = L/2")
        own("B7", s["B5"] / 4, "α", "α = L/4")
    if have("B7", "B13"):
        own("B19", (s["B7"] - s["B13"]) / 2, "b1", "b1 = (α − bw)/2")
        own("B20", (s["B7"] - s["B13"]) / 2, "b2", "b2 = (α − bw)/2")
    if have("B13", "B19", "B20"):
        own("B21", s["B13"] + s["B19"] + s["B20"], "b", "b = bw + b1 + b2")
    if have("B19", "B22"):
        l0 = 0.7 * s["B8"] if l0_typo else s["B22"]
        own("B23", min(0.2 * s["B19"] + 0.1 * l0, 0.2 * l0, s["B19"]), "beff1",
            "beff,i = 0.2·bi + 0.1·l0 ≤ 0.2·l0 και ≤ bi")
        own("B24", min(0.2 * (s["B20"] or s["B19"]) + 0.1 * l0, 0.2 * l0, s["B20"] or s["B19"]),
            "beff2", "beff,i = 0.2·bi + 0.1·l0 ≤ 0.2·l0 και ≤ bi")
    if have("B13", "B23", "B24", "B21"):
        own("B25", min(s["B13"] + s["B23"] + s["B24"], s["B21"]), "beff",
            "beff = bw + beff1 + beff2 ≤ b")
    if have("B14"):
        own("B32", 25 * s["B14"], "g_πλ,ιβ", "25·hf")
    if have("B29", "B30"):
        own("B33", s["B29"] * s["B30"], "g_πλ,επιστ", "h_επιστ·γ_επιστ")
    if have("B32", "B33"):
        own("B34", s["B32"] + s["B33"], "g_πλ,ολ", "άθροισμα")
    if have("B34", "B7"):
        own("B38", s["B34"] * s["B7"], "g_Δ,πλ", "g_πλ,ολ·(α/2 + α/2)")
    if have("B13", "B15", "B14"):
        own("B39", 25 * s["B13"] * (s["B15"] - s["B14"]), "g_Δ,ιβ", "25·bw·(h − hf)")
    if have("B31"):
        own("B40", 3.6 * s["B31"], "g_Δ,τοιχ", "3.6·h_τοιχ")
    if have("B38", "B39", "B40"):
        own("B41", s["B38"] + s["B39"] + s["B40"], "g_Δ,ολ", "άθροισμα")
    if have("B35", "B7"):
        own("B42", s["B35"] * s["B7"], "q_Δ", "q_πλ·α")
    if have("B41", "B42", "B5"):
        own("B46", (s["B41"] + 0.3 * s["B42"]) * s["B5"] / G, "M", "M = (g_Δ + 0.3·q_Δ)·L / g")

    def in_g(v):
        return v if v < 1 else v / G

    if have("B47", "B48", "B49"):
        ag_own = s["B47"] * in_g(s["B48"])
        given = in_g(s["B49"])
        ok = _rel(given, ag_own) <= TOL_ROUND
        checks["B49"].own_ok = ok
        if not ok:
            res.own_errors.append(f"ag: με τις δικές σου τιμές προκύπτει {ag_own:.4g}g, "
                                  f"δίνεις {given:.4g}g (ag = γI·agR).")
    if have("B45", "B49", "B51", "B52", "B53", "B55", "B57"):
        T = s["B45"]
        td = _num(ws["B54"].value) or ref["TD"]
        sd_own = sd_ec8(T, in_g(s["B49"]) * G, s["B51"], s["B52"], s["B53"], td, s["B55"])
        sd_given = s["B57"] if s["B57"] > 0.6 else s["B57"] * G
        if T < s["B52"]:
            br = "για T < TB: Sd = ag·S·[2/3 + T/TB·(2.5/q − 2/3)]"
        elif T <= s["B53"]:
            br = "για TB ≤ T ≤ TC: Sd = ag·S·2.5/q"
        else:
            br = "για T > TC: Sd = ag·S·2.5/q·TC/T ≥ β·ag"
        ok = _rel(sd_given, sd_own) <= TOL_ROUND
        checks["B57"].own_ok = ok
        if not ok:
            res.own_errors.append(f"Sd(T): με τις δικές σου τιμές προκύπτει {sd_own:.4g}m/s², "
                                  f"δίνεις {sd_given:.4g}m/s² (EC8 §3.2.2.5, {br}).")
    if have("B46", "B57", "B58"):
        sd_ms = s["B57"] if s["B57"] > 0.6 else s["B57"] * G
        own("B58", s["B46"] * sd_ms * (s["B59"] or 1.0), "Fb", "Fb = M·Sd(T)·λ")
    if have("B58"):
        own("B60", s["B58"], "Ex", "Ex = Fb")

    # -- per-row student hints --
    for rc in checks.values():
        if rc.status == "missing":
            rc.hint = "Δεν δόθηκε τιμή. " + rc.row.hint
        elif rc.status == "bad":
            if rc.own_ok:
                rc.hint = "Σωστή πράξη, το λάθος έρχεται από προηγούμενη τιμή."
            else:
                rc.hint = rc.row.hint
        elif rc.status == "round":
            rc.hint = "Μικρή διαφορά, μάλλον από στρογγυλοποίηση."

    # -- notes --
    kl_used = round((18.2 - s["B5"]) / 0.1) if s["B5"] is not None else k + l
    if kl_used != k + l:
        res.notes.insert(0, f"Λάθος κ, λ: με L = {s['B5']:g}m προκύπτει κ+λ = {kl_used}, ενώ για "
                            f"ΑΕΜ {aem} είναι κ = {k}, λ = {l}, άρα κ+λ = {k + l}. Όλα τα "
                            "δεδομένα που εξαρτώνται από τα κ, λ πρέπει να ξαναγίνουν.")
    if l0_typo:
        res.notes.append(f"l0: γράφτηκε {s['B22']:g}, δηλαδή ο συντελεστής, αντί για την τιμή "
                         "l0 = 0.7·L1.")
        checks["B22"].hint = "Γράφτηκε ο συντελεστής 0.7 αντί για την τιμή l0 = 0.7·L1."
    elif have("B22", "B8") and _rel(s["B22"], 0.7 * s["B8"]) > TOL_ROUND:
        if _rel(s["B22"], 0.85 * s["B8"]) < 0.005:
            res.notes.append("Χρησιμοποιήθηκε l0 = 0.85·L1 (τιμή του EC2 για ακραίο άνοιγμα). "
                             "Η εκφώνηση ορίζει l0 = 0.7·L1, γι' αυτό διαφέρουν τα beff.")
            checks["B22"].hint = "Η εκφώνηση ορίζει l0 = 0.7·L1 (χρησιμοποιήθηκε 0.85·L1)."
        else:
            res.notes.append("l0: η εκφώνηση ορίζει l0 = 0.7·L1.")
    if have("B40", "B6", "B15") and _rel(s["B40"], 3.6 * (s["B6"] - s["B15"])) < 0.01:
        res.notes.append("Το φορτίο τοιχοπλήρωσης υπολογίστηκε ως 3.6·(H − h), αντί για "
                         "3.6·h_τοιχ με h_τοιχ = 2.4 + 0.05·(κ+λ).")
        checks["B40"].hint = "g_Δ,τοιχ = 3.6·h_τοιχ, όχι 3.6·(H − h)."
    T_chk = checks["B45"]
    if T_chk.status == "bad":
        plateau = (ref["TB"] <= T_chk.student <= ref["TC"]
                   and ref["TB"] <= ref["period"] <= ref["TC"])
        m_chk = checks["B46"]
        mass_explains = (m_chk.status == "bad" and m_chk.student and
                         _rel(T_chk.student, ref["period"] * (m_chk.student / ref["M"]) ** 0.5)
                         <= 0.03)
        msg = "Η ιδιοπερίοδος διαφέρει πάνω από 10% από την αναμενόμενη."
        if mass_explains:
            msg += " Η διαφορά εξηγείται από τη λάθος μάζα."
            T_chk.hint = "Η διαφορά εξηγείται από τη λάθος μάζα στο SAP."
        else:
            msg += " Έλεγξε το προσομοίωμα στο SAP."
        if plateau:
            msg += " Εδώ δεν αλλάζει η Sd(T), αφού η T είναι στο πλατό του φάσματος."
        res.notes.append(msg)
        res.teacher_notes.append(f"T = {T_chk.student:.4g}s, αναμενόμενη {ref['period']:.4g}s "
                                 f"({T_chk.rel * 100:.0f}%).")
    if checks["B48"].status == "bad":
        zone = "II" if l <= 3 else ("I" if l >= 8 else "III")
        res.notes.append(f"Λάθος agR. Για λ = {l} η κατασκευή είναι στη Ζώνη {zone}: έλεγξε την "
                         "agR που αντιστοιχεί στη ζώνη.")
        res.teacher_notes.append(f"agR: για λ = {l} → {ref['agR']}g.")
    if any(checks[a].status == "bad" for a in ("B51", "B52", "B53")):
        res.notes.append(f"Λάθος κατηγορία εδάφους για λ = {l}: δες την περιγραφή του εδάφους "
                         "στην εκφώνηση και τον Πίνακα 3.1 του EC8.")
        res.teacher_notes.append(f"Έδαφος: για λ = {l} → {ref['ground_type']} "
                                 f"(S = {ref['S']}, TB = {ref['TB']}s, TC = {ref['TC']}s).")
    td = _num(ws["B54"].value)
    if td is not None and abs(td - ref["TD"]) > 1e-6:
        res.teacher_notes.append(f"TD = {td:g}s, ο φάκελος λύσης δίνει {ref['TD']:g}s.")
    return res


# ---------------------------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------------------------
def _fmt(x):
    return "—" if x is None else f"{x:.4g}"


def student_name(fname: str) -> str:
    return fname.split("_")[0]


def report_md(items: list[tuple[str, Result]]) -> str:
    """Teacher report (with names and solution values): items = [(file name, Result)]."""
    head = [
        "# Έλεγχος 2ης εργασίας Σκυρόδεμα ΙΙ (2026-27): Προσομοίωση πλαισιακού φορέα",
        "",
        "Λύση αναφοράς: `betonII_sap_01_2026.ipynb`, εκτελεσμένο για τα κ, λ κάθε φοιτητή. "
        "Η περίοδος της λύσης είναι από OpenSees, ενώ οι φοιτητές τη βρίσκουν από το SAP.",
        "",
        "Όρια: δεδομένα ακριβώς· υπολογισμένα μεγέθη ✅ ≤ 1%, ≈ 1–3%, ❌ > 3%· T ✅ ≤ 10%. "
        "agR, ag, Sd δεκτά σε g ή m/s².",
        "",
        "## Σύνοψη",
        "",
        "| Φοιτητής | ΑΕΜ | κ | λ | Τιμές ❌ | Fb φοιτητή (kN) | Fb λύσης (kN) | Εκτίμηση |",
        "|---|---|---|---|---:|---:|---:|---|",
    ]
    body = []
    for fname, r in items:
        fb = r.by_addr("B58")
        head.append(f"| {student_name(fname)} | {r.aem} | {r.k} | {r.l} | {r.n_bad} | "
                    f"{_fmt(fb.student)} | {_fmt(fb.ref)} | {r.verdict} |")
        body += [f"## {student_name(fname)} — ΑΕΜ {r.aem} (κ = {r.k}, λ = {r.l})", "",
                 f"Αρχείο: `{fname}`", "", f"**Εκτίμηση: {r.verdict}** — {r.n_bad} τιμές ❌.", ""]
        lines = r.notes + r.teacher_notes + r.own_errors
        if lines:
            body += ["**Σχόλια:**", ""] + [f"- {x}" for x in lines] + [""]
        body += ["| Μέγεθος | Φοιτητής | Λύση | Μονάδα | Έλεγχος | Υπόδειξη |",
                 "|---|---:|---:|---|---|---|"]
        for rc in r.rows:
            pct = f" ({rc.rel * 100:.0f}%)" if rc.status in ("bad", "round") else ""
            body.append(f"| {rc.row.label} | {_fmt(rc.student)} | {_fmt(rc.ref)} | {rc.row.unit} "
                        f"| {rc.symbol}{pct} | {rc.hint} |")
        body += ["", "---", ""]
    return "\n".join(head + ["", "---", ""] + body)


_FILL = {"ok": PatternFill("solid", fgColor="C6EFCE"),
         "round": PatternFill("solid", fgColor="FFEB9C"),
         "bad": PatternFill("solid", fgColor="FFC7CE"),
         "missing": PatternFill("solid", fgColor="FFC7CE")}
_RANK = {"ok": 0, "round": 1, "bad": 2, "missing": 2}


def annotate_workbook(src: Path, result: Result, comments: list[str] | None, out: Path) -> None:
    """Copy of the student's own file with ✅/❌ and hints in columns I/J and a 'Σχόλια' sheet.

    No solution values are written. The original file is not modified.
    """
    wb = openpyxl.load_workbook(src)  # keep the formulas
    ws = wb.worksheets[0]
    ws["I3"], ws["J3"] = "Έλεγχος", "Υπόδειξη"
    for c in ("I3", "J3"):
        ws[c].font = Font(bold=True)
    by_row: dict[int, list[RowCheck]] = {}
    for rc in result.rows:
        by_row.setdefault(int(rc.row.addr[1:]), []).append(rc)
    for rownum, rcs in by_row.items():
        worst = max(rcs, key=lambda rc: _RANK[rc.status])
        if len(rcs) == 1:
            hint = worst.hint
        else:  # rows 13/14: B and F on the same row
            hint = " ".join(f"{rc.row.label}: {rc.hint}" for rc in rcs if rc.hint)
        ws[f"I{rownum}"] = worst.symbol
        ws[f"I{rownum}"].fill = _FILL[worst.status]
        ws[f"I{rownum}"].alignment = Alignment(horizontal="center")
        ws[f"J{rownum}"] = hint
    ws.column_dimensions["I"].width = 10
    ws.column_dimensions["J"].width = 70

    cs = wb.create_sheet("Σχόλια", 0)
    cs["A1"] = "Έλεγχος 2ης εργασίας Σκυρόδεμα ΙΙ (2026-27)"
    cs["A1"].font = Font(bold=True, size=13)
    cs["A2"] = f"ΑΕΜ {result.aem} (κ = {result.k}, λ = {result.l})"
    cs["A3"] = f"Εκτίμηση: {result.verdict}"
    cs["A3"].font = Font(bold=True)
    lines = comments if comments else result.notes + result.own_errors
    cs["A5"] = "Σχόλια:"
    cs["A5"].font = Font(bold=True)
    row = 6
    for line in lines or ["Σωστά αποτελέσματα."]:
        cs[f"A{row}"] = f"• {line}"
        cs[f"A{row}"].alignment = Alignment(wrap_text=True, vertical="top")
        row += 1
    row += 1
    cs[f"A{row}"] = ("Στο φύλλο με τους υπολογισμούς, οι στήλες I και J δείχνουν τον έλεγχο κάθε "
                     "γραμμής: ✅ σωστό, ≈ μικρή διαφορά (στρογγυλοποίηση), ❌ λάθος. Μια ❌ με "
                     "«Σωστή πράξη…» σημαίνει ότι το λάθος έρχεται από προηγούμενη τιμή.")
    cs[f"A{row}"].alignment = Alignment(wrap_text=True, vertical="top")
    cs.column_dimensions["A"].width = 110
    wb.active = 0
    wb.save(out)


def moodle_feedback_name(fname: str) -> str:
    """'<name>_<id>_assignsubmission_file_<rest>' -> same prefix, 'elegxos_<rest>'."""
    m = re.match(r"^(.+?_\d+_assignsubmission_file_)(.*)$", fname)
    if not m:
        raise ValueError(f"not a Moodle submission file name: {fname}")
    return f"{m.group(1)}elegxos_{m.group(2)}"


# ---------------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------------
def _submissions(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.xlsx") if not p.name.startswith("~$"))


def main(argv: list[str]) -> int:
    if argv[:1] == ["table"]:
        build_table()
        print("written", TABLE, "for notebook sha256", notebook_fingerprint()[:12])
        return 0
    if len(argv) < 3 or argv[0] not in ("report", "feedback"):
        print(__doc__)
        return 2
    cmd, folder, out = argv[0], Path(argv[1]), Path(argv[2])
    items = [(p.name, check_workbook(p)) for p in _submissions(folder)]
    if cmd == "report":
        out.write_text(report_md(items), encoding="utf-8")
        print("written", out)
    else:
        comments = {}
        if len(argv) > 3:
            comments = json.loads(Path(argv[3]).read_text(encoding="utf-8"))
        out.mkdir(parents=True, exist_ok=True)
        zpath = out / "feedback.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, r in items:
                target = out / moodle_feedback_name(fname)
                annotate_workbook(folder / fname, r, comments.get(re.sub(r"\D", "", r.aem)),
                                  target)
                zf.write(target, target.name)
        print("written", len(items), "files and", zpath)
    for fname, r in items:
        print(f"{r.aem:>10}  κ={r.k} λ={r.l}  ❌={r.n_bad:<2}  {r.verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
