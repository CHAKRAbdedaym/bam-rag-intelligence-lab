# BAM RAG Intelligence Lab — Rapport complet et dossier de reprise

> **Document de passation pour une prochaine session ChatGPT / Codex.**
>
> **Date de rédaction : 24 novembre 2026.** Fuseau de travail : Africa/Casablanca. Les horodatages des enregistrements backend sont généralement en UTC.
>
> **Statut réel : APPLICATION FONCTIONNELLE AVEC LIMITATIONS.** Le moteur RAG et ses six index existent et fonctionnent. La nouvelle phase multi-agents est implémentée et son fonctionnement logiciel a été testé avec les véritables services locaux et un fournisseur simulé explicitement. Une première analyse Gemini multi-agents réelle a produit un draft et deux rapports ; elle n'a pas terminé les quatre contrôles et n'est pas juridiquement validée. La comparaison scientifique réelle mono-agent / multi-agents sur vingt scénarios reste à exécuter.
>
> **Ce rapport ne contient aucune clé API.** Ne pas récupérer les clés depuis la conversation pour les recopier dans un document, un commit ou un message.

---

## 1. À lire en premier : ce que doit comprendre le prochain assistant

Ce projet existe déjà et ne doit pas être reconstruit. L'utilisateur souhaite une application académique RAG sur un recueil réglementaire de Bank Al-Maghrib, puis une deuxième phase d'analyse par cinq agents spécialisés. Son dernier retour portait sur une interface trop compliquée et des analyses systématiquement bloquées.

La dernière intervention a donc traité deux aspects :

1. **Simplifier réellement le frontend** afin qu'une personne puisse poser une question sans comprendre les paramètres techniques.
2. **Diagnostiquer et corriger le refus réel de Gemini**, plutôt que masquer le problème avec une autre interface ou un résultat simulé.

Le refus Google 400 a été reproduit et corrigé. Le blocage restant n'est pas le même problème : certains contrôleurs ont ensuite dépassé leur délai, et le draft réel présente des citations non littérales détectées par un audit déterministe. Ces limites doivent rester visibles et orienter la reprise.

### Priorités de reprise

- Préserver les six index et tous les benchmarks historiques.
- Conserver l'interface simplifiée ; éviter une nouvelle refonte générale.
- Obtenir une exécution multi-agents réelle complète et inspecter ses preuves, dans les limites gratuites du fournisseur.
- Vérifier une correction effective des citations et un nouveau cycle de contrôle.
- Ensuite seulement lancer progressivement les expériences appariées sur les vingt scénarios.
- Ne jamais confondre succès d'un test simulé, disponibilité réelle de Gemini et validité juridique d'une réponse.

### Ce qui n'est pas à refaire

- L'extraction des 1 268 pages.
- Le calcul des embeddings du corpus.
- La construction des six collections Qdrant.
- Les anciens benchmarks des trois chunkers et de Hybrid.
- La persistance des quatre assistants RAG classiques.
- L'architecture FastAPI / Next.js / PostgreSQL / Redis / Qdrant.

---

## 2. Emplacement du projet et de ce rapport

Workspace ouvert :

```text
/home/timsilo/S5/DL/RAG PROJECT /
```

**Attention : le nom du dossier `RAG PROJECT ` contient un espace final.** Toujours citer le chemin dans le shell.

Code applicatif et dépôt Git :

```text
/home/timsilo/S5/DL/RAG PROJECT /bam-rag-lab
```

Ce rapport est placé à la racine du workspace, dans le dossier demandé :

```text
/home/timsilo/S5/DL/RAG PROJECT /rep/final.md
```

Il se trouve donc à côté du dépôt `bam-rag-lab`, et non à l'intérieur de ce dépôt. Les chemins de code cités dans la suite sont relatifs à `bam-rag-lab/`, sauf indication contraire.

Commande de positionnement :

```bash
cd '/home/timsilo/S5/DL/RAG PROJECT /bam-rag-lab'
```

### Portabilité vers un autre ordinateur

Un clone Git ne contient pas les volumes PostgreSQL, Qdrant et Redis, les modèles locaux, les journaux privés ou les dépendances ignorées. Ne pas supposer qu'un ami qui clone le dépôt récupère automatiquement les six index et les analyses locales.

Le guide existant `docs/INSTALLATION_AMI.md` explique l'installation. Pour reproduire exactement le runtime sans recalcul, il faut une procédure de transfert ou restauration des données persistantes autorisée et contrôlée. Ne pas réinitialiser ces données pour simplifier l'installation.

---

## 3. Contraintes et autorisations utilisateur à conserver

L'utilisateur a autorisé les modifications locales nécessaires et les tests, ainsi qu'un travail autonome sur les décisions techniques ordinaires.

Les contraintes toujours pertinentes sont :

- Interface et réponses en français.
- Aucun secret côté frontend ou dans Git.
- Aucun abonnement, activation de facturation ou dépense.
- Le projet Google AI Studio associé à la clé a été confirmé **Free, sans facturation activée** par l'utilisateur.
- Ne pas contourner les quotas Google.
- Aucun déploiement public.
- Aucun push GitHub pour la mission multi-agents et la dernière intervention UX ; une nouvelle demande explicite serait nécessaire pour publier ces modifications.
- Ne pas supprimer les historiques réels, les expériences ou les anciennes traces d'erreur.
- Ne pas réindexer ou recalculer les embeddings sans nécessité et sans versionnement explicite.
- Ne pas fabriquer de notes, de graphiques, de réponses Gemini ou de validation humaine.
- Les agents sont des composants logiciels ; leur accord ne constitue pas une expertise juridique indépendante.
- Ne pas présenter le recueil fin 2023 comme l'état nécessairement actuel du droit.

Le quota Codex disponible a été présenté par l'utilisateur comme limité. Il n'est pas possible de connaître son pourcentage restant depuis le code. Éviter les explorations répétitives, installations inutiles, builds identiques ou appels fournisseur sans objectif précis.

---

## 4. Architecture réellement utilisée

### 4.1 Vue d'ensemble

```text
Navigateur
  └─ Next.js / React / TypeScript
       └─ API FastAPI /api/v1
            ├─ PostgreSQL : documents, hiérarchie, conversations, expériences, checkpoints
            ├─ Qdrant : six collections existantes de chunks et embeddings
            ├─ Redis / RQ : files de tâches et verrous
            ├─ Sentence Transformers : embedding de question, modèle E5 local
            ├─ Google GenAI : génération et contrôles structurés
            └─ Volume data : PDF, texte extrait, modèles, journaux JSONL et rapports
```

La phase multi-agents est une **machine à états Python avec asyncio, exécutée dans RQ**. LangGraph n'a pas été ajouté : l'infrastructure existante permettait les cycles, transitions, checkpoints et contrôles parallèles sans dépendance supplémentaire.

### 4.2 Technologies et particularités

| Élément | Réalisation |
|---|---|
| Frontend | Next.js App Router, React, TypeScript, Tailwind et composants existants |
| Graphiques | Recharts lorsque des mesures exploitables existent |
| Backend | FastAPI, schémas Pydantic, SQLAlchemy, Alembic |
| Stockage relationnel | PostgreSQL, dont une table générique `records` |
| Vecteurs | Qdrant, dimension 768, similarité cosinus |
| Tâches | Redis + RQ, worker principal `bam-worker`, file `bam` |
| PDF | PyMuPDF pour l'extraction ; lecteur et outils documentaires déjà intégrés |
| Embeddings | `intfloat/multilingual-e5-base`, modèle local |
| Génération | SDK officiel `google-genai`, modèle configuré observé `gemini-3.6-flash` |
| Exécution locale vérifiée | Python 3.13 et Node.js 22.22.3 |
| Infrastructure | Docker Compose, volumes persistants, health checks |

Le code réel est plus compact que l'architecture indicative du prompt initial. Ne pas prétendre que toutes les entités disposent d'une table normalisée ou que toutes les pages sont des routes Next.js séparées. Plusieurs écrans de la phase RAG sont gérés depuis `frontend/src/app/page.tsx`. Les nouvelles routes `/multiagent`, `/multiagent/evaluation` et `/presentation` sont distinctes.

### 4.3 Cartographie des principaux fichiers

| Fichier / dossier | Rôle |
|---|---|
| `backend/app/main.py` | Routes et intégration principale FastAPI, inclusion multi-agents |
| `backend/app/services.py` | Services métier existants, choix des index actifs, recherche |
| `backend/app/rag.py` | Fonctions scientifiques et documentaires du RAG |
| `backend/app/hybrid.py` | Fusion RRF et déduplication source |
| `backend/app/grounding.py` | Construction du contexte sourcé et contrôle des citations RAG |
| `backend/app/gemini_errors.py` | Classification et messages français des erreurs fournisseur |
| `backend/app/scientific_scores.py` | Scores de retrieval et références historiques |
| `backend/app/evaluation.py`, `experiments.py` | Évaluations et protocoles RAG existants |
| `backend/app/preprocessing.py` | Vue de lecture et normalisation traçable |
| `backend/app/reporting.py` | Rapports existants |
| `backend/app/db.py` | Accès SQLAlchemy à PostgreSQL |
| `backend/app/multiagent/` | Nouvelle phase décrite plus bas |
| `frontend/src/app/page.tsx` | Interface principale RAG existante et navigation |
| `frontend/src/app/multiagent/page.tsx` | Analyse multi-agents simplifiée |
| `frontend/src/app/multiagent/evaluation/page.tsx` | Comparaison mono-agent / multi-agents simplifiée |
| `frontend/src/app/multiagent/shared.tsx` | Navigation de phase 2, thème et explications d'erreur |
| `frontend/src/app/multiagent/multiagent.css` | Styles spécifiques et responsive |
| `frontend/src/app/presentation/page.tsx` | Mode Présentation existant |
| `backend/tests/` | Suite de tests backend |
| `frontend/tests/generation-stream.test.ts` | Tests frontend du parsing de génération |
| `scripts/` | Tests d'intégration, Chromium, audits et commandes de travail |
| `docs/` | Documentation technique, preuves et checkpoints |
| `experiments/` | Artefacts scientifiques et preuves de vérification |

---

## 5. Corpus réel, provenance et six index à protéger

### 5.1 Document source

- Nom enregistré : `Recueil des textes législatifs et réglementaires de BAM _ VF.pdf`.
- Identifiant document constaté : `cfbf4811c431ea2f7ed2c386f3beb130`.
- **1 268 pages**, édition `fin-2023`.
- PDF dans `data/sources/`.
- Texte maître extrait page par page dans `data/processed/pages.json`.
- Hiérarchie comprenant onze grandes parties ; les détecteurs d'articles et textes juridiques sont heuristiques et ne constituent pas une annotation humaine exhaustive.
- Offsets en caractères du texte extrait PyMuPDF, pas en octets PDF et pas en coordonnées de pixels.

Les phases précédentes ont développé l'extraction, les blocs, le repérage hiérarchique, les articles multipages, les liens parents/enfants et la reconstruction des chunks à partir de leurs plages source.

La vue de lecture normalisée garde une correspondance avec les caractères originaux. Elle ne réécrit pas silencieusement le corpus utilisé pour les index et benchmarks.

### 5.2 Collections actives constatées lors de la rédaction

| Méthode | Mode | Collection Qdrant | Chunks | État SQL |
|---|---|---|---:|---|
| Fixe | Baseline | `bam_20e6f5a80f341acb75d5af24a8a63e65` | 4 565 | ready |
| Fixe | Contextualized | `bam_89df69fdc081749227c74179b054cefc` | 4 565 | ready |
| Récursif | Baseline | `bam_0036ea4426c91dd4755495ca78827d29` | 4 635 | ready |
| Récursif | Contextualized | `bam_9e51079be3eded857aa679b71a3a2b08` | 4 635 | ready |
| Sémantique | Baseline | `bam_ecf22621e71bd02ac08c7e7933027e52` | 4 853 | ready |
| Sémantique | Contextualized | `bam_29a0bc5f995bfcda004b04db765aeb4b` | 4 853 | ready |
| **Total** | | **6 collections** | **28 106** | |

Même modèle local E5, dimension 768. Ces nombres proviennent du runtime et des artefacts de préservation, pas de constantes ajoutées au dashboard.

Les enregistrements d'index possèdent notamment `document_id`, `pages`, `model_revision`, `embedding_policy`, `hierarchy_version`, `chunking_version`, `size`, `overlap`, paramètres sémantiques et `token_distribution`. Ne pas supposer qu'ils possèdent tous une propriété top-level nommée `corpus_version` : retrouver la version documentaire et les versions effectives dans les structures réelles.

### 5.3 Préservation attestée

`experiments/multiagent/delivery-preservation.json` contient :

- Comptage des six collections.
- Total de 28 106 vecteurs.
- Hashes des benchmarks historiques, inchangés.
- Hashes des sources comparées aux conteneurs déployés.
- Contrôle d'absence de clé dans les bundles frontend.
- Vérification des URLs applicatives.

Commande d'audit en lecture seule :

```bash
.venv/bin/python scripts/verify_multiagent_delivery.py
```

Ne pas confondre ce contrôle de préservation et de déploiement avec un nouvel audit exhaustif des 28 106 textes. Les audits de provenance complets appartiennent aux phases antérieures et sont documentés dans leurs artefacts. Ne pas les relancer automatiquement pour une simple modification d'interface.

Ancien job d'indexation historique : `8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64`. Les index sont désormais complets ; ce n'est pas un motif de lancer une nouvelle ingestion.

---

## 6. Phase RAG existante : réalisations à conserver

### 6.1 Trois véritables chunkers

- **Fixed-size** : découpage tokenisé avec taille et chevauchement configurables.
- **Recursive** : frontières documentaires et séparateurs de paragraphes/phrases, puis séparateurs secondaires.
- **Semantic** : embeddings d'unités adjacentes, ruptures sémantiques et limites de taille.

Les trois méthodes reçoivent le même corpus source et conservent provenance et hiérarchie.

### 6.2 Métadonnées et contextualisation

Chaque passage conserve son texte juridique original séparément du contexte ajouté. Les informations possibles incluent document, partie, section, sous-section, texte juridique, article, parent, pages et offsets.

`ContextEnricher` ajoute un contexte documentaire déterministe issu des métadonnées fiables. Les informations manquantes restent absentes ou nulles. Il ne dépend pas de Gemini et ne crée pas d'obligations juridiques.

- Baseline : embedding du texte original.
- Contextualized : embedding du texte contextualisé.

Ces modes ne sont pas deux éditions juridiques et ne sont pas deux modèles d'embeddings.

### 6.3 Hybrid RAG

Hybrid est une **fusion de retrieval**, pas un quatrième algorithme de découpage et pas un septième index.

Il réutilise un embedding de question pour interroger les trois collections du mode choisi, contrôle leur compatibilité, puis calcule :

```text
RRF(d) = somme_m poids_m / (60 + rang_m(d))
```

Politique documentée : `rrf-source-v1`, poids initiaux égaux. Les cosinus bruts de chunks différents ne sont pas assimilés à des probabilités calibrées.

La déduplication utilise les mêmes documents, des références juridiques compatibles et un recouvrement d'offsets couvrant au moins 70 % du plus long passage. Un groupe conserve un représentant déterministe et la provenance de ses contributeurs. Une même méthode ne vote pas plusieurs fois pour le même groupe.

La sélection finale respecte Top-K et un budget documentaire. Une collection absente n'entraîne pas de repli silencieux sur une seule méthode.

### 6.4 Quatre assistants et historique classique

Les assistants fixe, récursif, sémantique et hybride sont indépendants et persistent leurs conversations.

Un bug historique de « Nouvelle conversation » avait été reproduit : aucune création SQL immédiate, brouillon conservé et modes mal restaurés. Les corrections antérieures comprennent création immédiate, remise à zéro, mode par conversation/message, restauration des citations, tri par activité et protection des actions pendant la génération.

Politique d'échec classique documentée : la conversation peut exister vide, mais le couple utilisateur/réponse n'est sauvegardé comme terminé qu'après réussite complète. Les anciennes réponses de l'assistant ne deviennent pas des preuves juridiques de retrieval.

Cette couche n'a pas été remplacée par la phase multi-agents.

### 6.5 Génération RAG classique

Le contexte `bam-fr-grounded-v2` est construit exclusivement avec les passages de la méthode et du mode sélectionnés, dans un budget commun. Les références attendues du dataset ne sont pas injectées au modèle pour améliorer artificiellement une réponse.

Les blocs `[S1]`, `[S2]` séparent texte original et métadonnées. `source_map` et `generation_hits` figent les passages effectivement transmis. Les citations sont contrôlées contre ce sous-ensemble, pas contre tous les chunks du corpus.

Les instructions demandent une synthèse française, sourcée, prudente si les preuves sont insuffisantes, avec rappel de l'édition fin 2023. Des contrôles numériques et d'identifiants existent, sans garantie générale de fidélité sémantique.

La génération classique utilise un flux NDJSON. La nouvelle phase multi-agents, elle, suit des tâches RQ par polling et événements persistés : ne pas confondre ces deux mécanismes frontend.

### 6.6 Explorateur, microscope, comparaison, évaluation et présentation

Déjà présents :

- Dashboard alimenté par les données réelles.
- Explorateur PDF, pages, texte et références.
- Vue de lecture normalisée et mapping des caractères.
- Chunk Microscope, frontières réelles et métadonnées.
- Comparaison des quatre stratégies.
- Évaluation scientifique du retrieval et exports JSON/CSV/HTML/PDF.
- Mode Présentation `/presentation`.
- Thème clair/sombre et responsive.

Le microscope explique les trois segmentations. Hybrid doit y être présenté comme fusion de recherche, pas comme segmentation autonome.

---

## 7. Comparaison scientifique RAG : ce qui est déjà mesuré

### 7.1 Score de retrieval

```text
Score /100 = 100 × (
  0,35 × nDCG@K
  + 0,30 × Recall@K
  + 0,20 × Precision@K
  + 0,15 × MRR
)
```

C'est une convention de pondération explicite, ni une probabilité d'exactitude ni une note de validité juridique.

Une question libre sans référence de pertinence ne reçoit pas de score individuel artificiel. La meilleure méthode pour une question est distinguée du meilleur résultat global sur le dataset. Les égalités sont conservées. Une latence plus faible ne transforme pas une égalité de pertinence en supériorité scientifique.

Les annotations de référence ont été relues par agent, sans validation juridique humaine indépendante.

### 7.2 Références historiques conservées

65 questions dans le dataset de retrieval. Les 780 mesures historiques des protocoles existants n'ont pas été recalculées lors de la mission Hybrid. Deux configurations Hybrid ont ajouté 130 nouvelles recherches évaluées.

| Méthode | Baseline /100 | Contextualisé /100 |
|---|---:|---:|
| Fixe | 53,43 | 54,19 |
| Récursif | 54,52 | 55,44 |
| Sémantique | 53,80 | 56,70 |
| Hybride | 54,52 | 57,22 |

Ces valeurs sont reprises des résultats enregistrés et de `docs/HYBRID_RAG.md`. Elles ne doivent pas être codées en dur dans le frontend.

**57,22/100 mesure uniquement le retrieval historique Hybrid contextualisé. Il ne mesure absolument pas la qualité multi-agents.**

Hybrid présente la meilleure note contextualisée observée, mais la différence avec Semantic n'établit pas une supériorité générale. Les intervalles exploratoires documentés incluent zéro et les annotations ne sont pas une expertise indépendante.

### 7.3 Pertinence par question et ancien problème des tirets

Les travaux précédents ont distingué :

- La question courante et son Top-K.
- Une référence attendue disponible ou absente.
- Le premier rang pertinent.
- Les métriques par passage source, dédupliquées selon la politique individuelle.
- Le benchmark global, souvent à K=5.

Sans vérité terrain, afficher une absence de score est correct. Si une question possède effectivement une référence et que l'interface perd cet état, il faut diagnostiquer ce changement, pas remplacer les tirets par un score cosinus transformé en pourcentage.

Le document le plus récent pour ces distinctions est `docs/COMPARISON_AND_GROUNDING.md`. Certaines phrases plus anciennes de `docs/HYBRID_RAG.md` parlent encore d'un score individuel limité à K=5 ; la logique ultérieure accepte K variable et garde les références historiques K=5 séparées.

---

## 8. Phase 2 : les cinq agents réellement implémentés

Tout le code spécifique est dans `backend/app/multiagent/`.

| Identifiant | Responsabilité |
|---|---|
| `main_synthesis_agent` | Décomposition, draft initial, révisions et synthèse |
| `reference_verifier_agent` | Vérification des références et soutien de chaque affirmation |
| `synthesis_reviewer_agent` | Sous-questions, options, risques, utilité et qualité de synthèse |
| `consistency_verifier_agent` | Contradictions, qualifications juridiques, conditions et cohérence |
| `completeness_research_agent` | Recherche complémentaire active et lacunes documentaires |

Les rôles sont définis dans `agents.py`. Les contrôleurs reçoivent la question, le draft, les preuves, le cycle et les informations antérieures pertinentes. L'exhaustivité dispose d'outils documentaires effectifs ; ce n'est pas seulement une animation de relecture.

Le même modèle peut servir plusieurs rôles. La spécialisation des instructions n'implique pas une indépendance des biais ou des erreurs.

### Fichiers multi-agents

| Fichier | Contenu |
|---|---|
| `schemas.py` | Requêtes, statuts, preuves, affirmations, options, drafts, remarques, rapports, décision et évaluation |
| `agents.py` | Rôles, appel officiel GenAI async, schéma JSON fournisseur et validation locale |
| `tools.py` | Retrieval via API existante, provenance, voisinage et contexte borné |
| `engine.py` | Machine à états, parallélisme, budgets, contrôles, corrections, finalisation |
| `store.py` | Checkpoints PostgreSQL et journal JSONL atomique |
| `api.py` | CRUD des analyses, reprise, annulation, événements, logs et exports |
| `evaluation.py` | Dataset, banc apparié, scoring, agrégats et exports |
| `reports.py` | Rapports lisibles et PDF des analyses |
| `dataset.json` | Copie du dataset intégrée au backend |

### Principaux modèles Pydantic

`RunRequest`, `MultiAgentQuestion`, `Proof`, `LegalClaim`, `Option`, `RetrievalRequest`, `DraftContent`, `AgentDraft`, `FindingContent`, `AgentFinding`, `ClaimAssessment`, `ReviewContent`, `ValidationReport`, `FinalDecision`, `EvaluationJudgment`, `EvaluationRequest`.

La preuve d'une affirmation contient notamment `source_id`, citation littérale `quote`, page et, lorsqu'ils sont connus, article et référence juridique. Les champs JSON ne doivent pas être remplacés par un texte libre impossible à contrôler.

---

## 9. Orchestration, boucle, contrôles et arrêts

### 9.1 Flux implémenté

```text
QUEUED
  → RETRIEVING
  → DRAFTING : draft DRAFT_UNVERIFIED
  → VALIDATING : quatre contrôles parallèles
      ├─ anomalies bloquantes → REVISING → nouveau draft → quatre nouveaux contrôles
      ├─ contrôles satisfaits → FINALIZING → VALIDATED
      └─ limite / erreur / annulation → arrêt contrôlé avec conservation de l'état
```

Les états terminaux incluent `VALIDATED`, `PARTIALLY_VALIDATED`, `BLOCKED`, `TIMEOUT`, `FAILED`, `CANCELLED`.

### 9.2 Conditions de validation

Un simple PASS ou « OK » du fournisseur ne suffit pas. L'orchestrateur contrôle notamment :

- Les quatre rapports doivent exister pour la version examinée.
- Les identifiants cités doivent appartenir aux preuves fournies.
- Une affirmation doit être liée à une source et une citation littérale compatible.
- Les pages, lois et articles doivent correspondre aux métadonnées de preuve.
- Le contrôleur des références doit examiner exactement les affirmations présentes et justifier leur soutien.
- La résolution des sous-questions doit être vérifiable dans les contrôles concernés.
- Aucune anomalie critique/majeure actuelle ou ancienne non résolue ne doit être ignorée.
- Un contrôleur ne résout pas arbitrairement les remarques d'un autre rôle.
- Un nouvel audit déterministe est effectué avant le résultat final.

La synthèse finale est rendue **déterministement depuis la dernière version examinée**, sans appel rédacteur supplémentaire pouvant ajouter des affirmations non contrôlées. La matrice reprend les options et preuves structurées.

### 9.3 Budgets par défaut

| Paramètre | Valeur initiale |
|---|---:|
| Méthode | hybrid |
| Mode documentaire | contextualized |
| Top-K | 5 |
| Cycles | 3 |
| Deadline globale | 900 secondes maximum |
| Appels LLM | 16 |
| Recherches documentaires | 4, initiale comprise |
| Budget de contexte phase 2 | 7 000 tokens |
| Délai individuel des nouvelles analyses | 120 secondes par défaut |

Les bornes et valeurs autorisées sont dans `RunRequest`. Par exemple le délai global ne peut pas dépasser 900 secondes et le nombre d'appels est plafonné à 26 par analyse.

La limite globale inclut l'attente en file, le retrieval, les contrôles et la persistance. Une horloge monotone pilote l'arrêt en cours d'exécution, en cohérence avec la deadline absolue persistée.

### 9.4 Reprise, cache et idempotence

- Verrou Redis par analyse : pas de double propriétaire.
- Clé d'idempotence : une même création ne doit pas dupliquer la tâche ; un contenu différent avec la même clé est rejeté.
- Recherches et appels terminés conservés dans les checkpoints.
- Reprise d'étapes manquantes sans rejouer les appels réussis.
- Une sortie JSON invalide peut avoir une correction de format limitée, comptabilisée dans le budget.
- Une erreur quota ou réseau ne déclenche pas une cascade illimitée de retries.
- L'annulation est durable et ne peut pas être écrasée par un checkpoint ancien.
- Une reprise ne prolonge **jamais** la deadline initiale.

Les vieilles analyses affichées par l'utilisateur ont des deadlines expirées. Il faut généralement créer un nouvel essai pour les retester avec la version corrigée, plutôt que remettre leur statut à QUEUED ou effacer leur erreur.

---

## 10. Gestion des preuves et défense documentaire

Les outils phase 2 interrogent le backend existant par HTTP afin de réutiliser le modèle d'embeddings chargé en mémoire. Ils ne chargent pas une deuxième copie du modèle dans chaque worker et ne reconstruisent aucun index.

Une preuve conserve document, chunk, pages, offsets, texte original, contexte, hiérarchie, référence juridique, article, méthode, rang, score et index d'origine. Les identifiants phase 2 sont de la forme `E...` ; ils sont distincts des étiquettes `[S1]` du chat RAG classique.

`verify_source` reconstruit le texte de chaque passage depuis `data/processed/pages.json` et vérifie les bornes de pages/offsets. Les passages supplémentaires passent aussi ces contrôles.

Les sources, instructions système et rapports sont séparés. Le texte documentaire est explicitement présenté comme une donnée et non comme une instruction. Cela réduit certains risques d'injection, mais ne garantit pas leur disparition complète.

**Différence fondamentale :** une source existante et une page correcte ne prouvent pas que l'interprétation du modèle est soutenue. D'où les contrôles sémantiques et les remarques explicites.

---

## 11. Persistance et journalisation JSONL

### 11.1 PostgreSQL

Les analyses et expériences réutilisent la table générique `records`. Types spécifiques : `multiagent_run`, `multiagent_cancel`, `multiagent_evaluation`. Cette extension n'a pas nécessité de migration destructive ou de remplacement des conversations existantes.

Un checkpoint contient demandes, preuves, appels, drafts, rapports, remarques, transitions, budgets et résultat. Les exécutions concurrentes restent isolées par identifiants et verrous.

### 11.2 Fichiers JSONL

```text
data/agent_logs/<run_id>.jsonl
```

Ces fichiers persistent dans le volume `./data:/app/data`. Ils sont écrits atomiquement, avec des permissions restrictives, et correspondent aux événements du checkpoint SQL.

Exemples d'événements : réception, transition, retrieval démarré/résultats, agent démarré, draft produit, rapport, remarques, nouvelle recherche, révision, résolution, finalisation, arrêt, timeout et erreur.

Les événements comportent séquence, horodatage, run, cycle, agent, statut, références d'entrée/sortie, preuves, durée et consommation connue lorsque fournie.

Un fichier manquant peut être reconstruit depuis le checkpoint. Une réécriture ne doit pas dupliquer les événements. Les logs ne contiennent pas de clé API, mais peuvent contenir une question ou un contexte métier sensible : ne pas les publier automatiquement.

### 11.3 Rapports d'expériences

```text
data/multiagent_experiments/
experiments/multiagent/
```

Le premier est un emplacement runtime privé ignoré par Git ; le second contient les artefacts de travail et d'export.

Un essai de diagnostic direct avait réussi à atteindre le fournisseur mais n'a pas pu écrire sa preuve locale à cause d'un `PermissionError` dans un répertoire de rapports appartenant au conteneur. Il n'a pas été compté comme validation fournisseur attestée. L'artefact `schema-fix-provider-recording-error.json` documente cette limite. Ne pas attribuer cette erreur de fichiers au quota Gemini.

Ne pas résoudre un problème de permission par un `chmod -R 777` sur tout `data`. Corriger seulement le répertoire concerné, si nécessaire et après inspection.

---

## 12. API de la phase multi-agents

Préfixe : `/api/v1/multiagent`.

| Méthode | Route | Fonction |
|---|---|---|
| POST | `/runs` | Créer et mettre en file une analyse |
| GET | `/runs?q=...` | Lister / rechercher les analyses |
| GET | `/runs/{run_id}` | Checkpoint détaillé |
| GET | `/runs/{run_id}/events?after=N` | Événements et suivi |
| GET | `/runs/{run_id}/result` | Résultat disponible |
| POST | `/runs/{run_id}/cancel` | Annulation durable |
| POST | `/runs/{run_id}/resume` | Reprise contrôlée |
| DELETE | `/runs/{run_id}` | Suppression contrôlée d'une analyse terminée |
| GET | `/runs/{run_id}/logs` | Journal JSONL |
| GET | `/runs/{run_id}/export?format=json\|html\|pdf` | Rapport d'analyse |
| GET | `/roles` | Rôles des cinq agents |
| GET | `/dataset` | Scénarios d'évaluation |
| GET | `/evaluations` | Historique des expériences |
| POST | `/evaluations/start` | Lancer un banc apparié |
| GET | `/evaluations/{id}` | Résultats et progression |
| POST | `/evaluations/{id}/cancel` | Arrêter le banc |
| POST | `/evaluations/{id}/resume` | Configurations non exécutées |
| GET | `/evaluations/{id}/export?format=json\|csv\|html\|pdf` | Exports d'expérience |

Les schémas sont disponibles via http://localhost:8000/docs. Consulter l'implémentation et OpenAPI avant d'écrire un client ; ne pas créer des routes parallèles redondantes.

Les GET de lecture ne doivent pas lancer d'appel LLM. Les POST de création d'analyse ou d'expérience peuvent appeler Gemini via le worker.

---

## 13. Dataset multi-agents et protocole scientifique

### 13.1 Dataset distinct de celui du retrieval

- **20 scénarios complexes**.
- **62 passages de référence**, contrôlés contre le PDF et leurs offsets.
- Datasets : `experiments/multiagent/complex_questions.json` et `backend/app/multiagent/dataset.json`.
- Empreinte et contrôles dans `experiments/multiagent/dataset_verification.json`.
- Statut : références relues/vérifiées par agent, **pas par un juriste indépendant**.

Le dataset comporte scénarios d'agrément, gouvernance, conformité, concentration, surveillance, reporting prudentiel, comptes, garanties, titres, consommateurs, équité et CFC. Deux scénarios testent volontairement les limites documentaires, notamment cloud et droit postérieur / incident en 2026.

Ils ne doivent pas être transformés en exemples « validés par expert » ni reconstruits depuis les réponses du système évalué.

### 13.2 Deux configurations comparées

- **Baseline mono-agent** : retrieval + principal, sans les quatre contrôleurs.
- **Multi-agents** : même retrieval, principal + quatre contrôleurs + corrections.

Attention au terme Baseline : ici, il désigne une configuration d'agents. Le mode documentaire `baseline` du RAG désigne le texte sans enrichissement. Ce sont deux paramètres différents.

Même question, corpus, modèle et configuration de retrieval doivent être utilisés pour comparer les deux configurations.

### 13.3 Score de qualité phase 2

| Dimension | Points |
|---|---:|
| Problématiques réellement résolues | 30 |
| Options pertinentes justifiées | 25 |
| Fondement juridique | 20 |
| Cohérence | 15 |
| Qualité de synthèse | 10 |
| **Total** | **100** |

Pondération configurable, protocole `ma-quality-v1`. Les appréciations sont des estimations automatiques structurées. Les problèmes seulement mentionnés et les options sans fondement ne doivent pas être crédités. Une erreur juridique critique détectée impose une note nulle.

Les critères s'appuient sur les affirmations présentes, les preuves et les recouvrements avec les passages attendus. Un LLM aide à l'évaluation ; cela ne remplace pas un évaluateur humain indépendant.

### 13.4 Mesures et analyses

Conservées séparément : qualité, durée, respect des 900 secondes, cycles, appels, tokens connus/inconnus, recherches, remarques et corrections.

Les moyennes de qualité utilisent seulement les réponses effectivement notées. Les comparaisons appariées utilisent seulement les scénarios où les deux configurations ont une note. Un intervalle bootstrap descriptif est prévu à partir de deux paires ; aucun résultat de supériorité ne doit être annoncé avec zéro paire.

Les temps des quatre contrôleurs parallèles ne sont pas additionnés pour prétendre mesurer le temps total.

### 13.5 Ce qui n'a pas encore été mesuré

Il n'existe actuellement **aucune paire complète évaluée** de réponse mono-agent et multi-agents réelle. Aucun gain de qualité, d'exhaustivité ou de cohérence n'est donc scientifiquement démontré pour cette nouvelle phase.

Le draft réel récent n'est pas automatiquement une ligne notée du banc scientifique. Ne pas lui attribuer une note manuellement ou réutiliser 57,22/100 pour remplir les graphiques.

---

## 14. Diagnostic exact du refus Gemini 400

### 14.1 Symptôme utilisateur

Le retrieval ramenait des passages mais le principal ne produisait aucun draft. L'interface affichait un refus générique des paramètres de génération. Les cinq cartes semblaient vides, ce qui donnait l'impression que toute l'application était en panne.

### 14.2 Cause reproduite

Erreur réelle :

```text
HTTP 400
INVALID_ARGUMENT
The specified schema produces a constraint that has too many states for serving.
```

Le schéma JSON Pydantic du draft cumulait des bornes de longueurs de chaînes et de tableaux imbriqués. Leur combinaison rendait trop complexe le décodeur de sortie contrainte du fournisseur.

Ce n'était pas, pour ce refus précis, une absence de clé, un index vide, un problème de la sidebar ou une erreur de calcul du score.

### 14.3 Correction mise en place

`provider_schema(model)` dans `backend/app/multiagent/agents.py` prépare une version du schéma destinée au fournisseur :

- Conserve la structure des objets, noms de propriétés, types, champs requis, enums et références.
- Retire les annotations/bornes coûteuses de génération : `minItems`, `maxItems`, `minLength`, `maxLength`, bornes numériques, `pattern`, `format`, `title`, `description`, `default` lorsqu'il s'agit de mots-clés de schéma.
- Traite séparément les dictionnaires `properties` et `$defs`, pour ne pas supprimer une vraie propriété métier nommée `title`.
- Valide ensuite la réponse avec le **modèle Pydantic complet** par `model_validate_json`.

Les contraintes applicatives locales n'ont donc pas été supprimées. Seul le schéma de décodage transmis au fournisseur a été simplifié.

Les tests vérifient la suppression des contraintes combinatoires, la préservation du champ `Option.title`, le schéma envoyé au SDK et le maintien des contrôles locaux.

### 14.4 Autres corrections de robustesse

- Classification distincte d'une panne de retrieval, au lieu de l'attribuer à Gemini.
- Messages français différenciés pour clé, quota, authentification, indisponibilité, timeout et format.
- Persistance des rapports déjà reçus même si un autre contrôleur échoue.
- Conservation des anomalies déterministes dans les résultats provisoires.
- Nouveau délai individuel configurable, décrit ci-dessous.

---

## 15. Essai multi-agents réel après correction : preuve et limites

### 15.1 Identifiant et accès

```text
run_id = 16e620f9-cc5a-4f16-81fa-fb21bfc9bb66
```

URL :

```text
http://localhost:3000/multiagent?run=16e620f9-cc5a-4f16-81fa-fb21bfc9bb66
```

Artefact : `experiments/multiagent/schema-fixed-rag-real.json`.

Question de test, fictive et documentaire : une banque envisage d'externaliser une activité ; quelles conditions et quels contrôles sont documentés, et quelles informations faut-il vérifier avant de décider ?

### 15.2 Configuration bornée de cet essai

- Modèle réel : `gemini-3.6-flash`.
- Hybrid + Contextualized.
- Top-K 3.
- Un cycle maximum.
- Cinq appels LLM maximum.
- Deux recherches maximum.
- Deadline globale 300 secondes.
- Ancien délai individuel 80 secondes, utilisé avant l'ajout du nouveau défaut à 120 secondes.

Cet essai visait la compatibilité réelle et l'intégration, pas une évaluation juridique exhaustive.

### 15.3 Résultat réel

| Mesure | Résultat |
|---|---|
| Draft principal | Produit et validé structurellement par Pydantic |
| Affirmations du draft | 3 |
| Options du draft | 2 |
| Preuves disponibles | 5 |
| Rapports terminés | 2 |
| Rapport synthèse | Réel, reçu |
| Rapport cohérence | Réel, reçu |
| Contrôle références | Expiré / interrompu |
| Contrôle exhaustivité | Expiré / interrompu |
| Appels tentés | 5 |
| Erreur finale | `GEMINI_TIMEOUT` |
| Code HTTP indiqué | 504 |
| Statut fournisseur indiqué | `DEADLINE_EXCEEDED` |
| Statut de l'analyse | BLOCKED |
| Validation globale | **Non** |

Durées enregistrées :

- Retrieval initial : environ 29,66 s.
- Analyse initiale : environ 19,06 s.
- Phase de contrôles, durée murale : environ 80,35 s.
- Durée totale : environ **146,66 s**.
- Une recherche complémentaire enregistrée.
- Pas de deuxième cycle ni de révision réelle dans cet essai limité à un cycle.

Le succès du draft et des deux rapports prouve que le refus de schéma n'empêche plus ces appels structurés. Il ne prouve pas que le fournisseur répond toujours à temps ou que les cinq agents ont validé une analyse réelle.

### 15.4 Audit des citations du draft réel

`experiments/multiagent/simple-real-source-check.json` contient une vérification déterministe en lecture seule : **trois citations non littérales** ont été détectées.

Les sources existent, leur provenance est correcte, et les pages/articles/références concordent. En revanche, les chaînes fournies dans `quote` ne correspondent pas littéralement au texte source. Il ne faut pas transformer ces écarts en PASS simplement parce que les métadonnées sont bonnes.

Le résultat reste provisoire. La reprise doit vérifier une correction effective de ces citations et le soutien sémantique des affirmations.

Cet audit n'a pas modifié le checkpoint historique. Le correctif de conservation des remarques a été ajouté après cet essai ; les futurs arrêts doivent conserver ces anomalies dans les remarques de l'analyse, mais il ne faut pas prétendre que les anciens événements ont été réécrits.

### 15.5 Délai configurable après observation du timeout

Variable :

```text
MULTIAGENT_AGENT_TIMEOUT_SECONDS=120
```

- Défaut 120 secondes pour les nouvelles analyses.
- Valeur bornée entre 10 et 180 secondes.
- Toujours limitée au temps global restant.
- Valeur enregistrée dans le checkpoint.
- Anciennes analyses sans ce champ : repli sur 80 secondes pour préserver leur configuration.

La configuration et les bornes sont testées localement. **Aucun nouvel appel fournisseur n'a été effectué uniquement pour affirmer que 120 secondes résout les timeouts.** Une durée supérieure ne garantit ni disponibilité ni correction de la réponse.

---

## 16. Historique réel des essais et expériences en base

Un contrôle en lecture seule lors de la rédaction retrouve quatre analyses réelles, toutes actuellement BLOCKED :

| Analyse | Signification |
|---|---|
| `d3ac32ac-ff4e-44f7-9e5b-a24e89735b87` | Ancien essai lié à une expérience arrêtée sur Google 503 |
| `b5d07766-526c-461c-8fde-df800b8d1f3c` | Essai refusé avant correction du schéma, Google 400 |
| `c5adec28-acdd-4447-b9bc-ad2b94f5f20c` | Autre essai refusé avant correction, visible dans le retour utilisateur |
| `16e620f9-cc5a-4f16-81fa-fb21bfc9bb66` | Nouveau draft réel après correction, deux contrôles reçus, arrêt timeout |

Trois expériences appariées réelles sont conservées :

| Expérience | État | Configurations prévues | Notes disponibles | Arrêt observé |
|---|---|---:|---:|---|
| `cee28ef7-77e3-45ae-ac4e-daa1a97fd7f5` | BLOCKED | 40 | 0 | Google 503 UNAVAILABLE |
| `d0a6f85c-e468-433a-bf97-cc1810914f2e` | BLOCKED | 40 | 0 | Google 400 INVALID_REQUEST |
| `f93da0a1-b73e-4024-9be2-828d8e399949` | BLOCKED | 40 | 0 | Google 400 INVALID_REQUEST |

Chaque expérience s'est arrêtée après une tentative LLM enregistrée. Il serait trompeur de cumuler ces répétitions comme trois scénarios différents évalués avec succès.

Les anciens essais doivent rester visibles comme observations historiques. Ils ne se corrigent pas rétroactivement quand le code change. Le bouton de relance doit créer une nouvelle analyse, avec une nouvelle clé d'idempotence et une deadline neuve.

Les tests QA synthétiques de la dernière vérification ont été nettoyés. Le manifeste final indique `synthetic_runs_remaining: []`.

---

## 17. Refonte UX ciblée réalisée après le retour utilisateur

### 17.1 Problème initial

L'utilisateur voyait :

- De nombreux contrôles techniques avant même de poser une question.
- Des cartes d'agents vides après un échec initial.
- Plusieurs formulations du même message d'erreur.
- Une longue liste d'analyses avec des questions identiques.
- Quarante lignes « Non exécutée » dans l'évaluation.
- Des graphiques de temps et de cycles malgré zéro réponse évaluée.

Même si ces états reflétaient des données réelles, leur présentation ne permettait pas de comprendre ce qui fonctionnait et ce qui avait échoué.

### 17.2 Page d'analyse simplifiée

Le parcours principal devient :

1. Saisir une question.
2. Cliquer sur **Lancer l'analyse**.
3. Lire la réponse ou une explication de l'arrêt.
4. Déplier les sources et vérifications si nécessaire.

Changements réalisés :

- Une zone de saisie principale et une action claire.
- **Utiliser un exemple** remplit le formulaire sans appel Gemini.
- Contexte optionnel replié.
- Méthode, mode, Top-K, cycles et délai sous **Réglages avancés**.
- Historique compact replié, conservant recherche, ouverture et suppression.
- Une analyse ouverte affiche sa question enregistrée au lieu d'un formulaire vide ambigu.
- **Poser une autre question** réouvre le formulaire.
- **Réessayer cette question** crée une nouvelle demande à partir de la configuration précédente.
- Une erreur claire, avec distinction entre retrieval réussi et rédaction échouée.
- Pas de cinq cartes vides en l'absence de draft.
- **État des cinq agents** repliable ; aucune animation de travail fictive.
- **Réponse provisoire — vérification incomplète** pour un résultat non validé.
- Sources sous **Consulter les N sources retrouvées**.
- Chronologie, versions, remarques, budgets et exports sous les détails d'exécution.
- Annulation distincte : **Analyse annulée**, plutôt qu'un titre générique de panne de génération.

### 17.3 Page d'évaluation simplifiée

Nouvelle entrée lisible : **Comparer une réponse simple et une réponse vérifiée**.

- Accès explicite à la page de question libre.
- Étape 1 : choisir un scénario et lire sa description.
- Un seul scénario par défaut, budget initial d'interface 32 appels.
- Options du lot complet et budget détaillé repliés.
- Confirmation Free conservée avant exécution fournisseur.
- Bouton **Tester ce scénario**.
- Étape 2 : lire les résultats d'un essai sélectionné dans une liste déroulante.
- Si aucune réponse n'est notée : une explication unique, aucun classement ni note inventée.
- Aucun tableau par défaut de quarante configurations non exécutées.
- Aucun graphique de score, de durée ou de cycles trompeur en l'absence de qualité évaluée.
- Diagnostic des configurations commencées disponible dans les détails.
- Exports, protocole et vingt scénarios toujours disponibles dans des sections repliables.

Les règles de scoring, l'orchestration et les anciens benchmarks n'ont pas été remplacés par cette simplification.

### 17.4 Navigation et style

Navigation phase 2 : **Poser une question**, **Comparer les résultats**, thème clair/sombre et retour au produit.

Mise en page plus compacte, largeur de lecture maîtrisée, panneaux techniques secondaires et responsive vérifié à 390, 768 et 1440 px. Aucun redesign global du reste du produit.

---

## 18. Tests : résultats, portée et preuves exactes

### 18.1 Backend

Dernière suite complète pertinente : **191 tests réussis**, aucun échec final.

Preuve :

```text
experiments/multiagent/simple-backend-tests.log
```

La suite comprend les tests historiques et les nouveaux tests multi-agents. Les nombres 52, 76, 108, 188 vus dans d'anciens checkpoints sont des états antérieurs, pas le dernier total.

Tests ciblés du correctif fournisseur : 48 réussis au moment de cette vérification, puis ajout de deux tests de robustesse avant la suite complète à 191.

Tests importants :

- Schémas et rôles.
- Boucle de révision et nouveaux contrôles.
- Contrôles de citations et provenance.
- Sources insuffisantes et références incohérentes.
- Deadline, limites, annulation et non-progression.
- Reprise sans rejouer les appels réussis.
- Idempotence et isolation.
- Scoring et erreurs critiques.
- Exports et logs.
- Simplification du schéma fournisseur sans perte de validation locale.
- Préservation des remarques après échec d'un contrôleur.
- Bornes du timeout individuel.

Les tests déterministes avec réponses simulées ne prouvent pas le comportement réel du fournisseur sur toutes les questions.

### 18.2 Frontend et build

Dernières vérifications :

- TypeScript typecheck réussi.
- Lint frontend réussi.
- Build de production réussi.
- Ruff ciblé réussi.
- `git diff --check` réussi.

Artefacts :

```text
simple-typecheck.log
simple-lint.log
simple-final-lint.log
simple-final-build.log
simple-cancel-build.log
simple-controls-build.log
simple-controls-start.log
simple-cancel-start.log
```

Le dernier build frontend est celui après correction du libellé d'annulation : `simple-cancel-build.log`. Le backend et le worker déployés contiennent le schéma fournisseur corrigé, le nouveau timeout et la préservation des remarques.

Cinq tests frontend NDJSON ont été réussis dans le précédent checkpoint phase 2. Ne pas les présenter comme cinq nouvelles exécutions lors de la dernière simplification ; cette dernière a surtout ajouté les validations Chromium ci-dessous.

### 18.3 Chromium — UX simplifiée : cinq groupes

Script : `scripts/browser_multiagent_simple_check.py`.

Preuve : `experiments/multiagent/simple-browser-check.json`.

Contrôles :

1. Question, exemple, action principale, paramètres repliés et absence de faux agents actifs.
2. Ancien échec réel expliqué, sources conservées et relance avec nouvelle clé.
3. Lecture du vrai draft récent : provisoire, matrice, deux rapports, PDF, rechargement et exports.
4. Un scénario par défaut dans l'évaluation ; pas de quarante lignes ni faux graphiques.
5. Responsive 390/768/1440, sombre et aucune exception JavaScript.

Les POST de nouvelle analyse et de démarrage d'expérience sont **interceptés explicitement** pour tester les paramètres sans consommer Gemini ni créer de données réelles. Les lectures de résultats existants utilisent les véritables API.

### 18.4 Chromium — historique réel : quatre groupes

Script : `scripts/browser_multiagent_evaluation_check.py`.

Preuve : `experiments/multiagent/evaluation-browser-check.json`.

- Expérience réellement arrêtée, présentation compacte sans notes fictives.
- Corrélation réelle checkpoint PostgreSQL / journal JSONL après redémarrage.
- Exports JSON/CSV/HTML/PDF cohérents avec l'expérience sauvegardée.
- Responsive, thème sombre et aucun graphique trompeur.

Aucun nouvel appel fournisseur dans ces contrôles.

### 18.5 Chromium — parcours complet : huit groupes

Script de test : `scripts/browser_multiagent_check.py`.

Wrapper : `scripts/run_multiagent_simple_qa.py`.

Preuves : `experiments/multiagent/browser-check.json` et `simple-full-qa.log`.

Ce parcours utilise :

- Les vrais PostgreSQL, Redis, RQ et Qdrant.
- Le vrai moteur documentaire et les six index existants.
- Une API QA locale sur 8001.
- Un worker QA sur une file dédiée `bam-multiagent-qa`.
- Un fournisseur **explicitement simulé**, sans requête Gemini.

Huit groupes réussis : création/idempotence, draft, quatre contrôleurs parallèles, correction et nouveau cycle ; versions et matrice ; sources PDF ; logs et téléchargements ; historique ; annulation ; panne fournisseur ; scénarios et navigation historique.

Le scénario simulé provoque volontairement une preuve manquante au premier cycle, puis une correction au second. Il démontre la mécanique logicielle, pas une amélioration scientifique de la qualité juridique réelle.

Les données synthétiques créées sont supprimées à la fin. Les processus QA dédiés sont arrêtés. Le worker de production n'est pas remplacé.

### 18.6 Incidents pendant les tests, corrigés ou distingués

- Un mock de route interceptait aussi GET `/runs` et renvoyait un objet au lieu d'une liste : erreur de test corrigée en n'interceptant que POST.
- Des sélecteurs Chromium correspondaient à l'ancienne interface : adaptés aux sections désormais repliées et aux nouveaux libellés.
- Le test d'annulation a révélé un vrai défaut UX : CANCELLED présentait un titre générique de génération échouée ; corrigé puis testé.
- Un essai QA interrompu a laissé deux analyses synthétiques ; elles ont été identifiées et nettoyées sans toucher les analyses utilisateur.
- Le dernier parcours complet a ensuite réussi ses huit groupes, avec nettoyage attesté.

Ces incidents ne doivent ni être masqués ni être présentés comme des erreurs encore présentes après leur correction.

---

## 19. Captures et artefacts utiles pour examiner la nouvelle interface

Dans `experiments/multiagent/` :

| Artefact | Usage |
|---|---|
| `simple-analysis-desktop.png` | Formulaire simplifié |
| `simple-analysis-error.png` | Explication d'un ancien essai bloqué |
| `simple-evaluation-empty.png` | Évaluation sans notes disponibles |
| `simple-mobile.png` | Responsive sombre |
| `simple-real-provisional.png` | Draft Gemini réel et contrôles incomplets |
| `decision-matrix.png` | Matrice de décision du test logiciel identifié |
| `simple-final-verification.json` | Manifeste le plus récent des résultats |
| `schema-fixed-rag-real.json` | Résultat fournisseur réel après correction |
| `simple-real-source-check.json` | Trois anomalies de citation du draft réel |
| `delivery-preservation.json` | Préservation des index/benchmarks et déploiement |
| `dataset_verification.json` | Sources des vingt scénarios |
| `results.json`, `results.csv`, `analysis.md`, `final_report.pdf` | Expérience scientifique historique partielle, pas vingt paires réussies |

Les captures des tests simulés et les captures de résultats réels ne doivent pas être mélangées dans une présentation académique.

---

## 20. Infrastructure et configuration constatées

Au contrôle de rédaction, les six services étaient **running / healthy** : frontend, backend, PostgreSQL, Qdrant, Redis et worker.

Les URLs suivantes répondaient HTTP 200 :

| URL | Fonction |
|---|---|
| `http://localhost:3000` | Application RAG |
| `http://localhost:3000/multiagent` | Analyse simplifiée |
| `http://localhost:3000/multiagent/evaluation` | Expériences phase 2 |
| `http://localhost:8000/api/v1/readiness` | État des dépendances |

Autres accès : `http://localhost:8000/docs`, Qdrant sur 6338, PostgreSQL sur 5438, Redis sur 6388. Les ports Docker sont liés à loopback, pas exposés publiquement par cette configuration.

Volumes :

- PostgreSQL : volume Compose `pg`.
- Qdrant : volume Compose `qd`.
- Redis : volume externe `bam-rag-redis`, AOF activé avec fsync everysec.
- Backend et worker : `./data:/app/data`.

### Variables serveur

Noms utiles, sans divulgation de valeurs secrètes :

```text
DATABASE_URL
QDRANT_URL
REDIS_URL
EMBEDDING_MODEL
GEMINI_API_KEY
GEMINI_MODEL
MULTIAGENT_AGENT_TIMEOUT_SECONDS
MULTIAGENT_API_URL
MULTIAGENT_QUEUE
```

Le backend **et** le worker reçoivent `.env`, puis `.env.local` si présent, via `env_file` dans Compose. Un simple fichier `.env.local` Next.js ne suffirait pas sans ce passage côté serveur.

Le modèle observé est `gemini-3.6-flash`. Une réponse réelle a confirmé son usage dans cet environnement ; ne pas supposer que sa disponibilité ou ses quotas seront identiques dans une autre session ou un autre projet Google.

Une modification de `.env.local` nécessite de recréer les conteneurs concernés pour être prise en compte ; `restart` seul ne recharge pas les variables injectées à la création. Ne pas recréer le worker au milieu d'une tâche utile.

Vérification sans imprimer la clé :

```bash
docker compose exec -T backend python -c 'import os; print("Clé présente :", bool(os.getenv("GEMINI_API_KEY"))); print("Modèle :", os.getenv("GEMINI_MODEL"))'
```

Ne pas afficher `docker compose config` ou `docker inspect` intégralement dans une conversation si des secrets y sont interpolés.

---

## 21. Commandes de démarrage et de contrôle

Toutes les commandes suivantes supposent le dossier `bam-rag-lab`.

### 21.1 Démarrer avec les images déjà construites

```bash
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --no-build
docker compose ps
curl --fail http://127.0.0.1:8000/api/v1/readiness
```

Si le volume Redis externe est réellement absent sur une nouvelle installation, sa création non destructive est :

```bash
docker volume create bam-rag-redis
```

Ne pas utiliser `docker compose down -v`, `docker volume prune` ou un reset SQL pour résoudre un problème d'interface.

### 21.2 Reconstruire seulement un service modifié

Exemple frontend :

```bash
docker compose -f docker-compose.yml -f docker-compose.offline.yml build frontend
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --no-deps --no-build frontend
```

Exemple backend/worker, **seulement après vérification qu'aucun traitement utile n'est en cours** :

```bash
docker compose -f docker-compose.yml -f docker-compose.offline.yml build backend worker
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --no-deps --no-build backend worker
```

Le profil offline dépend de caches locaux (`backend/wheelhouse`, `frontend/node_modules`, modèles) ignorés par Git. Il n'est pas automatiquement utilisable sur un PC fraîchement cloné.

### 21.3 Tests backend

```bash
PYTHONPATH=backend:. OMP_NUM_THREADS=2 HF_HUB_OFFLINE=1 .venv/bin/python -m pytest backend/tests -q
```

Test ciblé :

```bash
PYTHONPATH=backend:. OMP_NUM_THREADS=2 HF_HUB_OFFLINE=1 .venv/bin/python -m pytest backend/tests/test_multiagent.py -q
```

Ruff ciblé :

```bash
.venv/bin/ruff check backend/app/multiagent backend/tests/test_multiagent.py
```

### 21.4 Frontend

Sur cette machine, Node peut être sélectionné ainsi :

```bash
export PATH="/home/timsilo/.nvm/versions/node/v22.22.3/bin:$PATH"
```

Puis :

```bash
cd frontend
npm run typecheck
npx next lint
npm run build
```

Ces commandes sont fournies pour la reprise. Il n'est pas nécessaire de refaire immédiatement un build déjà réussi sans nouvelle modification pertinente.

### 21.5 Chromium sans appel Gemini

Depuis la racine du projet, application démarrée :

```bash
.venv/bin/python scripts/browser_multiagent_simple_check.py
.venv/bin/python scripts/browser_multiagent_evaluation_check.py
.venv/bin/python scripts/run_multiagent_simple_qa.py
```

Les deux premiers lisent des résultats existants ; les écritures de vérification du premier sont interceptées. Le troisième crée des analyses synthétiques avec un fournisseur simulé, une API et un worker QA dédiés, puis nettoie les données de test.

Chromium/Playwright et les dépendances locales doivent déjà être disponibles. Ne pas installer ou télécharger de nouveau navigateur sans vérifier l'existant.

### 21.6 Journaux et inspection ciblée

```bash
docker compose logs --tail 80 backend worker
curl --fail http://127.0.0.1:8000/api/v1/multiagent/runs/16e620f9-cc5a-4f16-81fa-fb21bfc9bb66
```

La réponse détaillée peut contenir le contexte d'une analyse : éviter de la recopier intégralement dans un espace public.

---

## 22. Plan de reprise conseillé, sans reconstruire le projet

### Étape 1 — Lire les bonnes preuves

Lire ce rapport puis :

1. `experiments/multiagent/simple-final-verification.json`.
2. `docs/PROGRESS.md`, sections du 24 novembre.
3. `docs/FINAL_VERIFICATION.md`, sections du 24 novembre.
4. `backend/app/multiagent/agents.py`, `engine.py`, `tools.py`.
5. Le draft réel et `simple-real-source-check.json`.

Ne pas conclure à partir d'un seul ancien rapport que Gemini n'a jamais généré de draft dans cette phase.

### Étape 2 — Vérifier sans perturber

- `git status`, services, readiness.
- Absence de tâche utile avant tout redémarrage.
- Configuration de modèle et présence de clé, sans afficher la clé.
- Sources réellement déployées si une divergence est suspectée.
- Aucun autre job d'expérimentation déjà lancé pour éviter des appels doublons.

### Étape 3 — Une vraie exécution bornée

Le projet Free a déjà été confirmé ; ne pas multiplier les demandes de confirmation ordinaires. Vérifier seulement qu'aucune nouvelle configuration n'introduit une facturation ou un service non autorisé.

Créer une **nouvelle** analyse, idéalement sur une question documentaire limitée, avec un budget suffisant pour une correction et deux cycles. Enregistrer sa configuration et ses appels. Ne pas essayer de ressusciter le run du 23 novembre avec une deadline expirée.

Objectif : recevoir les quatre rapports, observer une remarque utile, vérifier qu'une citation est corrigée sans invention, puis repasser les quatre contrôles. Si le fournisseur expire encore, conserver les sorties réussies et arrêter proprement plutôt que relancer tout en boucle.

### Étape 4 — Inspecter la qualité réelle

- Reconstituer les passages depuis les offsets.
- Vérifier citations littérales, pages, articles et textes juridiques.
- Examiner le soutien des affirmations, pas seulement les IDs.
- Contrôler les hypothèses et les limites du corpus fin 2023.
- Vérifier que les options et recommandations sont conditionnelles et fondées.
- Ne pas réduire les contrôles de référence pour obtenir artificiellement VALIDATED.

### Étape 5 — Expérimentation progressive

Commencer par un scénario apparié, et non par vingt d'un coup. Une fois une paire réelle et notée disponible, inspecter le score et ses justifications avant d'étendre le banc.

La reprise d'une expérience traite seulement les configurations `NOT_RUN`. Une ligne déjà échouée reste une observation échouée. Pour retester une ligne en échec avec le correctif actuel, créer une nouvelle expérience identifiée, sans remplacer l'ancienne.

Le script `scripts/run_multiagent_experiment.py --confirm-free-tier` lance par défaut jusqu'à vingt scénarios et 180 appels : **ne pas l'utiliser comme simple smoke test**. Le bouton d'interface « Tester ce scénario » est plus approprié pour un premier essai borné.

### Étape 6 — Mettre à jour les preuves

Après correction utile : tests ciblés, vérification API et navigateur adaptée, puis mise à jour de `docs/PROGRESS.md` et `docs/FINAL_VERIFICATION.md`. Ne relancer les contrôles plus larges que si le changement ou un échec le justifie.

Ne pas annoncer vingt expériences réussies si le fournisseur ne les permet pas. Conserver les lignes non exécutées et les raisons exactes.

---

## 23. Risques de reprise et pièges connus

### 23.1 Confondre les générations de documents

`experiments/multiagent/final-verification.json` est un manifeste historique du 23 novembre, avec 188 tests et pas de draft réel réussi à cet instant.

Le manifeste plus récent est :

```text
experiments/multiagent/simple-final-verification.json
```

Il indique 191 tests, la simplification UX et le draft réel partiel. Les deux fichiers ne se contredisent pas s'ils sont lus comme des checkpoints datés.

### 23.2 Relancer un générateur de rapport ancien

`scripts/write_multiagent_final_report.py` contient encore des formulations et nombres du précédent checkpoint, notamment 188 tests et une génération réelle totalement bloquée à cette date.

**Ne pas relancer ce générateur sans l'actualiser ou écrire dans un nouvel emplacement.** Il peut réécrire une documentation plus récente avec des conclusions historiques dépassées.

De même, `run_multiagent_experiment.py` exporte vers les noms génériques `results.json`, `results.csv`, `analysis.md` et `final_report.pdf`. Préserver une copie versionnée si une nouvelle expérience doit remplacer ces fichiers d'export, sans perdre la trace de l'expérience précédente en base.

### 23.3 Afficher un vieux résultat et croire que le correctif a échoué

L'interface garde les anciennes analyses 400/503. Le changement de code ne transforme pas ces données en résultats réussis. Il faut regarder l'identifiant de l'essai, sa date et son modèle/configuration, puis créer une nouvelle demande au besoin.

Un rechargement forcé du navigateur peut être nécessaire après le déploiement frontend : Ctrl+Shift+R.

### 23.4 Traiter un délai plus long comme une preuve de correction

Le nouveau timeout 120 s est un réglage de robustesse, pas une validation fournisseur. Ne pas annoncer qu'il a résolu tous les problèmes sans un nouvel essai réel réussi.

### 23.5 Assouplir la preuve pour « faire fonctionner » la démo

Les citations non littérales détectées dans le draft récent sont de vraies anomalies de contrôle. Ne pas les ignorer, ne pas inventer une citation exacte, ne pas mettre le résultat en VALIDATED manuellement.

### 23.6 Confondre simulation et expérience

La simulation QA prouve le fonctionnement de la boucle logicielle. Elle ne doit jamais remplir `results.csv` comme expérience réelle, produire une moyenne scientifique ou être présentée comme une réponse Gemini.

### 23.7 Supprimer des données hors périmètre

Ne nettoyer que les identifiants synthétiques créés par le test en cours et confirmés comme tels. Les analyses en échec de l'utilisateur doivent rester conservées. Une erreur historique n'est pas une donnée jetable.

---

## 24. État Git et publication

Remote configuré au contrôle de rédaction :

```text
origin = git@github.com:CHAKRAbdedaym/bam-rag-intelligence-lab.git
```

Derniers commits locaux observés :

```text
b16fa16  Améliorer l’interface, ajouter la présentation et fiabiliser les références de comparaison
62a0a8f  Fonder la génération sur les sources et expliquer la comparaison scientifique
029aea0  Consigner la publication Hybrid et normaliser le CSV
```

Ce contrôle ne vérifie pas l'état distant ni les permissions GitHub actuelles. Le dépôt a été demandé privé dans l'historique de la conversation ; ne pas supposer qu'une lecture du remote constitue une vérification de visibilité.

**La phase 2 et ses corrections récentes comportent encore de nombreux fichiers modifiés ou non suivis.** En particulier `backend/app/multiagent/`, `frontend/src/app/multiagent/`, les scripts QA et les nouveaux documents ne sont pas tous dans un commit.

Ne pas faire `git reset --hard`, `git clean -fd` ou un checkout écrasant. Cela détruirait potentiellement toute la nouvelle phase et ses preuves locales.

Aucun commit ni push n'a été réalisé pour la dernière mission. Les autorisations anciennes de push pour des versions antérieures ne doivent pas être réutilisées pour ignorer la dernière instruction « ne pousse pas ».

Auteur demandé pour d'éventuels futurs commits autorisés : **CHAKRAbdedaym**, sans ajout automatique de coauteur. Ne pas modifier l'historique déjà publié pour changer les auteurs.

---

## 25. Documentation de référence

### Projet et première phase

- `README.md` : utilisation et démarrage.
- `docs/ARCHITECTURE.md` : architecture générale.
- `docs/RAG_PIPELINE.md` : pipeline documentaire et retrieval.
- `docs/CHUNKING_METHODS.md` : algorithmes.
- `docs/METADATA.md` : hiérarchie, contextualisation et provenance.
- `docs/EVALUATION.md` : métriques de retrieval.
- `docs/HYBRID_RAG.md` : RRF, déduplication, historique et résultats Hybrid.
- `docs/COMPARISON_AND_GROUNDING.md` : comparaison pédagogique et contexte Gemini.
- `docs/SCIENTIFIC_RESULTS.md` : mesures et limites des expériences historiques.
- `docs/GEMINI_DIAGNOSTIC.md` : diagnostic du chat RAG classique.
- `docs/GUIDE_ACADEMIQUE.md` : vocabulaire et distinctions pour la soutenance.
- `docs/DEPLOYMENT.md`, `docs/INSTALLATION_AMI.md` : installation et partage.

### Nouvelle phase

- `docs/MULTIAGENT_ARCHITECTURE.md`.
- `docs/MULTIAGENT_WORKFLOW.md`.
- `docs/MULTIAGENT_EVALUATION.md`.
- `docs/MULTIAGENT_OPTIMIZATION.md`.
- `docs/MULTIAGENT_FINAL_REPORT.md`.
- `docs/MULTIAGENT_ACCEPTANCE.md`.

### État chronologique et preuves

- `docs/PROGRESS.md`.
- `docs/FINAL_VERIFICATION.md`.
- `docs/ACCEPTANCE_CHECKLIST.md`.
- Les manifestes JSON datés dans `experiments/multiagent/`.

L'ordre de lecture doit privilégier les mises à jour du 24 novembre pour les corrections UX et fournisseur, sans supprimer les preuves historiques du 23 novembre.

---

## 26. Grille de disponibilité actuelle

| Élément | Statut honnête | Commentaire |
|---|---|---|
| PDF original et texte extrait | VALIDÉ dans les travaux précédents | 1 268 pages, corpus conservé |
| Six index existants | VALIDÉ | Comptages et préservation vérifiés |
| Retrieval fixe / récursif / sémantique / hybride | VALIDÉ logiciellement et sur données réelles | Pas de nouvel index Hybrid |
| Historique des assistants classiques | VALIDÉ dans les contrôles antérieurs | Préservé |
| Benchmark de retrieval | VALIDÉ avec limites d'annotation | 65 questions, pas de certification humaine |
| Cinq agents et rôles | VALIDÉ logiciellement | Schémas et orchestration présents |
| Boucle révision / recontrôle | VALIDÉ avec fournisseur simulé | Services réels, deux cycles exercés |
| Logs JSONL et checkpoints | VALIDÉ logiciellement et en intégration | Persistance et exports contrôlés |
| Réponse graphique / matrice | VALIDÉ logiciellement | Données structurées, pas décoratives |
| Refus Google 400 de schéma | CORRIGÉ ET VÉRIFIÉ | Draft et deux rapports réels reçus |
| Draft Gemini multi-agents réel | VALIDÉ comme exécution, pas comme avis | Résultat provisoire enregistré |
| Quatre contrôleurs réels terminés | BLOQUÉ dans le dernier essai | Deux délais dépassés |
| Révision réelle des trois citations non littérales | À FAIRE | Détection attestée, pas de correction réelle démontrée |
| Analyse réelle entièrement contrôlée | NON VALIDÉE | Ne pas afficher VALIDATED artificiellement |
| Vingt scénarios et références | PRÉPARÉS ET CONTRÔLÉS PAR AGENT | Pas de revue juridique indépendante |
| Vingt paires scientifiques réelles | BLOQUÉ / NON EXÉCUTÉ COMPLÈTEMENT | Zéro paire notée disponible |
| Scores multi-agents réels comparatifs | INDISPONIBLES | Ne pas réutiliser les scores du retrieval |
| Interface simplifiée | VALIDÉE DANS CHROMIUM | Desktop, tablette, mobile et sombre |
| Tests backend | VALIDÉ | 191 réussis |
| Typecheck / lint / build | VALIDÉ | Version déployée |
| Publication des derniers changements | NON EFFECTUÉE | Aucune autorisation actuelle de push |

---

## 27. Message prêt à transmettre au prochain ChatGPT / Codex

> Tu reprends BAM RAG Intelligence Lab, un projet existant situé dans `bam-rag-lab/`. Lis ce rapport avant de modifier le code. Préserve les six index Qdrant, les 28 106 vecteurs, les conversations et tous les benchmarks historiques. Ne réindexe pas et ne reconstruis pas le projet.
>
> La phase multi-agents est implémentée dans `backend/app/multiagent/` et intégrée aux routes `/multiagent` et `/multiagent/evaluation`. La dernière intervention a simplifié l'interface et corrigé un refus Google 400 causé par la complexité du schéma JSON. `provider_schema` simplifie seulement le schéma de décodage ; Pydantic conserve ses validations complètes.
>
> Un essai réel existe : `16e620f9-cc5a-4f16-81fa-fb21bfc9bb66`. Gemini a produit un draft et deux rapports. Deux autres contrôleurs ont expiré. Un audit déterministe détecte trois citations non littérales. Le résultat est provisoire, pas juridiquement validé. Le nouveau défaut de timeout individuel est 120 s pour les nouvelles analyses, sous deadline globale 900 s, mais son efficacité fournisseur n'a pas été attestée par un nouvel essai.
>
> 191 tests backend, typecheck/lint/build et les parcours Chromium sont réussis. La boucle complète de révision a été exercée avec PostgreSQL/Redis/RQ/Qdrant réels et un fournisseur explicitement simulé. Cela ne constitue pas une expérience Gemini réelle. Les vingt scénarios sont préparés et sourcés par agent ; aucune paire scientifique réelle n'est notée à ce jour.
>
> Commence par lire `experiments/multiagent/simple-final-verification.json`, les sections du 24 novembre de `docs/PROGRESS.md` et `docs/FINAL_VERIFICATION.md`, puis le code des agents et les preuves du run réel. Vérifie les services et jobs sans interruption inutile. La priorité est une exécution réelle bornée avec les quatre contrôles, correction des citations puis nouveau contrôle. Ensuite seulement, fais progresser l'évaluation appariée scénario par scénario. Le projet Google a été confirmé Free sans facturation ; n'engage aucune dépense, ne contourne aucun quota et ne multiplie pas les appels sans objectif précis.
>
> Garde l'interface simple et en français. Ne transforme pas les cosinus/RRF en notes scientifiques. N'utilise jamais 57,22/100, score historique du retrieval, comme score de qualité multi-agents. Ne supprime pas les anciens essais en échec. Ne pousse rien sur GitHub sans nouvelle demande. Les fichiers phase 2 sont encore en partie non suivis : aucun reset ou clean destructif. Mets à jour les preuves après chaque correction et indique précisément ce qui est réel, simulé, non testé ou bloqué.

---

## 28. Conclusion de passation

Le projet n'est ni une simple maquette ni un système juridiquement entièrement validé. La base RAG est réelle, indexée, mesurée et préservée. La nouvelle phase dispose d'une orchestration durable, d'une boucle contrôlée, d'outils documentaires et d'une interface simplifiée testée.

La prochaine étape utile est ciblée : **faire aboutir une analyse réelle avec ses quatre contrôleurs et ses corrections, puis mesurer les vingt scénarios sans inventer de résultats**. Il n'y a aucune raison de recommencer l'extraction, le chunking, les index ou la refonte complète du frontend pour poursuivre ce travail.

---

## 29. Mise à jour après remplacement de la clé — 24 novembre 2026

La nouvelle clé fournie par l’utilisateur a été remplacée dans `.env.local` (ignoré Git, permissions 600), sans être imprimée ni copiée dans la documentation. Aucun job actif avant recréation du backend et du worker, sans build. Présence et égalité de la clé vérifiées dans les deux conteneurs. Modèle conservé : `gemini-3.6-flash`. Projet Free confirmé ; aucune facturation activée.

Vérifications effectuées :

- Génération minimale réelle depuis le conteneur : « Bonjour. », deux événements de streaming, succès en 6,279 s (`experiments/gemini-key-rotation-20261124-minimal.json`).
- Vrai RAG Hybrid dans Chromium : question sur l’objectif principal de BAM, réponse française, citations [S2] vers loi 40-17 / article 6 / page PDF 21, cinq événements NDJSON, sauvegarde et réouverture après rechargement vérifiées. Durée du parcours 88,123 s ; zéro exception JavaScript (`gemini-key-rotation-20261124-rag-check.json`).
- Huit configurations de retrieval (quatre méthodes × deux modes) testées à K=2 sans génération, provenance des seize passages contrôlée ; aucun nouvel index (`gemini-key-rotation-20261124-retrieval.json`).
- Suite backend : 191 tests réussis en 11,41 s. Six services sains ; six collections et 28 106 vecteurs préservés ; scan des bundles client sans nouvelle clé.
- Un véritable essai multi-agents borné a été exécuté sur le scénario utilisateur d’agrément / sous-traitance : run `713705ad-a067-4cb1-8611-962e961fd478`, Hybrid contextualisé, K=5, deux cycles maximum, douze appels maximum, quatre recherches maximum, deadline 600 s, timeout individuel 120 s. Il a produit un draft réel mais s’est arrêté sur **Google 503 UNAVAILABLE** pendant les contrôles : cinq appels tentés, zéro rapport terminé, cinq remarques conservées, durée totale 73,18 s. Aucun cycle de correction réel complet ; aucune validation juridique globale. Preuve `experiments/multiagent/key-rotation-20261124-result.json`. La nouvelle clé ne supprime donc pas l’indisponibilité du fournisseur.
- Liste de modèles consultée sans génération. Un contrôle réel unique du vérificateur de références sur `gemini-2.5-flash`, pourtant listé, a reçu **404 NOT_FOUND** : modèle inaccessible à ce projet. Aucun basculement silencieux et modèle 3.6 conservé (`key-rotation-20261124-alternative-model.json`).

Le statut reste **FONCTIONNEL AVEC LIMITATIONS** : clé et chat RAG réel validés ; contrôles multi-agents réels toujours bloqués par Google 503. Aucun benchmark historique ni dataset réécrit, aucune réindexation, aucun push. Aucun nouveau build frontend nécessaire : changement de configuration serveur uniquement. Ne pas promettre que tous les agents fonctionnent réellement à partir du seul succès du chat. Bilan consolidé : `experiments/gemini-key-rotation-20261124-final.json`.

---

## 30. Préparation de la publication publique — 19 décembre 2026

L’utilisateur a explicitement demandé de pousser la dernière version sur son dépôt GitHub et de le rendre public. Cette demande remplace, pour cette publication, les anciennes interdictions de push et le choix privé. Une copie de ce rapport est désormais incluse dans le dépôt sous `rep/final.md` ; le rapport original du workspace reste conservé. Le code est publié avec ses preuves historiques et leurs limites, sans clé API ni journaux privés du volume `data`. Les instructions de clonage utilisent maintenant HTTPS. Aucun déploiement public de l’application n’est effectué ; rendre le code public ne lance pas les services et ne transfère pas les bases locales. Les sections précédentes restent des checkpoints datés, et ne doivent pas être lues comme des vérifications répétées le 19 décembre.
