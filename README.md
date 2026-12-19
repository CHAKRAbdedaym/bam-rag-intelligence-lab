# BAM RAG Intelligence Lab
Plateforme académique locale d'étude du découpage et de la contextualisation du recueil BAM, édition fin 2023.

**État : application fonctionnelle avec limitations. Six index complets et expériences A/B/C/D vérifiés ; génération Gemini réelle vérifiée sur une question avec citations ; revue humaine indépendante non réalisée.** Consulter [le suivi](docs/PROGRESS.md) et [les vérifications](docs/FINAL_VERIFICATION.md) avant toute utilisation scientifique.

Stack : Next.js/React/TypeScript, FastAPI, PostgreSQL, SQLAlchemy/Alembic, Qdrant, Redis/RQ, PyMuPDF, Sentence Transformers et Google GenAI.

Installation et démarrage : [guide](docs/DEPLOYMENT.md). Vérification : `./scripts/verify.sh`.
PDF fourni dans `data/sources/`. L'indexation est explicite depuis les paramètres ; aucune donnée fictive n'alimente le tableau de bord.

Documentation : [architecture](docs/ARCHITECTURE.md), [pipeline](docs/RAG_PIPELINE.md), [chunking](docs/CHUNKING_METHODS.md), [métadonnées](docs/METADATA.md), [évaluation](docs/EVALUATION.md), [API](docs/API.md).

Références techniques consultées : [Google GenAI](https://googleapis.github.io/python-genai/index.html), [Sentence Transformers](https://www.sbert.net/docs/package_reference/sentence_transformer/model.html).

Démarrage Docker avec les dépendances déjà présentes dans ce workspace :

```bash
docker volume create bam-rag-redis
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --no-build
```

Frontend : http://localhost:3000 · API : http://localhost:8000/docs. Aucun déploiement public.
Les six services Docker et un vrai job worker ont été vérifiés ; les six index complets sont terminés.

Le PDF de 1268 pages a été extrait. Les six index complets sont audités : 4565 chunks fixes, 4635 récursifs et 4853 sémantiques par mode. Les expériences complètes portent sur 65 questions et 390 lignes par protocole vectoriel/hiérarchique. Le traitement original est terminé ; son état reste consultable :

```bash
curl --fail http://127.0.0.1:8000/api/v1/jobs/8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64
```

Contrôles ciblés : `PYTHONPATH=backend .venv/bin/python -m pytest backend/tests -q`, `.venv/bin/python scripts/audit_real_provenance.py --pages 30`, puis les scripts `browser_*_check.py`. Ces derniers exigent Chromium/Playwright et les services démarrés ; les scénarios synthétiques sont identifiés dans leurs résultats. Une grille déclarative d’évaluation des réponses complète les métriques de retrieval ; elle ne remplace pas une annotation indépendante. Gemini réel : modèle `gemini-3.6-flash`, streaming et citation loi 40-17/article 6/page 21 vérifiés dans Chromium. Voir [le diagnostic](docs/GEMINI_DIAGNOSTIC.md).

Présentation au professeur : [guide académique](docs/GUIDE_ACADEMIQUE.md), définitions et distinctions entre découpage, métadonnées, recherche hiérarchique et qualité des réponses.

## Auteur et partage

Auteur : **CHAKRAbdedaym**.

Pour une installation sur un autre PC, suivre [le guide de votre ami](docs/INSTALLATION_AMI.md). Le dépôt public ne contient aucune clé Gemini, aucun modèle téléchargé ni volume de base de données. Le PDF source et le dataset relu sont fournis ; les index peuvent être reconstruits localement. Les [résultats scientifiques complets](docs/SCIENTIFIC_RESULTS.md) distinguent mesures réelles et limites d’annotation.

Hybrid : quatrième assistant, fusion RRF des trois index existants, comparaison à quatre et scores scientifiques /100. Les deux modes Hybrid ont été évalués sur les 65 questions : 130 nouvelles mesures, sans réindexation. Historique corrigé et testé sur les quatre assistants. Voir [la méthode, les résultats et les limites](docs/HYBRID_RAG.md).

Comparaison pédagogique : score individuel à K variable, référence attendue et conclusion par question, benchmark K=5 séparé. Contexte Gemini structuré et citations limitées aux passages transmis. Voir [la méthode et les preuves](docs/COMPARISON_AND_GROUNDING.md).

## Phase 2 — analyse multi-agents

Ouvrir `/multiagent` pour une analyse avec un principal et quatre contrôleurs, ou `/multiagent/evaluation` pour les expériences appariées.

Pour commencer simplement : ouvrez http://localhost:3000/multiagent, saisissez votre question puis cliquez sur **Lancer l’analyse**. **Utiliser un exemple** remplit la question sans appeler Gemini. Les paramètres et l’historique sont repliés ; les sources et vérifications se consultent sous la réponse. La page **Comparer les résultats** sert à tester les deux configurations sur un scénario, pas à poser une question libre. Un ancien essai en erreur reste conservé ; **Réessayer cette question** crée un nouvel essai. Une réponse provisoire n’est pas une réponse validée.

 L’interface conserve les versions, contrôles, remarques, preuves PDF, logs JSONL et une matrice de décision. Les quatre assistants et benchmarks de retrieval restent indépendants.

Cette phase réutilise PostgreSQL, Redis/RQ et les six index existants ; aucune réindexation n’est requise. Les journaux privés persistent dans `data/agent_logs/` et les expériences locales dans `data/multiagent_experiments/`, tous deux exclus de Git. Les schémas et routes sont documentés dans OpenAPI.

Rapport détaillé de reprise : [rep/final.md](rep/final.md).

Documentation : [architecture](docs/MULTIAGENT_ARCHITECTURE.md), [boucle et statuts](docs/MULTIAGENT_WORKFLOW.md), [évaluation](docs/MULTIAGENT_EVALUATION.md), [optimisation](docs/MULTIAGENT_OPTIMIZATION.md). La validation est logicielle et automatisée, jamais une certification juridique indépendante.

```sh
# Images locales déjà construites
docker compose up -d
# Tests logiciels (Gemini simulé explicitement)
PYTHONPATH=backend:. OMP_NUM_THREADS=2 HF_HUB_OFFLINE=1 .venv/bin/pytest backend/tests -q
# Expérience fournisseur réelle : seulement sur un projet Free confirmé, sans facturation
.venv/bin/python scripts/run_multiagent_experiment.py --confirm-free-tier
# Relecture/export d'une expérience existante sans relancer les appels
.venv/bin/python scripts/run_multiagent_experiment.py --evaluation-id IDENTIFIANT
```

Les vingt scénarios sont sourcés dans le PDF et relus par agent. Si Gemini est indisponible, le banc sauvegarde un rapport partiel avec les configurations non exécutées ; aucun résultat simulé n’est ajouté aux expériences scientifiques. Le score historique de retrieval ne mesure pas cette phase.
