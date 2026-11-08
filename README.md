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

Pour une installation sur un autre PC, suivre [le guide de votre ami](docs/INSTALLATION_AMI.md). Le dépôt privé ne contient aucune clé Gemini, aucun modèle téléchargé ni volume de base de données. Le PDF source et le dataset relu sont fournis ; les index peuvent être reconstruits localement. Les [résultats scientifiques complets](docs/SCIENTIFIC_RESULTS.md) distinguent mesures réelles et limites d’annotation.

Hybrid : quatrième assistant, fusion RRF des trois index existants, comparaison à quatre et scores scientifiques /100. Les deux modes Hybrid ont été évalués sur les 65 questions : 130 nouvelles mesures, sans réindexation. Historique corrigé et testé sur les quatre assistants. Voir [la méthode, les résultats et les limites](docs/HYBRID_RAG.md).

Comparaison pédagogique : score individuel à K variable, référence attendue et conclusion par question, benchmark K=5 séparé. Contexte Gemini structuré et citations limitées aux passages transmis. Voir [la méthode et les preuves](docs/COMPARISON_AND_GROUNDING.md).
