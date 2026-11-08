# Architecture réalisée

## Vue d’ensemble

Le monorepo comprend une interface Next.js App Router, une API FastAPI et un worker RQ. PostgreSQL conserve les objets applicatifs ; Qdrant conserve les chunks vectorisés ; Redis assure la file de traitements, leur suivi et les verrous. Les fichiers PDF, l’extraction, les modèles publics et le cache d’embeddings sont conservés dans data/. Le système est prévu pour un usage académique local mono-utilisateur.

```mermaid
flowchart LR
    U[Interface Next.js] -->|API JSON / flux NDJSON| A[FastAPI]
    A --> P[(PostgreSQL)]
    A --> Q[(Qdrant)]
    A --> R[(Redis / RQ)]
    R --> W[Worker Python]
    W --> F[PDF / extraction / cache local]
    W --> P
    W --> Q
    A -->|Génération explicitement demandée| G[Google GenAI / Gemini]
```

## Frontend

React et TypeScript strict structurent l’interface française ; Tailwind et les composants UI locaux, dont Button avec Radix Slot, fournissent les éléments visuels. TanStack Query gère les lectures et rafraîchissements ; React Hook Form/Zod gèrent les formulaires ; Lucide fournit les icônes. Recharts représente les résultats persistés et les statistiques des index. React PDF/PDF.js rend le document avec sa couche de texte.

Le frontend utilise une réécriture /api vers FastAPI : la clé Gemini reste exclusivement côté serveur. Les assistants partagent des composants, avec méthode et conversations distinctes. Les réponses sont reçues comme un flux NDJSON : événements de sources, fragments, fin ou erreur. Il ne s’agit pas d’un flux SSE au format text/event-stream. Les sources persistent avec le message pour rester consultables après réouverture.

Le laboratoire sépare comparaison ponctuelle et benchmark annoté. Le premier affiche trois retrievals et, si demandé/configuré, la génération. Le second charge des expériences persistées et n’interprète pas la similarité vectorielle comme une note de vérité juridique.

## Backend et stockage

FastAPI/Pydantic v2 valident les schémas et exposent OpenAPI. Les services de recherche, génération, contextualisation, évaluation et rapport sont explicites dans les modules Python. SQLAlchemy 2 et Alembic gèrent l’accès PostgreSQL et les migrations. Les tables sont créées par migration, pas à chaque requête.

Documents, nœuds, index, conversations, questions, comparaisons, benchmarks, jobs et jugements sont stockés dans une table générique records, identifiée par id et kind, avec payload JSON et date. Cette décision simplifie le prototype académique et la conservation des snapshots. Les relations document/parent et les schémas métier sont contrôlés dans l’application et les audits ; elles ne disposent pas toutes de clés étrangères SQL spécialisées. C’est une limite de normalisation documentée, pas une base relationnelle complète par domaine.

Qdrant reçoit des collections isolées par corpus, pages, méthode, contextualisation, révision du modèle, politique d’embeddings et paramètres. Les IDs stables permettent les upserts idempotents. L’application choisit une cohorte compatible de six collections prêtes ; les benchmarks fixent explicitement leurs versions pour ne pas suivre silencieusement une réindexation. Un état ready et un compte de points ne suffisent pas à valider scientifiquement une collection : l’audit de provenance est également exigé.

Redis utilise le volume externe bam-rag-redis, AOF et appendfsync everysec. Les jobs RQ conservent leurs IDs lors des reprises contrôlées. Les verrous limitent les opérations concurrentes, dont les messages d’une même conversation pendant leur streaming. Un hash RQ périmé ou un ancien compteur ne prouve pas l’absence d’un processus actif ; la reprise vérifie heartbeat et ownership avant réinscription.

## Pipeline de calcul

1. PyMuPDF extrait page par page texte et blocs ; la source originale reste intacte.
2. La hiérarchie détecte parties, textes, sections et articles, avec une confiance heuristique.
3. Les trois chunkers utilisent les mêmes frontières juridiques et des offsets exacts.
4. ContextEnricher ajoute séparément un contexte déterministe borné.
5. Sentence Transformers encode localement avec le modèle/révision figés ; E5 utilise query: et passage:.
6. Les vecteurs normalisés et les payloads sont indexés dans Qdrant ; la configuration reste dans PostgreSQL.
7. La recherche vectorielle retourne rangs, scores et provenance ; l’expansion hiérarchique est un mode distinct.
8. Gemini, lorsqu’il est demandé et accessible, reçoit seulement la question et le contexte sélectionné, avec instructions françaises et sources numérotées.
9. Les métriques sur passages source et les rapports exploitent des expériences figées, distinctes des jugements génératifs.

## Exploitation et limites

Docker Compose regroupe six services et des volumes persistants. Les ports publiés écoutent sur loopback ; aucune publication Internet n’est autorisée. Le backend applique migrations, limite de payload, validation des entrées, timeouts et erreurs françaises. Le profil hors réseau utilise les dépendances locales et le cache public du modèle.

Le contrôleur scripts/complete_local_pipeline.py surveille un job existant, puis lance audit, recherches réelles, benchmarks et livraison scientifique. Son PID et les artefacts experiments/ servent de checkpoint ; ils doivent être comparés aux processus/RQ réels après interruption. Une mise à jour du frontend ou du backend pendant un calcul utilise --no-deps pour préserver le worker. L’image du worker est alignée une fois le traitement utile terminé.

Les preuves courantes et blocages sont dans FINAL_VERIFICATION.md. Une génération simulée teste le code d’intégration sans valider Gemini ; une revue par agent ne devient pas une annotation humaine ; un audit de reconstruction ne certifie pas l’interprétation juridique. L’authentification multi-utilisateur et l’exposition publique ne font pas partie de ce mode local et doivent être conçues avant toute ouverture réseau.

## Ensemble Hybrid

`app/hybrid.py` réutilise les trois collections d’un mode avec une embedding partagée, regroupement par offsets et RRF. Aucun nouvel index physique. `scientific_scores.py` fournit la convention /100 et sélectionne des snapshots compatibles ; `/scientific-scores` expose le classement. L’historique existant conserve modes/messages/sources et dernière activité dans les payloads SQL, sans migration destructive. Voir HYBRID_RAG.md.
