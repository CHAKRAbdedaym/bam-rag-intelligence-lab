# Installer le projet sur un autre ordinateur

Auteur du dépôt : **CHAKRAbdedaym**.

## Récupérer le code

Le dépôt est public et peut être cloné en HTTPS sans compte GitHub. Les clés Gemini, journaux privés, modèles et volumes de bases de données de l’auteur ne sont pas fournis. Utilisez votre propre configuration sur votre ordinateur.

```bash
git clone https://github.com/CHAKRAbdedaym/bam-rag-intelligence-lab.git
cd bam-rag-intelligence-lab
```

Une archive source peut être décompressée dans un dossier de votre choix. Les fichiers scientifiques d’exemple décrivent des mesures historiques sur la machine d’origine ; ils ne prouvent pas que votre installation dispose déjà des index.

## Prérequis

Docker Engine avec Docker Compose, ou Docker Desktop avec intégration WSL2 sous Windows. Le script utilise Bash et curl : sous Windows, l’exécuter dans WSL2. Une connexion réseau est nécessaire pour construire les images et télécharger le modèle public au premier usage. Prévoir plusieurs gigaoctets libres pour les images, les poids, les six index et leur cache ; l’indexation CPU complète peut prendre longtemps. Le mode local n’exige aucune clé Gemini pour effectuer la recherche vectorielle.

## Démarrer

```bash
./scripts/start-docker.sh
```

Le script crée .env depuis .env.example s’il manque, crée le volume Redis persistant et démarre les six services. Alternative manuelle :

```bash
cp .env.example .env
docker volume create bam-rag-redis
docker compose up -d --build
docker compose ps
```

Ouvrir http://127.0.0.1:3000 et http://127.0.0.1:8000/docs. La route http://127.0.0.1:8000/api/v1/readiness doit indiquer des dépendances opérationnelles. Les ports restent locaux ; aucune exposition publique n’est configurée.

## PDF, index et évaluation

Le PDF fourni figure dans data/sources/ et correspond à l’édition fin 2023. L’extraction complète est créée automatiquement lors de la première ingestion, y compris lorsque l’indexation porte seulement sur un sous-ensemble. Le PDF est conservé intact.

Depuis les paramètres, commencer par un index sur 30 pages. Le premier chargement télécharge le modèle public intfloat/multilingual-e5-base à la révision figée. Les six collections sont calculées localement : fixe/récursif/sémantique, chacun en original/enrichi. Le démarrage des conteneurs ne lance pas d’indexation automatiquement.

Pour le corpus complet, demander 1268 pages après le contrôle initial. Conserver le worker actif pendant le traitement ; ne pas exécuter de nouvelle reconstruction Docker en pleine indexation. Le cache permet une reprise après interruption, selon DEPLOYMENT.md.

Les questions et références sont fournies dans experiments/reviewed-questions.json et experiments/reviewed-diversity-v2.json. Leur import est décrit dans les scripts seed_reviewed_questions.py et extend_reviewed_dataset.py et exige les dépendances Python locales ainsi que PostgreSQL démarré. Elles sont relues par agent, sans validation humaine indépendante. Les challenges non validés ne sont pas des négatifs certifiés. Les volumes PostgreSQL/Qdrant/Redis et les caches de la machine d’origine ne sont pas inclus dans Git : vos index et vos résultats doivent être générés ou transférés séparément.

## Gemini facultatif

Créer .env.local uniquement sur votre ordinateur et y renseigner votre propre GEMINI_API_KEY. Ne jamais copier la clé personnelle de l’auteur, ni committer ce fichier. Vérifier les quotas et la gratuité du compte avant toute génération ; aucune facturation n’est activée par le projet. Après avoir vérifié qu’aucun traitement utile n’est actif, recréer le backend et le worker pour charger la nouvelle configuration : `docker compose up -d --no-deps --no-build --force-recreate backend worker`. Un simple redémarrage ne recharge pas les variables injectées à la création des conteneurs. Ne pas interrompre une indexation en cours.

Sans clé, la recherche, les sources, le PDF, la comparaison sans génération et l’évaluation du retrieval restent disponibles.

## Arrêt et conservation

```bash
docker compose stop
# Pour reprendre sans reconstruire :
docker compose start
```

Les volumes conservent les bases. Ne pas utiliser docker compose down -v pour résoudre une panne : cette option effacerait des données. Les étapes de diagnostic et de reprise du même job figurent dans DEPLOYMENT.md. Aucun script de démarrage ne doit être considéré comme une validation scientifique de votre nouvelle installation ; contrôler les services et réaliser un premier parcours.

### Importer le dataset fourni sans installer Python sur l’hôte

Après le démarrage Docker, depuis la racine du projet dans Bash/WSL2 :

```bash
docker compose run --rm --no-deps \
  -e PYTHONPATH=/app \
  -v "$PWD/scripts:/app/scripts:ro" \
  -v "$PWD/experiments:/app/experiments:ro" \
  backend python scripts/import_evaluation_dataset.py
```

Le script vérifie l’empreinte du PDF, les pages, les offsets et les passages avant d’importer 65 questions positives et deux défis non validés. Il conserve les statuts de revue agent. Il peut préparer l’extraction brute complète si nécessaire, sans lancer d’indexation ni d’appel Gemini. Une seconde exécution met à jour les mêmes identifiants au lieu de dupliquer les questions.

## Analyse multi-agents

Ouvrir `/multiagent` pour poser une question et `/multiagent/evaluation` pour comparer un assistant seul et cinq agents. Le rapport [rep/final.md](../rep/final.md) décrit les étapes, tests et limitations. Les analyses locales de la machine de l’auteur ne sont pas restaurées par le clonage. Les refus et indisponibilités Google restent possibles ; les preuves historiques distinguent génération réelle, simulation logicielle et validation documentaire incomplète.
