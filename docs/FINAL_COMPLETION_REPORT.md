# Rapport final — BAM RAG Intelligence Lab

**APPLICATION FONCTIONNELLE AVEC LIMITATIONS.** Les trois phases sont implémentées, intégrées et vérifiées sur les données disponibles. La génération Gemini réelle est maintenant vérifiée sur une question sourcée ; une validation indépendante des annotations reste non réalisée ; aucune affirmation de validation intégrale n’est faite.

## 1. État au début et réalisations de cette session

Au début de cette reprise, l’hôte venait de redémarrer : conteneurs BAM et contrôleur absents, job abandonné, quatre collections complètes conservées, deux configurations sémantiques inachevées. Les expériences complètes manquaient ; l’ancien dataset et les preuves de tests ne couvraient qu’un sous-ensemble.

Le même job a été repris avec ses caches (reprise 6), sans doublon ni effacement de volume. Les deux index sémantiques ont terminé. Audit renforcé des parents, articles, contexte et configuration vectorielle ; expériences complètes A/B/C/D ; analyse par type et classement descriptif ; tableaux et PDF corrigés ; synthèse scientifique dans l’interface ; isolation des exports de comparaison/benchmark ; correction de l’ingestion sur une installation vierge ; import Docker portable du dataset ; guide d’installation pour un autre ordinateur. Un dépôt Git local a été initialisé seulement après votre nouvelle demande de publication ; aucun historique préexistant n’a été réinitialisé.

## 2. Architecture effectivement utilisée

Next.js App Router 15, React 19, TypeScript strict, Tailwind, composants UI locaux/Radix, TanStack Query, React Hook Form/Zod, Recharts, React PDF/PDF.js. Backend Python 3.13, FastAPI/Pydantic v2, SQLAlchemy 2/Alembic, PyMuPDF, Sentence Transformers/NumPy et SDK officiel Google GenAI. PostgreSQL, Qdrant, Redis/AOF et worker RQ dans Docker Compose.

Le stockage applicatif utilise une table records avec payloads JSON et discriminant de type, avec contrôles métier dans l’application et les audits. Toutes les relations ne disposent pas de tables spécialisées ou de clés étrangères SQL : cette simplification reste explicitement documentée. Mode local mono-utilisateur, ports loopback ; aucune publication publique de l’application.

## 3. Fonctionnalités par phase

Phase 1 : extraction du PDF, hiérarchie heuristique, trois véritables chunkers, ContextEnricher déterministe, embeddings locaux, six collections isolées, recherche vectorielle et expansion parents/voisins distincte, dashboard et filtres.

Phase 2 : trois assistants séparés, CRUD des conversations PostgreSQL, réouverture avec sources, suivi utilisant les questions utilisateur précédentes, flux NDJSON, contrôle des identifiants de citations ; comparaison à trois retrievals, lecteur PDF réel, microscope par page/plage/section/article et vue de lecture traçable. Les parcours simulés restent identifiés ; un parcours Gemini réel supplémentaire est désormais vérifié avec streaming et citations.

Phase 3 : références source revues par agent, éditeur/validation de références, benchmarks RQ, métriques par passages communs, graphiques réels, synthèse descriptive, incertitude bootstrap, analyse par type et effet hiérarchique, grilles de jugement séparées, exports CSV/JSON/HTML/PDF.

## 4. Corpus, index et provenance

PDF fourni réellement utilisé : 1268 pages, édition fin 2023 ; extraction brute complète, 18 pages sans texte ; onze parties et 3871 articles détectés. Les derniers feuillets sans texte ne sont pas annoncés comme des passages retrouvables.

| Configuration complète | Chunks | État |
|---|---:|---|
| Fixe original | 4565 | VALIDÉ |
| Fixe enrichi | 4565 | VALIDÉ |
| Récursif original | 4635 | VALIDÉ |
| Récursif enrichi | 4635 | VALIDÉ |
| Sémantique original | 4853 | VALIDÉ |
| Sémantique enrichi | 4853 | VALIDÉ |

**28106 chunks audités** dans les six collections : reconstruction exacte des plages source, zéro caractère alphanumérique extrait omis, pages et bornes cohérentes, IDs non dupliqués, liens de parents sans cycle ni document incompatible, articles/références/contexte conformes à la structure persistée, dimensions et Cosine Qdrant vérifiés. Les six collections sont queryables et constituent désormais la cohorte active compatible. Les collections historiques ont été conservées.

Modèle : intfloat/multilingual-e5-base, dimension 768, révision d128750597153bb5987e10b1c3493a34e5a4502a, CPU, préfixes E5, vecteurs normalisés, politique window-mean-v1 et cache persistant. Les durées d’indexation reflètent les reprises/caches, pas un benchmark à froid.

Preuves : verification-1268-pages.json, provenance-audit-1268-pages.json, current-runtime-checkpoint.json. La cohérence automatique de la hiérarchie n’est pas une certification de toutes les interprétations juridiques.

## 5. Gemini

Clé présente seulement côté serveur, ignorée par Git et absente des bundles inspectés. Le défaut réel était **404 NOT_FOUND** : gemini-2.5-flash n’est plus accessible aux nouveaux utilisateurs, même si models.list le présente. Projet Free confirmé par utilisateur, tarif officiel vérifié. Le candidat 3.8 a rencontré des ReadTimeout ; **gemini-3.6-flash fonctionne réellement** : Bonjour en 1,868 s, puis question RAG depuis Chromium en 3,418 s, réponse française citant [S3] = loi 40-17/article 6/page 21. Streaming, persistance et réouverture après rechargement vérifiés. Aucune facturation activée. Preuves : gemini-generation-verification.json et GEMINI_DIAGNOSTIC.md. Les mocks restent séparés de cette preuve réelle.

## 6. Résultats scientifiques réellement calculés

65 questions positives distinctes, 67 références, onze parties couvertes, répartition inégale ; deux questions multipassages et deux défis non validés séparés. Aucune revue humaine indépendante. Dataset et offsets audités, zéro paire proche au seuil textuel 0,85 ; ancienne référence sans document_id exclue.

A/B/C : benchmark a4fb4e73-26a3-4c76-ab77-664933344ee7, 65 × 6 = 390 lignes, Top-K 5. A compare les modes originaux, B les enrichis, C les modes à méthode constante, sur ce même jeu de mesures. D : 880a6130-e19b-4840-a46e-e46e0f11f042, 390 lignes supplémentaires, mêmes questions/index et budget de 2500 tokens.

| Méthode | Mode | Précision@5 | Rappel@5 | MRR | nDCG@5 |
|---|---|---:|---:|---:|---:|
| Fixe | Original | 0.1385 | 0.6769 | 0.5910 | 0.6140 |
| Fixe | Enrichi | 0.1477 | 0.7231 | 0.5633 | 0.6027 |
| Récursif | Original | 0.1415 | 0.6923 | 0.6013 | 0.6257 |
| Récursif | Enrichi | 0.1508 | 0.7385 | 0.5767 | 0.6176 |
| Sémantique | Original | 0.1415 | 0.6923 | 0.5844 | 0.6125 |
| Sémantique | Enrichi | 0.1508 | 0.7385 | 0.6082 | 0.6402 |

Meilleur MRR observé sans enrichissement : récursif 0,6013 ; avec enrichissement : sémantique 0,6082. Le rappel enrichi atteint 0,7385 pour récursif et sémantique. Les intervalles des différences de contextualisation croisent zéro. D améliore la couverture de 0 à 0,0308 selon la configuration, avec environ 1,05–1,15 seconde d’expansion moyenne dans ce protocole et davantage de tokens.

**Résultat non concluant pour une supériorité générale.** Les différences sont descriptives, le dataset déséquilibré et sans annotation indépendante, et les comparaisons multiples ne sont pas corrigées. Les défis ne constituent pas des négatifs validés. La qualité des réponses générées est distincte de ces métriques de retrieval.

Second audit par un calcul indépendant à ensembles de caractères : 780 lignes revérifiées, six métriques cohérentes, budget D respecté et CSV identique à PostgreSQL. Aucun réemploi des anciennes métriques de 30 pages comme résultats complets. Voir SCIENTIFIC_RESULTS.md, full-benchmark-summary.json et scientific-independent-audit.json.

## 7. Tests et incidents corrigés

- `PYTHONPATH=backend .venv/bin/python -m pytest backend/tests -q` : **76 réussis en 2,42 s**, zéro échec dans la dernière exécution ; pytest.log.
- `.venv/bin/ruff check backend` et `.venv/bin/ruff format --check backend` : contrôles réussis, 20 fichiers conformes.
- Builds Docker backend/frontend/worker réussis ; TypeScript strict et lint exécutés dans la construction Next.js. Les modules déployés backend/worker correspondent aux fichiers source par SHA-256 : deployed-code-final.json.
- `scripts/integration.py` : dix contrôles réels PostgreSQL/Qdrant/Redis/API/PDF/conversations réussis.
- `scripts/check_chat_with_mock.py` : retrieval/PostgreSQL/Redis réels, génération simulée, citations correctes dans le contexte, quatre messages persistés, suivi et isolation vérifiés.
- `scripts/browser_suite.py` : **dix scripts Chromium réussis**, du 2026-11-08T14:33:41.103991+00:00 au 2026-11-08T14:38:13.979323+00:00, browser-suite.json.
- `scripts/audit_scientific_results.py` : 780 mesures et export CSV revérifiés indépendamment.
- Parcours complémentaire `scripts/browser_benchmark_job_check.py` : lancement effectif dans le navigateur, vrai worker, résultat persistant et graphiques cohérents sur un index complet ; la mesure temporaire est supprimée, les benchmarks scientifiques restent intacts. Cela porte à onze le nombre de scripts navigateur vérifiés.
- Import portable : 67 questions, statuts conservés, vérification des passages ; commande Docker effectivement exécutée, dataset-docker-import.log. Installation vierge : extraction réelle d’un PDF temporaire, cache complet/réutilisation et références incompatibles testés.

Incidents trouvés puis corrigés : tokenizer chargeant inutilement les poids ; registre RQ expiré pendant un calcul vivant ; colonnes PDF coupées ; export partagé entre comparaison et benchmark ; cache maître absent sur installation vierge ; représentation tuples/listes des blocs après relecture JSON. Les tests hérités supposaient aussi la source page 21 toujours première : le corpus complet peut la classer troisième ou quatrième ; les tests utilisent désormais son rang réel sans changer les résultats. Les échecs historiques restent documentés et ne sont pas présentés comme la dernière suite verte.

## 8. Interface et exports vérifiés

Dashboard, navigation des trois assistants, retrieval et liens PDF, métadonnées, comparaison et rapports, PDF.js page 21/recherche/couche de texte, microscope page/plage/article multipage, historique avec rôles/citations/isolation/suppression, grille de jugement, jobs, erreurs injectées, vue de lecture, choix et historique des expériences, synthèse scientifique, effets hiérarchiques et isolation des exports. Desktop, 768/390, clair/sombre et clavier ont été contrôlés dans leurs parcours. Aucune erreur JavaScript non gérée dans la dernière suite. Aucun appel Gemini réel dans ces parcours.

Les rapports complets vectoriel et hiérarchique HTML/PDF sont générés à partir des benchmarks persistés. CSV et JSON complets ont été exportés et contrôlés ; téléchargement navigateur testé. La vue de microscope est explicitement un recalcul sur la sélection, pas une prétendue visualisation exacte d’une autre version indexée.

## 9. Infrastructure et démarrage

Six services sains : Next.js, FastAPI, PostgreSQL, Qdrant, Redis et worker RQ. Migrations 001 (head). Données persistantes, Redis volume externe/AOF et récupération réelle après interruption ; aucun effacement. Job 8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64 terminé ; contrôleur terminé normalement après audits/benchmarks. Aucun job d’indexation utile n’a été remplacé par un doublon.

Dans ce workspace, images déjà construites :

```bash
docker volume create bam-rag-redis
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --no-build
```

Sur un autre PC : cloner le dépôt privé, puis `./scripts/start-docker.sh`. L’installation réseau complète sur un autre ordinateur n’est pas revendiquée comme physiquement testée ; le profil local, les images, le correctif d’extraction vierge et l’import Docker ont été vérifiés. Le guide INSTALLATION_AMI.md détaille les prérequis, les index à reconstruire et l’import du dataset.

URLs HTTP 200 vérifiées : http://127.0.0.1:3000, http://127.0.0.1:8000/docs, http://127.0.0.1:8000/openapi.json et http://127.0.0.1:8000/api/v1/readiness.

## 10. GitHub, partage et limites restantes

Dépôt privé livré à votre demande : https://github.com/CHAKRAbdedaym/bam-rag-intelligence-lab. Push SSH réussi ; commit source bf2893598a5abb6517b64e908d054fad59374c2f vérifié identique à main distant, dépôt privé confirmé. Auteur unique des commits : CHAKRAbdedaym, sans co-auteur ajouté. Preuve : experiments/github-delivery.json. Une archive source locale sans secrets est également fournie dans dist/bam-rag-intelligence-lab-source.zip ; elle permet le transfert à votre ami sans lui transmettre vos identifiants.

Le dépôt comprend le PDF, le code, le dataset relu et les rapports ; il exclut les clés, modèles, environnements locaux et volumes des bases. Votre ami doit recevoir l’accès au dépôt privé ou une archive source sans secrets. Aucune clé SSH privée ni clé Gemini ne doit lui être transférée. Aucune application n’a été déployée publiquement.

Blocages/limites : aucune revue humaine indépendante ; hiérarchie heuristique, césures ambiguës et tableaux conservés avec prudence ; contexte de suivi simple plutôt qu’une reformulation linguistique avancée ; mode local sans authentification publique. Ces limites interdisent de revendiquer une qualité générative générale certifiée, une expertise juridique certifiée ou un gagnant scientifique universel. Toutes les autres fonctionnalités réalisables couvertes ci-dessus disposent de leurs preuves de test.

## Complément de tests après correction Gemini

96 tests backend réussis (2,63 s), cinq tests unitaires frontend NDJSON réussis, six erreurs navigateur injectées correctement distinguées et un véritable parcours RAG Gemini vérifié. Les builds et les régressions ciblées sont consignés dans GEMINI_DIAGNOSTIC.md. Les 76 tests et les onze scripts cités plus haut constituent les preuves de la clôture initiale, conservées historiquement.
