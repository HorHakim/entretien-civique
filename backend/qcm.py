"""Logique métier du QCM d'entraînement à l'entretien civique.

Ce module ne dépend pas de Streamlit : il ne fait que charger les données
(bank.json, tests.json), mélanger les propositions de façon déterministe et
corriger un test. Toute la gestion de l'interface et de l'état de session
(session_state) reste dans app.py.
"""
import json
import random
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK_PATH = ROOT / "bank.json"
TESTS_PATH = ROOT / "tests.json"

SEUIL_REUSSITE = 0.8  # 80 % de bonnes réponses pour valider l'examen


@lru_cache(maxsize=1)
def load_bank():
    """Charge bank.json et renvoie un dict {id: question}."""
    with open(BANK_PATH, encoding="utf-8") as f:
        bank = json.load(f)
    return {q["id"]: q for q in bank}


@lru_cache(maxsize=1)
def load_tests():
    """Charge tests.json et renvoie un dict {test_id (int): [ids...]}."""
    with open(TESTS_PATH, encoding="utf-8") as f:
        tests = json.load(f)
    return {int(k): v for k, v in tests.items()}


def list_test_ids():
    """Liste triée des numéros de test disponibles (1 à 7)."""
    return sorted(load_tests().keys())


def get_test_questions(test_id):
    """Renvoie la liste des questions (dicts complets) d'un test, dans l'ordre de tests.json."""
    bank = load_bank()
    ids = load_tests()[test_id]
    return [bank[i] for i in ids]


def shuffled_options(question, seed):
    """Mélange déterministe (bonne réponse + 3 distracteurs) selon `seed`.

    Appeler une seule fois par question/session et stocker le résultat dans
    st.session_state : ne jamais rappeler cette fonction à chaque re-render
    avec un seed différent, sinon l'ordre changerait sous les yeux de l'utilisateur.
    """
    options = [question["bonne_reponse"], *question["distracteurs"]]
    random.Random(seed).shuffle(options)
    return options


def grade(question_ids, given_answers):
    """Corrige un test.

    - question_ids : liste des ids des 40 questions, dans l'ordre du test.
    - given_answers : dict {id: réponse donnée (texte)}.

    Renvoie un dict avec le score, le pourcentage, la réussite du seuil de 80 %,
    la répartition par thème et le détail de chaque question (pour la revue).
    """
    bank = load_bank()
    total = len(question_ids)
    correct_count = 0
    by_theme = {}
    details = []

    for qid in question_ids:
        q = bank[qid]
        given = given_answers.get(qid)
        is_correct = given == q["bonne_reponse"]
        if is_correct:
            correct_count += 1

        theme_stats = by_theme.setdefault(q["theme"], {"correct": 0, "total": 0})
        theme_stats["total"] += 1
        if is_correct:
            theme_stats["correct"] += 1

        details.append(
            {
                "id": qid,
                "theme": q["theme"],
                "question": q["question"],
                "bonne_reponse": q["bonne_reponse"],
                "reponse_donnee": given,
                "est_correct": is_correct,
            }
        )

    percentage = correct_count / total if total else 0.0
    wrong = [d for d in details if not d["est_correct"]]

    return {
        "score": correct_count,
        "total": total,
        "percentage": percentage,
        "reussi": percentage >= SEUIL_REUSSITE,
        "by_theme": by_theme,
        "details": details,
        "wrong": wrong,
    }
