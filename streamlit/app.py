"""ihust Streamlit app: course tools for students (entry point)."""
import streamlit as st


def home():
    st.title("Σκυρόδεμα ΙΙ: εργαλεία για τις εργασίες")
    st.write(
        "Επίλεξε από το μενού αριστερά τον έλεγχο της εργασίας που θέλεις. "
        "Ανεβάζεις το αρχείο Excel της εργασίας σου και βλέπεις αμέσως ποιες τιμές "
        "είναι σωστές και ποιες χρειάζονται διόρθωση."
    )
    st.caption("Τα αρχεία δεν αποθηκεύονται: ελέγχονται στη μνήμη και διαγράφονται.")


pg = st.navigation([
    st.Page(home, title="Αρχική", icon="🏠", default=True),
    st.Page("views/elegxos_ergasias_2.py", title="Έλεγχος 2ης εργασίας", icon="✅"),
])
pg.run()
