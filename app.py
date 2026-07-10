"""Interface Streamlit du QCM d'entraînement à l'entretien civique.

Ce fichier ne contient que l'UI et la gestion de st.session_state.
Toute la logique (chargement des questions, mélange des options, correction)
est déléguée au module backend.qcm.
"""
import random

import streamlit as st

from backend import qcm

st.set_page_config(page_title="QCM Entretien civique", page_icon="🇫🇷", layout="centered")

CSS = """
<style>
.qc-card {
    background: rgba(128,128,128,0.08);
    border: 1px solid rgba(128,128,128,0.3);
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 1rem;
    color: inherit;
}
.qc-badge {
    display: inline-block;
    background: #2b6cb0;
    color: white;
    font-size: 0.78rem;
    font-weight: 600;
    padding: 0.15rem 0.6rem;
    border-radius: 999px;
    margin-bottom: 0.6rem;
}
.qc-question {
    font-size: 1.15rem;
    font-weight: 600;
    margin-bottom: 0.2rem;
    color: inherit;
}
.qc-correct {
    color: #2f9e44;
    font-weight: 600;
}
.qc-incorrect {
    color: #e03131;
    font-weight: 600;
}
@media (prefers-color-scheme: dark) {
    .qc-correct { color: #51cf66; }
    .qc-incorrect { color: #ff6b6b; }
}
.qc-review-block {
    border-left: 3px solid rgba(128,128,128,0.3);
    padding-left: 0.8rem;
    margin-bottom: 1rem;
    color: inherit;
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def init_state():
    st.session_state.setdefault("screen", "home")
    st.session_state.setdefault("historique", {})
    st.session_state.setdefault("current_test_id", None)
    st.session_state.setdefault("question_ids", [])
    st.session_state.setdefault("current_index", 0)
    st.session_state.setdefault("given_answers", {})
    st.session_state.setdefault("options_cache", {})
    st.session_state.setdefault("session_seed", 0)
    st.session_state.setdefault("last_result", None)


def start_test(test_id):
    st.session_state.current_test_id = test_id
    st.session_state.question_ids = [q["id"] for q in qcm.get_test_questions(test_id)]
    st.session_state.current_index = 0
    st.session_state.given_answers = {}
    st.session_state.options_cache = {}
    st.session_state.session_seed = random.randint(0, 10**9)
    st.session_state.last_result = None
    st.session_state.screen = "test"


def go_home():
    st.session_state.screen = "home"


def render_home():
    st.title("🇫🇷 QCM Entretien civique")
    st.write(
        "Entraînez-vous au QCM de l'examen civique de naturalisation française. "
        "Chaque test comporte 40 questions couvrant les 5 thèmes de l'examen. "
        "L'examen réel exige **80 % de bonnes réponses**."
    )
    st.divider()

    test_ids = qcm.list_test_ids()
    for test_id in test_ids:
        with st.container(border=True):
            cols = st.columns([3, 2])
            with cols[0]:
                st.subheader(f"Test {test_id}")
                historique = st.session_state.historique.get(test_id)
                if historique:
                    statut = "✅ Réussi" if historique["reussi"] else "❌ Non réussi"
                    st.caption(
                        f"Déjà passé — {statut} — score : "
                        f"{historique['score']}/{historique['total']} "
                        f"({historique['percentage'] * 100:.0f} %)"
                    )
                else:
                    st.caption("Pas encore passé dans cette session.")
            with cols[1]:
                st.write("")
                if st.button("Commencer", key=f"start_{test_id}", use_container_width=True):
                    start_test(test_id)
                    st.rerun()


def render_test():
    test_id = st.session_state.current_test_id
    question_ids = st.session_state.question_ids
    total = len(question_ids)
    idx = st.session_state.current_index
    qid = question_ids[idx]
    bank = qcm.load_bank()
    question = bank[qid]

    if qid not in st.session_state.options_cache:
        seed = st.session_state.session_seed * 1000 + qid
        st.session_state.options_cache[qid] = qcm.shuffled_options(question, seed)
    options = st.session_state.options_cache[qid]

    st.progress(idx / total)
    st.caption(f"Test {test_id} — Question {idx + 1}/{total}")

    st.markdown(
        f"""<div class="qc-card">
        <span class="qc-badge">{question['theme']}</span>
        <div class="qc-question">{question['question']}</div>
        </div>""",
        unsafe_allow_html=True,
    )

    choice = st.radio(
        "Choisissez votre réponse :",
        options,
        index=None,
        key=f"radio_{st.session_state.session_seed}_{qid}",
    )

    if st.button("Valider", type="primary", disabled=choice is None):
        st.session_state.given_answers[qid] = choice
        if idx + 1 == total:
            result = qcm.grade(question_ids, st.session_state.given_answers)
            st.session_state.last_result = result
            st.session_state.historique[test_id] = {
                "score": result["score"],
                "total": result["total"],
                "percentage": result["percentage"],
                "reussi": result["reussi"],
            }
            st.session_state.screen = "results"
        else:
            st.session_state.current_index += 1
        st.rerun()


def render_results():
    result = st.session_state.last_result
    test_id = st.session_state.current_test_id

    st.title(f"Résultats — Test {test_id}")

    pct = result["percentage"] * 100
    if result["reussi"]:
        st.success(f"✅ Score : {result['score']}/{result['total']} ({pct:.0f} %) — seuil de 80 % atteint, bravo !")
    else:
        st.error(
            f"❌ Score : {result['score']}/{result['total']} ({pct:.0f} %) — "
            "seuil de 80 % non atteint, continuez à vous entraîner."
        )

    st.subheader("Répartition par thème")
    for theme, stats in result["by_theme"].items():
        theme_pct = stats["correct"] / stats["total"] if stats["total"] else 0
        st.write(f"**{theme}** — {stats['correct']}/{stats['total']}")
        st.progress(theme_pct)

    st.divider()
    st.subheader("Revue des erreurs")
    if not result["wrong"]:
        st.write("Aucune erreur, excellent travail !")
    else:
        for d in result["wrong"]:
            st.markdown(
                f"""<div class="qc-review-block">
                <span class="qc-badge">{d['theme']}</span>
                <div class="qc-question">{d['question']}</div>
                <div>Votre réponse : <span class="qc-incorrect">{d['reponse_donnee'] or '(aucune réponse)'}</span></div>
                <div>Bonne réponse : <span class="qc-correct">{d['bonne_reponse']}</span></div>
                </div>""",
                unsafe_allow_html=True,
            )

    with st.expander("Revoir les 40 questions"):
        for d in result["details"]:
            icone = "✅" if d["est_correct"] else "❌"
            st.markdown(
                f"""<div class="qc-review-block">
                <span class="qc-badge">{d['theme']}</span>
                <div class="qc-question">{icone} {d['question']}</div>
                <div>Votre réponse : <span class="{'qc-correct' if d['est_correct'] else 'qc-incorrect'}">{d['reponse_donnee'] or '(aucune réponse)'}</span></div>
                <div>Bonne réponse : <span class="qc-correct">{d['bonne_reponse']}</span></div>
                </div>""",
                unsafe_allow_html=True,
            )

    st.divider()
    cols = st.columns(2)
    with cols[0]:
        if st.button("🔁 Recommencer ce test", use_container_width=True):
            start_test(test_id)
            st.rerun()
    with cols[1]:
        if st.button("🏠 Retour à l'accueil", use_container_width=True):
            go_home()
            st.rerun()


def main():
    init_state()
    screen = st.session_state.screen
    if screen == "test":
        render_test()
    elif screen == "results":
        render_results()
    else:
        render_home()


if __name__ == "__main__":
    main()
