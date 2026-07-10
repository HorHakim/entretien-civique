# Prompt pour Claude Code

Crée une application web Streamlit (Python) qui simule le QCM de l'examen civique de naturalisation française, à des fins d'entraînement.

## Données source

Le fichier `questions.json` (fourni dans ce dossier, à la racine du projet) contient 258 entrées de la forme :

```json
{ "theme": "Principes et valeurs de la République", "question": "...", "bonne_reponse": "..." }
```

Les 5 thèmes sont : Principes et valeurs de la République, Système institutionnel et politique, Droits et devoirs, Histoire, géographie et culture, Vivre dans la société française.

## Étape 1 : générer la banque de questions enrichie

Écris d'abord un script `build_bank.py` qui lit `questions.json` et produit `bank.json`. Pour chaque question, tu dois toi-même rédiger 3 mauvaises réponses (distracteurs) et les inscrire dans `bank.json`. Ne génère PAS les distracteurs à l'exécution de l'app : ils doivent être écrits en dur dans `bank.json` pour être stables et de qualité.

Exigences sur les distracteurs, c'est le cœur de la difficulté du test :
- Ils doivent être plausibles et porter à confusion, jamais absurdes ou éliminables d'un coup d'œil.
- Pour les dates : dates proches ou historiquement liées (ex. bonne réponse 1905 → distracteurs 1901, 1889, 1946 ; bonne réponse 1962 → 1958, 1965, 1968).
- Pour les chiffres : valeurs voisines crédibles (ex. 101 départements → 96, 100, 103 ; mandat de 5 ans → 4, 6, 7 ans).
- Pour les personnes : personnages de la même époque ou du même domaine (ex. Jules Ferry → Jean Jaurès, Victor Hugo, Léon Gambetta ; Delacroix → Géricault, David, Courbet).
- Pour les lieux et institutions : entités du même type (ex. le préfet → le maire, le président du conseil départemental, le recteur ; Strasbourg → Bruxelles, Luxembourg, Francfort).
- Pour les définitions : formulations proches mais fausses sur un point précis (portée, condition, exception).
- Jamais deux réponses vraies : vérifie que chaque distracteur est réellement faux par rapport à la bonne réponse.
- Homogénéité de forme : les 4 propositions doivent avoir une longueur et un style comparables, pour que la bonne réponse ne se repère pas à sa longueur.

Structure de `bank.json` :

```json
{ "id": 1, "theme": "...", "question": "...", "bonne_reponse": "...", "distracteurs": ["...", "...", "..."] }
```

## Étape 2 : répartir les questions en 7 tests de 40

Toutes les 258 questions doivent être couvertes par les 7 tests. 7 × 40 = 280, donc 22 questions apparaîtront dans deux tests : choisis-les parmi les notions les plus importantes (laïcité, symboles de la République, institutions, dates clés). La répartition doit être fixe et déterministe (seed fixe), mélangée entre les thèmes, et stockée dans `bank.json` ou un fichier `tests.json` (liste des ids par test), pas recalculée à chaque lancement.

## Étape 3 : l'application Streamlit (`app.py`)

Parcours utilisateur :
1. **Écran d'accueil** : titre, courte explication, choix du test (Test 1 à Test 7) et bouton « Commencer ». Afficher pour chaque test s'il a déjà été passé dans la session et le dernier score obtenu.
2. **Passage du test** : une question à la fois, avec un indicateur de progression (« Question 12/40 », barre de progression, thème de la question affiché). Les 4 propositions sont affichées dans un ordre aléatoire mais stable pour une même session (mélangées une fois au démarrage du test, pas à chaque re-render Streamlit). Réponse par boutons radio + bouton « Valider ». Pas de retour en arrière, pas de chronomètre.
3. **Écran de résultats** à la fin du test :
   - Score sur 40 et pourcentage, avec un message selon le niveau (l'examen réel exige 80 % de bonnes réponses : indiquer clairement si ce seuil est atteint).
   - Répartition du score par thème.
   - **Revue complète des erreurs** : pour chaque question ratée, afficher la question, la réponse donnée par l'utilisateur (en rouge), la bonne réponse (en vert). Prévoir aussi un expander optionnel pour revoir l'ensemble des 40 questions.
   - Boutons « Recommencer ce test » et « Retour à l'accueil ».

Contraintes techniques :
- Gérer tout l'état avec `st.session_state` (test en cours, index de question, réponses données, ordre des propositions). Attention aux pièges classiques de Streamlit : le script se ré-exécute à chaque interaction, donc ne jamais remélanger les propositions ni retirer une question au re-render.
- Code dans un seul fichier `app.py`, plus `bank.json` (et `tests.json` le cas échéant). Pas de base de données.
- Interface en français, sobre et lisible, utilisable sur mobile. Tu peux utiliser un peu de CSS via `st.markdown` pour soigner les cartes de questions, mais reste léger.
- Fournir un `requirements.txt` (streamlit uniquement) et un court `README.md` avec la commande de lancement (`streamlit run app.py`).

## Vérifications avant de conclure

- `bank.json` contient exactement 258 questions, chacune avec exactement 3 distracteurs distincts entre eux et distincts de la bonne réponse.
- Chaque test contient exactement 40 questions et l'union des 7 tests couvre les 258 ids.
- Lance l'app localement et vérifie qu'un test complet peut être passé de bout en bout et que l'écran d'erreurs s'affiche correctement.
