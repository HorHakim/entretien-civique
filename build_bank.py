"""Construit bank.json (questions + distracteurs) et tests.json (répartition en 7 tests de 40)
à partir de questions.json et distracteurs.json.

Usage : python3 build_bank.py
"""
import json
import random
from collections import defaultdict

SEED = 42

QUESTIONS_PATH = "questions.json"
DISTRACTEURS_PATH = "distracteurs.json"
BANK_PATH = "bank.json"
TESTS_PATH = "tests.json"

NB_TESTS = 7
QUESTIONS_PAR_TEST = 40

# Questions jugées les plus importantes (laïcité, symboles de la République,
# institutions clés, dates majeures) : elles seront présentes dans deux tests.
QUESTIONS_IMPORTANTES = [
    "Quelle est la devise de la République française ?",
    "Qu'est-ce que la laïcité ?",
    "Que garantit le principe de laïcité ?",
    "En quelle année la loi de séparation des Églises et de l'État a-t-elle été votée ?",
    "Selon la Constitution, la France est une République...",
    "Que signifie le mot « fraternité » dans la devise française ?",
    "Lesquels sont des symboles officiels de la République française ?",
    "Que commémore la fête nationale ?",
    "Quel est le rôle du Président de la République ?",
    "Quelle est la durée du mandat du Président de la République française ?",
    "Comment est désigné le Premier ministre ?",
    "Qui vote les lois ?",
    "La séparation des pouvoirs est un principe fondamental. Quels sont les trois pouvoirs concernés ?",
    "Combien y a-t-il de départements en France ?",
    "Qui représente l'État dans un département ?",
    "Quelles sont les fonctions du maire ?",
    "En quelle année a débuté la Révolution française ?",
    "Quand a eu lieu la Seconde Guerre mondiale ?",
    "Depuis quand les Français élisent-ils le président de la République au suffrage universel direct ?",
    "Pourquoi l'année 1958 est-elle importante pour la France ?",
    "Que dit l'article 1er de la Constitution française ?",
    "Que dit la loi de 1905 ?",
]


def build_bank():
    with open(QUESTIONS_PATH, encoding="utf-8") as f:
        questions = json.load(f)
    with open(DISTRACTEURS_PATH, encoding="utf-8") as f:
        distracteurs = json.load(f)

    assert len(questions) == len(distracteurs), (
        f"questions.json a {len(questions)} entrées, distracteurs.json en a {len(distracteurs)}"
    )

    bank = []
    for i, (q, d) in enumerate(zip(questions, distracteurs)):
        ds = d["distracteurs"]
        assert len(ds) == 3, f"question {i + 1}: il faut exactement 3 distracteurs, trouvé {len(ds)}"
        assert len(set(ds)) == 3, f"question {i + 1}: distracteurs en doublon : {ds}"
        assert q["bonne_reponse"] not in ds, f"question {i + 1}: un distracteur == bonne_reponse"
        bank.append(
            {
                "id": i + 1,
                "theme": q["theme"],
                "question": q["question"],
                "bonne_reponse": q["bonne_reponse"],
                "distracteurs": ds,
            }
        )

    with open(BANK_PATH, "w", encoding="utf-8") as f:
        json.dump(bank, f, ensure_ascii=False, indent=2)

    print(f"bank.json écrit : {len(bank)} questions")
    return bank


def build_theme_sequence(bank, rng):
    """Renvoie la liste des 258 ids, interclassée entre les 5 thèmes de façon proportionnelle
    (chaque thème est réparti uniformément sur toute la séquence, pas seulement au début)."""
    par_theme = defaultdict(list)
    for q in bank:
        par_theme[q["theme"]].append(q["id"])
    for ids in par_theme.values():
        rng.shuffle(ids)

    positions = []
    for ids in par_theme.values():
        n = len(ids)
        for rank, qid in enumerate(ids):
            # position fractionnaire dans [0, 1) : répartit ce thème uniformément sur toute la séquence
            positions.append(((rank + 0.5) / n, rng.random(), qid))

    positions.sort(key=lambda p: (p[0], p[1]))
    return [qid for _, _, qid in positions]


def try_build_tests(bank, seed):
    rng = random.Random(seed)
    id_to_text = {q["id"]: q["question"] for q in bank}
    text_to_id = {q["question"]: q["id"] for q in bank}

    missing = [t for t in QUESTIONS_IMPORTANTES if t not in text_to_id]
    assert not missing, f"Questions importantes introuvables dans bank.json : {missing}"
    ids_importants = [text_to_id[t] for t in QUESTIONS_IMPORTANTES]
    assert len(set(ids_importants)) == len(ids_importants), "doublons dans QUESTIONS_IMPORTANTES"

    nb_doublons = len(ids_importants)  # 22
    total_slots = NB_TESTS * QUESTIONS_PAR_TEST  # 280
    total_ids = len(bank)  # 258
    assert total_slots - total_ids == nb_doublons, (
        "le nombre de questions importantes ne correspond pas au nombre de doublons nécessaires"
    )

    # Répartit les 22 doublons entre les 7 tests, le plus uniformément possible.
    base_par_test = nb_doublons // NB_TESTS
    reste = nb_doublons % NB_TESTS
    doublons_par_test = [base_par_test + (1 if i < reste else 0) for i in range(NB_TESTS)]
    rng.shuffle(doublons_par_test)
    tailles_base = [QUESTIONS_PAR_TEST - d for d in doublons_par_test]
    assert sum(tailles_base) == total_ids

    sequence = build_theme_sequence(bank, rng)

    tests = []
    id_test_origine = {}
    cursor = 0
    for i, taille in enumerate(tailles_base):
        chunk = sequence[cursor : cursor + taille]
        cursor += taille
        tests.append(list(chunk))
        for qid in chunk:
            id_test_origine[qid] = i
    assert cursor == total_ids

    pool = list(ids_importants)
    rng.shuffle(pool)
    for i, nb_slots in enumerate(doublons_par_test):
        placed = 0
        j = 0
        while placed < nb_slots:
            if j >= len(pool):
                return None  # échec, on retentera avec un autre seed
            qid = pool[j]
            if id_test_origine.get(qid) != i and qid not in tests[i]:
                tests[i].append(qid)
                pool.pop(j)
                placed += 1
            else:
                j += 1

    if pool:
        return None

    for t in tests:
        if len(t) != QUESTIONS_PAR_TEST or len(set(t)) != QUESTIONS_PAR_TEST:
            return None

    union = set()
    for t in tests:
        union.update(t)
    if union != {q["id"] for q in bank}:
        return None

    return tests


def build_tests(bank):
    for attempt in range(200):
        tests = try_build_tests(bank, SEED + attempt)
        if tests is not None:
            result = {str(i + 1): t for i, t in enumerate(tests)}
            with open(TESTS_PATH, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f"tests.json écrit (seed={SEED + attempt}) : {NB_TESTS} tests de {QUESTIONS_PAR_TEST} questions")
            return result
    raise RuntimeError("Impossible de construire une répartition valide des tests")


if __name__ == "__main__":
    bank = build_bank()
    build_tests(bank)
