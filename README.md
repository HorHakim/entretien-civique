# QCM Entretien civique

Application Streamlit d'entraînement au QCM de l'examen civique de naturalisation française.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Lancement

```bash
streamlit run app.py
```

## Structure du projet

- `questions.json` — 258 questions sources (thème, question, bonne réponse).
- `distracteurs.json` — 3 distracteurs rédigés à la main pour chaque question, dans le même ordre que `questions.json`.
- `build_bank.py` — fusionne `questions.json` et `distracteurs.json` en `bank.json`, puis calcule la répartition en 7 tests de 40 questions (`tests.json`). Déjà exécuté ; à relancer uniquement si `distracteurs.json` ou `questions.json` changent :
  ```bash
  python3 build_bank.py
  ```
- `bank.json` / `tests.json` — données générées, utilisées par l'application.
- `backend/qcm.py` — logique métier pure (chargement des données, mélange déterministe des propositions, correction), sans dépendance à Streamlit.
- `app.py` — interface Streamlit (accueil, passage du test, résultats), qui s'appuie uniquement sur `backend/qcm.py`.
