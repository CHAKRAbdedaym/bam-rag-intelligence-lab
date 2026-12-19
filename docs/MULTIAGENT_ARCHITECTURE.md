# Phase 2 — architecture à cinq agents

La machine à états Python réutilise FastAPI, la table générique `records` de PostgreSQL, Redis/RQ, le SDK officiel Google GenAI et les six index existants. Aucune dépendance LangGraph supplémentaire n’est nécessaire. Les nouveaux types de records (`multiagent_run`, `multiagent_cancel`, `multiagent_evaluation`) sont isolés des conversations et benchmarks historiques ; le schéma SQL existant suffit, aucune migration destructive.

Les cinq rôles sont `main_synthesis_agent` (analyse initiale et révisions), `reference_verifier_agent` (références et support sémantique de chaque affirmation), `synthesis_reviewer_agent` (résolution des sous-problèmes, options et risques), `consistency_verifier_agent` (contradictions et qualifications) et `completeness_research_agent` (recherches complémentaires effectives et lacunes). L’évaluation automatisée réutilise le rôle de revue de synthèse ; elle ne crée pas un sixième agent de décision.

Le worker lance un orchestrateur asyncio. Les quatre contrôleurs travaillent en parallèle. Ils partagent un modèle configurable mais des rôles et sorties Pydantic distincts. Cette diversité de rôles ne constitue pas une indépendance de jugement juridique.

## Preuves et outils

Le retrieval passe par l’API réelle du backend pour réutiliser son modèle d’embeddings en mémoire. Hybrid et Contextualized sont les valeurs initiales, configurables. Les identifiants E… sont stables par document/chunk. Texte original, offsets, pages, article, loi, hiérarchie, rang, score et version d’index sont conservés. Chaque nouveau passage doit reconstruire exactement son texte depuis le cache maître du PDF. Les recherches initiales et complémentaires sont enregistrées. Le contrôleur d’exhaustivité reçoit une recherche active par sous-question et peut demander des recherches reformulées avec filtres article, texte juridique ou section. Les identifiants de filtres hiérarchiques doivent exister dans les preuves disponibles.

Les sources et rapports sont des données JSON dans le message utilisateur ; les instructions de rôle et contraintes de grounding sont séparées dans le message système. Une défense par prompt ne garantit pas l’immunité aux injections. Les preuves et métadonnées subissent aussi des contrôles déterministes.

## Stockage et API

Un record d’analyse contient la demande, la deadline, les preuves, chaque appel terminé, les drafts, rapports, remarques et événements. Un verrou Redis empêche deux workers de posséder la même analyse. La clé d’idempotence empêche un double lancement ; une requête différente portant la même clé est rejetée. L’annulation est un record distinct que les checkpoints ne peuvent pas écraser.

Routes sous `/api/v1/multiagent` : `POST/GET runs`, `GET runs/{id}`, `events?after=N`, `result`, `logs`, `export?format=json|html|pdf`, `POST cancel`, `POST resume`, `DELETE runs/{id}` ; `GET roles`, `dataset`, `evaluations`, `POST evaluations/start`, détail/export/annulation d’expérience. OpenAPI expose les schémas.

Les journaux `data/agent_logs/<run_id>.jsonl` sont écrits atomiquement après les checkpoints SQL, avec permissions 600, dans le volume `./data:/app/data`. En cas de fichier manquant, l’API le reconstruit sans modifier le checkpoint SQL. Ils contiennent la demande, les sorties structurées, drafts, remarques, résolutions et la réponse finale, avec séquences et références corrélées. Les clés et erreurs fournisseur brutes ne sont jamais journalisées. Le contexte métier peut être sensible : les journaux et expériences locaux sont exclus de Git. La suppression d’une analyse terminée supprime son record et son journal ; elle ne touche pas aux autres données.

Interfaces : `/multiagent` et `/multiagent/evaluation`, accès depuis la sidebar existante. Polling borné à l’analyse active, cinq cartes pilotées par événements réels, versions, remarques, preuves, matrice de décision accessible sous forme de tableau et exports.

## Compatibilité Gemini et interface simplifiée — 24 novembre 2026

Le fournisseur reçoit un schéma JSON de forme sans les bornes de tableaux/chaînes imbriquées qui provoquaient HTTP 400 (`too many states for serving`). Les propriétés, champs obligatoires, types et enums sont conservés. La sortie est ensuite contrôlée avec le modèle Pydantic complet : la validation locale n’est pas assouplie. Les remarques déjà reçues et les anomalies déterministes sont conservées même si un autre contrôleur expire.

L’interface privilégie une question et un bouton. Paramètres, historique, cartes des agents, sources, versions et logs se déplient à la demande. La comparaison démarre sur un scénario ; les vingt scénarios restent disponibles dans les options. Aucun tableau de configurations non exécutées ni graphique de qualité absent n’est présenté par défaut. Une relance crée une nouvelle analyse avec une nouvelle deadline et conserve l’ancien essai.
