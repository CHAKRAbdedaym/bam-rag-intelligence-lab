# Vérification finale — 8 novembre 2026

**APPLICATION FONCTIONNELLE AVEC LIMITATIONS.** Aucun test génératif Gemini réel ni certification humaine du dataset n’est revendiqué. Les vérifications historiques et incidents sont conservés dans FINAL_VERIFICATION_HISTORY.md et PROGRESS.md.

## Résultat du corpus complet

PDF original : 1268 pages, extraction complète, 18 pages sans texte, onze parties et 3871 articles détectés heuristiquement. Six collections complètes actives : 4565 chunks par mode fixe, 4635 par mode récursif, 4853 par mode sémantique. Modèle E5 multilingue figé, dimension 768, Cosine, pas de mélange d’embeddings incompatibles.

provenance-audit-1268-pages.json : **28106 chunks** parcourus, reconstruction exacte, couverture alphanumérique complète, pages/offsets, parents/articles/références/contexte et configuration vectorielle contrôlés. verification-1268-pages.json : six recherches explicitement fixées sur ces collections. Les classements diffèrent ; le test ne force pas une même source en première position.

Le job 8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64 a terminé après reprise 6 ; caches et volumes ont été conservés. Contrôleur terminé normalement après les audits et benchmarks, pipeline-state.json. Aucun traitement complet utile n’a été dupliqué.

## Expériences et second audit

- A/B/C : a4fb4e73-26a3-4c76-ab77-664933344ee7 ; 65 questions, six configurations, 390 lignes.
- D : 880a6130-e19b-4840-a46e-e46e0f11f042 ; mêmes questions/index, 390 lignes et budget 2500 tokens.
- scientific-independent-audit.json : **780 lignes recalculées par une méthode indépendante à ensembles de caractères**, six métriques cohérentes, budgets D et CSV vérifiés.
- SCIENTIFIC_RESULTS.md et rapports HTML/PDF/CSV/JSON complets issus de ces mesures. Aucune réutilisation de l’ancien benchmark de 30 pages comme preuve du corpus complet.

MRR descriptif : récursif original 0,6013 ; sémantique enrichi 0,6082. Rappel enrichi 0,7385 pour récursif/sémantique. L’expansion augmente la couverture de 0 à 0,0308 selon la configuration, avec un coût d’expansion mesuré. La conclusion générale reste non concluante : annotations relues par agent, distribution inégale et comparaisons multiples non corrigées. Dataset : 65 questions positives/67 références, onze parties ; deux défis non validés séparés.

## Tests et parcours

| Vérification | Preuve et résultat |
|---|---|
| Backend pytest | pytest.log : **76 réussis en 2,42 s**, zéro échec final |
| Ruff et formatage | tous contrôles réussis ; 20 fichiers conformes |
| Builds et TypeScript strict | images backend/frontend/worker construites ; lint/typages Next.js exécutés |
| Code déployé | deployed-code-final.json : modules SHA-256 identiques aux sources dans backend/worker |
| Intégration réelle | integration-final.log : dix contrôles PostgreSQL/Qdrant/Redis/API/PDF/conversations |
| Conversation et suivi | chat-integration-mocked-generation.json : génération simulée, retrieval/SQL/Redis réels, quatre messages, réponses précédentes exclues de la requête |
| Suite Chromium complète | browser-suite.json : **dix scripts réussis**, 8 novembre 14:33–14:38 UTC |
| Parcours worker supplémentaire | browser-benchmark-job-check.json : lancement réel depuis l’UI, RQ, SQL, métriques, graphiques/exports ; mesure temporaire nettoyée |
| Installation vierge | tests avec vrais PDF temporaires : extraction complète, cache JSON durable et réutilisation |
| Import Docker portable | dataset-docker-import.log : 67 questions importées, passages vérifiés et statuts conservés |
| Migrations | alembic-current-final.log : 001 (head) |
| Endpoints | frontend, /docs, /openapi.json, /api/v1/readiness : HTTP 200 |
| Secrets | secret-exposure-check.json ; .env/.env.local ignorés, permissions 600 ; staging contrôlé avant commit |

Les onze parcours couvrent navigation/dashboard ; les trois recherches et sources ; comparaison ; graphiques et rapports ; lecteur PDF ; microscope page/plage/article ; historique, rôles, citations et grille ; jobs ; erreurs injectées ; lecture traçable ; choix/historique d’expériences ; synthèse scientifique et isolation des exports ; lancement effectif d’un benchmark via le worker. Desktop, 768/390, sombre/clair et clavier ont été testés dans leurs scénarios. Aucun appel Gemini réel dans ces scripts, aucune erreur JavaScript non gérée finale.

## Corrections issues de l’audit

Timeout à froid du microscope corrigé par tokenizer sans poids ; parité des offsets vérifiée. Registre RQ réparé sans interrompre un processus vivant, puis reprise après arrêt réel. PDF à tableaux larges corrigé et contrôlé ; exports de comparaison/benchmark isolés. Extraction maître d’une nouvelle installation rendue autonome. Normalisation JSON des blocs au premier passage et à la relecture. Tests de citations adaptés aux rangs réellement retrouvés sur le corpus complet, sans modifier les résultats scientifiques. Les échecs antérieurs restent consignés, puis ont fait l’objet de retests réussis.

## Infrastructure, partage et limites

Six services Docker healthy, Redis/AOF et volumes persistants, code worker aligné après fin de l’indexation. Démarrage local vérifié :

```bash
docker volume create bam-rag-redis
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --no-build
```

Frontend http://127.0.0.1:3000 ; API http://127.0.0.1:8000/docs. Nouvelle machine : INSTALLATION_AMI.md et scripts/start-docker.sh. Le guide réseau sur un autre PC n’est pas présenté comme un test matériel effectué ; le profil local, les images, l’extraction vierge et la commande Docker d’import ont été vérifiés.

Dépôt privé livré à votre demande sous CHAKRAbdedaym/bam-rag-intelligence-lab. Push SSH réussi : commit source bf2893598a5abb6517b64e908d054fad59374c2f identique à la branche main distante, visibilité privée vérifiée par GitHub CLI. Auteur unique CHAKRAbdedaym, sans co-auteur. Preuve : experiments/github-delivery.json. Le PDF, le dataset et les preuves scientifiques sont partageables sans la clé, les modèles ou les volumes locaux.

Gemini : clé acceptée et modèle disponible, mais plan gratuit/quota non établis avec les accès actuels ; aucune génération réelle ni dépense engagée. Aucune validation humaine indépendante ou certification juridique exhaustive. Hiérarchie heuristique, césures ambiguës et tableaux préservés avec prudence, suivi conversationnel simple, application locale sans authentification publique. Ces limites restent visibles dans le rapport final et la checklist.
