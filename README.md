# Agent de scolarité — agent IA pour le NLP

Application web locale qui analyse un email d'étudiant, choisit une action et demande une approbation humaine avant de l'exécuter.

Rapport : [PDF](rapport/Rapport_Agent_Scolarite.pdf) · [Word](rapport/Rapport_Agent_Scolarite.docx)

![Interface](rapport/images/02-attestation-proposition.png)

## Architecture

```text
React + shadcn/ui ── HTTP / SSE ── FastAPI
                                     ├─ NLP local : spaCy, scikit-learn, embeddings
                                     ├─ Agent LangGraph : analyser → décider → chercher → approuver → exécuter
                                     ├─ LLM : Gemini, puis Groq en secours
                                     └─ SQLite + attestations PDF
```

| Étape du cours | Dans le projet |
|---|---|
| Recevoir une entrée | Texte, PDF ou TXT |
| Analyser le langage | Tokens, intention, entités, urgence, sentiment |
| Répondre ou agir | `search_rules`, `create_certificate`, `create_ticket`, `draft_reply` |
| Apprendre | Corrections d'intention, puis réentraînement du classifieur |

## Installation

Python 3.13 et Node.js 24 ont été utilisés. L'environnement Python est hors de OneDrive pour éviter sa synchronisation.

```powershell
python -m venv "$HOME\.venvs\nlp-agent"
& "$HOME\.venvs\nlp-agent\Scripts\python.exe" -m pip install -r backend\requirements.txt
& "$HOME\.venvs\nlp-agent\Scripts\python.exe" -m spacy download fr_core_news_md
cd frontend; npm install
```

Le premier lancement télécharge le modèle `intfloat/multilingual-e5-small`.

## Clés API

1. Copier `.env.example` vers `.env`.
2. Renseigner `GOOGLE_API_KEY` et/ou `GROQ_API_KEY`, puis redémarrer le backend.

Sans clé, l'application fonctionne en **mode démo** : les décisions sont simulées par des règles. Ne pas publier `.env`.

## Démarrage

```powershell
.\demarrer.ps1
```

Ouvrir ensuite http://localhost:5173.

## Tests et évaluation (depuis `backend/`)

```powershell
& "$HOME\.venvs\nlp-agent\Scripts\python.exe" -m pytest -q
& "$HOME\.venvs\nlp-agent\Scripts\python.exe" -m scripts.train
& "$HOME\.venvs\nlp-agent\Scripts\python.exe" -m scripts.run_scenarios --provider gemini
& "$HOME\.venvs\nlp-agent\Scripts\python.exe" -m scripts.run_scenarios --provider groq
```

Les scénarios s'arrêtent à la proposition et n'exécutent rien.

## Limites à mentionner dans le rapport

- 180 emails fictifs, rédigés pour le projet ; les scores ne garantissent pas les performances sur de vrais emails.
- Le meilleur classifieur est choisi avec la même validation croisée que celle qui est affichée : le score retenu est donc légèrement optimiste.
- Les entités du jeu d'entraînement suivent des gabarits, ce qui surestime les scores d'extraction.
- Le sentiment et l'urgence reposent sur des règles.
- Une seule action par email.
- L'apprentissage concerne le classifieur d'intention, pas le LLM.
- L'identité de l'expéditeur n'est pas authentifiée : l'approbation humaine reste nécessaire.
- Aucun email n'est envoyé et les attestations portent la mention « SPÉCIMEN ».
- Le contenu de l'email est envoyé à Gemini ou Groq : n'utiliser que des données fictives.
