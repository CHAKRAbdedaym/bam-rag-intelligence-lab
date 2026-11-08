# API
OpenAPI : `/docs`, schéma `/openapi.json`.
Préfixe `/api/v1`.
GET health, status, documents, documents/pdf, documents/hierarchy, documents/pages/{page}, chunks/microscope?page_number=1.
POST index : {"pages":20} ; GET jobs/{id}.
POST retrieval ou retrieval/hierarchical : {"question":"Quelles obligations ?","method":"fixed","mode":"baseline","top_k":5}.
GET/POST conversations ; PATCH/DELETE conversations/{id} ; POST conversations/{id}/messages renvoie du NDJSON en streaming.
GET/POST comparisons ; POST benchmarks ; GET benchmarks ; GET/POST questions.
GET exports/{id}?format=json|csv|html.
Question : question, references:[{page,start,end}], validated. Les offsets doivent être vérifiés sur le texte extrait de la page.

POST benchmark-jobs : {"top_k":5,"question_ids":[]} renvoie un job RQ. Les questions hors du périmètre indexé sont explicitement exclues et enregistrées. GET benchmarks/{id}/summary fournit les moyennes et intervalles appariés.
PATCH questions/{id} corrige une référence. GET documents/search?q=... recherche dans le texte brut. GET readiness contrôle les dépendances et le worker.
Les appels génératifs ne sont pas déclenchés par l’indexation ou le benchmark. POST comparisons accepte generate=true pour une demande explicite de génération.

## Jugements sur les réponses

`GET /api/v1/answer-reviews` liste les jugements déclarés. `POST /api/v1/answer-reviews` enregistre une grille avec `conversation_id`, `message_index`, `reviewer`, `notes` et cinq entiers obligatoires de 0 à 4 : `relevance`, `faithfulness`, `coverage`, `citation_accuracy`, `supported_claims`.

L’API refuse un message utilisateur ou une réponse absente, conserve un instantané du message et de ses sources et distingue explicitement ce jugement d’une vérification indépendante. Ces notes ne sont jamais fusionnées avec les métriques de retrieval.

## Suivi des traitements

`GET /api/v1/jobs` retourne les traitements actifs/en attente et jusqu’à vingt traitements archivés. Chaque résumé indique `id`, `type`, `status`, `progress`, `pages_requested` et `state_origin` (`redis` ou `postgres_only`). Il ne charge pas les résultats volumineux. La lecture ne nettoie pas le registre des exécutions et ne réinscrit aucun job. Un état seulement archivé ne prouve pas qu’un worker est encore actif. `GET /api/v1/jobs/{id}` conserve le détail d’un traitement.

L’export accepte également `format=pdf` : réponse application/pdf avec téléchargement rapport-bam.pdf. Le rapport paginé est rendu localement par PyMuPDF Story à partir des mêmes données persistées que le HTML, sans appel IA. Les tableaux, paramètres, questions et limites sont conservés ; le rendu PDF peut différer des graphiques interactifs du laboratoire.

`GET /api/v1/documents/reading-view/{page}` fournit le texte brut, le texte de lecture normalisé, les plages source de chaque caractère, les positions des ajustements de mise en forme, les césures ambiguës et les lignes de marge répétées signalées. Le texte juridique brut est conservé et les index déjà calculés ne sont pas modifiés par cette consultation.

Le microscope accepte `page_number`, `start`, `end` (offsets de la page) ou `node_id` pour un article/une section détectée. Les réponses conservent les offsets originaux, même lorsque la sélection commence au milieu d’une page. Les nœuds dépassant 51 pages doivent être divisés en sélections plus courtes.

`POST /api/v1/benchmark-jobs` accepte `methods` (sous-ensemble non vide de fixed/recursive/semantic) et `modes` (baseline/contextualized). Les valeurs par défaut sélectionnent les six configurations. Les collections compatibles sont figées avant mise en file ; l’expérience conserve seulement les collections choisies et les mêmes paramètres pour ses questions.
