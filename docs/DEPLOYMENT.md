# Installation locale
Ne pas exposer cette version sur Internet : mode mono-utilisateur local.
Préparer `.env` depuis `.env.example`. Le démarrage Docker emploie les noms des services ; le script local emploie localhost et les ports dédiés.
Python : `python -m venv .venv`, `.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu`, `.venv/bin/pip install -r backend/requirements.txt`.
Frontend : Node 22.13 ou plus récent (22.22.3 vérifié), puis `cd frontend && npm ci`. Le script local sélectionne l’installation NVM 22.22.3 lorsqu’elle existe.
Démarrage local : `./scripts/start-local.sh`. Le script attend les dépendances avant les migrations et démarre API, worker et frontend.
Docker complet : `docker volume create bam-rag-redis`, puis `docker compose up --build -d`. La migration est exécutée au démarrage du backend.
URLs prévues : http://localhost:3000 et http://localhost:8000/docs. Leur présence dans ce document ne prouve pas une vérification.
Indexation : paramètres, commencer par 20 pages. Modèle E5 téléchargé au premier usage, CPU conseillé sur la machine disponible. Une ingestion complète est coûteuse.
Gemini : renseigner GEMINI_API_KEY côté serveur uniquement. Aucun appel payant n'est autorisé automatiquement. Configurer un projet avec quota gratuit et vérifier les conditions du compte avant test réel.

## Construction locale sans retéléchargement

Le profil `docker-compose.offline.yml` utilise les archives Python de `backend/wheelhouse` et les dépendances `frontend/node_modules` comme contexte de construction additionnel. Elles sont présentes dans ce workspace, mais ignorées par Git. Python 3.13/Linux x86-64 et Node 22 ont été vérifiés.

```bash
.venv/bin/python scripts/collect_cached_wheels.py
.venv/bin/python scripts/copy_model_cache.py
docker volume create bam-rag-redis
docker compose -f docker-compose.yml -f docker-compose.offline.yml build
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --no-build
```

Cette procédure ne copie aucun jeton Hugging Face, uniquement le modèle public. Le profil fixe DATA_DIR et EMBEDDING_CACHE dans les images et utilise le modèle local sans accès HF. Sur une machine sans caches, installer d’abord les dépendances et télécharger le modèle, ou utiliser le Dockerfile réseau standard.

Après une interruption, vérifier les workers et le statut réel avant de réinscrire un job abandonné. RQ 3 représente les exécutions séparément : ne pas appeler StartedJobRegistry.remove(), non implémenté dans cette version. Les reprises effectuées sont documentées dans experiments/resume-audit.json et docker-resume.json. Ne jamais dupliquer un job vivant.

## Reprendre le traitement complet

Depuis la racine `bam-rag-lab`, vérifier d’abord `docker compose ps` et le statut du job. Tant que le worker travaille, ne pas le recréer pour déployer une modification de l’interface. Une mise à jour ciblée emploie `up -d --no-deps --no-build frontend` (ou `backend`).

```bash
.venv/bin/python scripts/resume_index.py --job 8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64
.venv/bin/python scripts/complete_local_pipeline.py --resume-job 8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64
```

La première commande ne duplique pas un job vivant. La seconde surveille le job existant et réalise contrôles et benchmark après sa réussite ; elle ne relance pas elle-même une indexation échouée. Lire `experiments/pipeline-state.json` et comparer au statut RQ réel. Ne lancer qu’un contrôleur à la fois (PID dans `experiments/pipeline-controller.pid`). Après arrêt total des services, utiliser le démarrage Docker documenté avant ces commandes. PostgreSQL, Qdrant, fichiers et Redis disposent de volumes persistants. Redis utilise le volume externe bam-rag-redis et AOF ; sa conservation après recréation a été vérifiée.

## Volume Redis explicite

Avant un premier démarrage sur une nouvelle machine : `docker volume create bam-rag-redis`. Compose référence ce volume externe, conservé indépendamment de la recréation des conteneurs. Redis démarre avec AOF et appendfsync everysec. Sur ce workspace, les données du volume anonyme préexistant ont été copiées à froid et le volume original a été conservé ; voir experiments/redis-migration.json. Ne pas supprimer ce volume pour résoudre un problème de jobs.

## Gemini : modèle et diagnostic

Modèle vérifié : `GEMINI_MODEL=gemini-3.6-flash`. Le modèle 2.5 Flash renvoie désormais 404 NOT_FOUND pour ce projet ; sa présence dans models.list ne suffit pas. Voir [GEMINI_DIAGNOSTIC.md](GEMINI_DIAGNOSTIC.md). `.env.local` surcharge `.env` dans les services backend/worker et reste ignoré par Git. Après modification de ces fichiers, redémarrer uniquement le backend avec `docker compose up -d --no-deps backend` ; actualiser le worker uniquement lorsqu’il est inactif. Un simple `docker compose restart` ne recharge pas les variables d’environnement. Aucun index n’a besoin d’être reconstruit pour changer le modèle de génération. Vérifier le plan Free et le quota dans AI Studio avant tout appel réel.
