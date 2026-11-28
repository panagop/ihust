"""Self-check of Σκυρόδεμα ΙΙ assignment 2 (2026-27). Shows ✅/❌ and hints, no solution values."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, for tools.grading
from tools.grading import test2_2026 as chk  # noqa: E402

st.title("Έλεγχος 2ης εργασίας")
st.write(
    "Φορτία, συνεργαζόμενο πλάτος, ιδιοπερίοδος και σεισμική δύναμη. "
    "Ανέβασε το αρχείο Excel της εργασίας σου (το πρότυπο της εκφώνησης, με το ΑΕΜ στο "
    "κελί A2). Ο έλεγχος δείχνει ποιες τιμές είναι σωστές, όχι τις σωστές τιμές."
)
st.caption("Το αρχείο δεν αποθηκεύεται: ελέγχεται στη μνήμη και διαγράφεται.")

up = st.file_uploader("Αρχείο εργασίας (.xlsx)", type=["xlsx"])
if up is None:
    st.stop()

try:
    with st.spinner("Γίνεται ο έλεγχος…"):
        res = chk.check_workbook(up.getvalue())
except chk.TemplateError as exc:
    st.error(str(exc))
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("ΑΕΜ", res.aem)
c2.metric("κ", res.k)
c3.metric("λ", res.l)

msg = f"{res.verdict}: {res.n_bad} τιμές θέλουν διόρθωση." if res.n_bad else "Όλες οι τιμές είναι σωστές."
{"Σωστή": st.success, "Σχεδόν σωστή": st.warning}.get(res.verdict, st.error)(msg)

if res.notes or res.own_errors:
    st.subheader("Σχόλια")
    st.markdown("\n".join(f"- {x}" for x in res.notes + res.own_errors))

st.subheader("Έλεγχος ανά γραμμή")
st.caption("✅ σωστό · ≈ μικρή διαφορά (στρογγυλοποίηση) · ❌ λάθος. "
           "«Σωστή πράξη…» σημαίνει ότι το λάθος έρχεται από προηγούμενη τιμή.")
for section in chk.SECTIONS:
    rows = [rc for rc in res.rows if rc.row.section == section]
    bad = sum(rc.status in ("bad", "missing") for rc in rows)
    label = f"{section}  ·  " + (f"❌ {bad}" if bad else "✅")
    with st.expander(label, expanded=bad > 0):
        df = pd.DataFrame({
            "Κελί": [rc.row.addr for rc in rows],
            "Μέγεθος": [rc.row.label for rc in rows],
            "Η τιμή σου": [rc.student for rc in rows],
            "Μονάδα": [rc.row.unit for rc in rows],
            "Έλεγχος": [rc.symbol for rc in rows],
            "Υπόδειξη": [rc.hint for rc in rows],
        })
        st.dataframe(df, hide_index=True, use_container_width=True)
