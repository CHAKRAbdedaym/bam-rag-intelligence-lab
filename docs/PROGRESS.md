# Checkpoint courant — reprise du 7 novembre 2026

**Projet en développement ; aucune validation globale annoncée.** Ce checkpoint remplace les états antérieurs.

## Vérifié
- PDF fourni : 1268 pages ; extraction brute complète persistée dans `data/processed/pages.json` et document enregistré dans PostgreSQL.
- Hiérarchie revue : 11 grandes parties, 3871 articles détectés ; appels de notes distingués typographiquement des numéros d'articles. Audit corrigé dans `experiments/hierarchy-v3-audit.json`. Détection heuristique, pas de certification juridique exhaustive.
- Chunks multipages avec reconstruction exacte depuis les offsets ; enrichissement déterministe séparé ; paramètres sémantiques exposés à l'API.
- E5 `intfloat/multilingual-e5-base` réellement chargé sur CPU, dimension 768. Révision figée d128750597153bb5987e10b1c3493a34e5a4502a. Embeddings longs traités par fenêtres sans troncature silencieuse ; cache local.
- PostgreSQL, Qdrant, Redis et worker répondent ; vrai job RQ de contrôle exécuté. Démarrage `scripts/start-local.sh` testé, Node 22.22.3 employé localement.
- TypeScript strict, build Next.js et Ruff vérifiés ; tests backend dans `pytest.log` (contrôler le dernier nombre après modifications).
- Navigation française et responsive 1440/768/390 vérifiés dans Chromium. PDF.js page 21, couche texte « Rabat » et recherche documentaire vérifiés. Captures et JSON dans experiments.
- 50 questions avec références source relues par l'agent, offsets vérifiés ; `experiments/reviewed-questions.json`. Aucune annotation humaine revendiquée ; couverture thématique encore déséquilibrée.
- Gemini : authentification et disponibilité du modèle vérifiées via la liste des modèles. Aucun appel de génération réel ; aucune dépense engagée. Secret dans `.env.local` ignoré, mode 600, jamais côté client.

## État réel de la reprise
- Les six index corrigés sur **30 pages** sont construits et vérifiés : fixe 74, récursif 78, sémantique 84 chunks par mode. Les anciens index aux métadonnées incorrectes sont conservés avec statut superseded et exclus des recherches actives.
- Benchmark réel : 12 questions couvertes, 72 mesures. Les métriques version 3 distinguent précision des chunks et précision non redondante. Les anciens calculs restent archivés ; les recalculs indiquent explicitement qu'aucun retrieval n'a été refait (`metrics-v3-recalculation.json`).
- Expérience D réellement exécutée : 72 mesures ; variation moyenne de couverture contextuelle 0 sur cet échantillon. Ce résultat n'établit aucune conclusion générale.
- Les six services tournent maintenant dans Docker, avec contrôles de santé. Le worker Docker a exécuté worker_health avec succès. Les chemins DATA_DIR et EMBEDDING_CACHE ont été corrigés pour le conteneur et le PDF servi a été comparé au fichier fourni.
- Construction hors réseau Python à partir des 97 archives publiques déjà téléchargées ; frontend construit à partir des dépendances locales. Commandes : `docker compose -f docker-compose.yml -f docker-compose.offline.yml build`, puis `up -d --no-build` avec les mêmes fichiers.
- **46 tests backend réussis**. Une corruption réelle de cache NPY vide a été détectée : les entrées invalides sont désormais mises à l'écart et recalculées, et les écritures sont synchronisées avant renommage atomique. Les index complets vérifiés sont conservés lors d'une reprise.
- L'indexation des **1268 pages** est en cours, job `8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64`. Le fixe/baseline complet a déjà 4565 chunks ; le fixe/enrichi est en traitement. **Le corpus complet n'est pas encore validé dans les six configurations.**
- Les parcours réels de recherche, comparaison, tableaux et exports ont été ouverts dans Chromium. Deux débordements responsive ont été identifiés et corrigés ; le dernier retest doit être confirmé dans `browser-rag-check.json`. Ne pas déclarer ce parcours complet validé tant que cet artefact n'existe pas.

Le contrôleur `scripts/complete_local_pipeline.py --resume-job 8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64` surveille la reprise et ne lance les vérifications finales du corpus qu'après succès du job. Son PID est dans `experiments/pipeline-controller.pid`. Lire `experiments/pipeline-state.json` et le statut RQ réel : le fichier d'état peut être ancien après une interruption.

## Reprise précise
1. Vérifier que les processus de l'application et du contrôleur sont vivants ; lire pipeline-state.json et les journaux. Ne pas soumettre un doublon d'indexation.
2. Si le contrôleur est interrompu, inspecter le statut RQ et les collections avant de relancer. Les caches et identifiants rendent la réexécution idempotente. Le script de contrôleur attend le job contenu dans index-start.json : l'actualiser uniquement pour une nouvelle demande réelle.
3. Après l'indexation du sous-ensemble, contrôler les résultats du script verify_real_indexes.py ; aucun embedding simulé dans ce script. Mesures et benchmarks sont persistés dans PostgreSQL.
4. Le backend et le frontend sont maintenant des conteneurs indépendants du worker. Une mise à jour API peut recréer uniquement le backend ; ne pas recréer le worker pendant un job utile. Les collections actives sont choisies par cohortes complètes de six pour conserver un périmètre comparable pendant la réindexation.
5. Les parcours retrieval/comparaison/microscope/benchmarks sont vérifiés sur les index réels. Contrôler maintenant les ajouts graphiques et la réouverture des historiques avec rôles et citations, puis les cas d’erreur navigateur. Le build concerné est docker-history-build.log.
6. Revoir les 50 références, diversifier les parties et ajouter des questions multipassages, ambiguës et sans réponse. La revue agent n'équivaut pas à un corpus de référence annoté par des experts.
7. Terminer les éléments partiels de la checklist : nettoyage traçable, évaluation générative, généralisation de l’expérience D au corpus complet, graphiques de distribution et latences, couverture complète des tests, migrations relationnelles plus spécialisées si nécessaire.
8. Refaire l'audit d'acceptation et les tests après chaque correction ; ne pas remplacer les preuves par un build réussi.

Aucun push ni déploiement public. La clé n'est pas à recopier dans les journaux, rapports ou commandes de diagnostic affichant l'environnement.

## Suite de cette reprise
- Six politiques Docker `unless-stopped` appliquées sans recréer le worker actif. Un redémarrage de machine n’a pas été provoqué.
- Vérification des index renforcée : cohorte active complète, collection fixée pour chaque recherche, option `--pages` pour interdire la validation d’un mauvais périmètre.
- Graphiques réels de latence et de distribution de tokens ajoutés ; cache et périmètre actif explicités. La durée de construction est présentée avec sa portée exacte.
- Historique corrigé : rôles séparés, sources propres à chaque réponse, citations restaurées après réouverture, suppression vidant la conversation affichée. Script `browser_history_check.py` avec réponse synthétique identifiée, sans appel Gemini. Artefact historique à nouveau réussi, avec grille de jugement enregistrée et données synthétiques supprimées.
- Les anciens états erronés de la checklist et de FINAL_VERIFICATION ont été remplacés par des preuves et limites actuelles.

- `browser-errors-check.json` : six cas injectés (question vide, index absent, erreur proxy HTML, réseau refusé, Gemini absent, erreur NDJSON), messages français et aucune génération distante.
- Nouvelle grille de jugement déclaratif à cinq dimensions, snapshots des sources et auteur ; deux nouveaux tests backend, total 45 réussis. Build et test navigateur de cette extension en cours, sans nouvelle annotation scientifique revendiquée.
- Contrôle d’exposition du secret : scripts/check_secret_exposure.py, permissions 600 et absence dans les fichiers inspectés ; aucune valeur secrète écrite dans les résultats.

## Audit de provenance renforcé

`scripts/audit_real_provenance.py` a contrôlé tous les 472 chunks des six index actifs sur 30 pages : reconstruction exacte, bornes/pages/identités et couverture de tous les caractères alphanumériques extraits. Aucun caractère alphanumérique omis. Le script mesure les volumes logiques des payloads et vecteurs, sans les présenter comme occupation disque. Il est appelé par la vérification finale du pipeline complet. Un contrôle séparé des deux collections fixes complètes a vérifié 9130 chunks (`provenance-audit-full-fixed.json`) ; il ne prouve pas la disponibilité des quatre autres collections complètes.

- L’audit complet des deux collections fixes a été régénéré avec le calcul d’union des plages : **4565 chunks par mode, zéro caractère alphanumérique extrait omis** sur les 1268 pages demandées. Les pages sans texte sont indiquées explicitement. Ce contrôle exhaustif ne dépend pas d’un modèle simulé et ne charge aucun embedding.

## Extension validée de l’évaluation

Le parcours `browser_history_check.py` est à nouveau réussi après correction des noms accessibles des sélecteurs. Il inclut maintenant l’enregistrement réel d’un jugement synthétique avec instantané des sources et auteur. L’artefact `browser-history-check.json` contient `declared_answer_review_persisted: true` ; les données de test ont été supprimées. La capture montre une réponse explicitement synthétique, pas un appel Gemini.

## Ajout en cours de contrôle

Suivi des jobs dans les paramètres après rechargement, via GET /api/v1/jobs : état Redis réel ou état PostgreSQL archivé clairement distingués. Aucun nouveau traitement n’est lancé par ce suivi. Le modèle Gemini configuré est également affiché. Test unitaire ajouté ; build `docker-jobs-build.log`, parcours `scripts/browser_jobs_check.py` à exécuter après déploiement ciblé du backend et frontend. Ne pas recréer le worker.

Le contrôle final lancé par le contrôleur après réussite des six collections complètes exécutera désormais également D (expansion hiérarchique, budget 2500 tokens), après le benchmark vectoriel A/B/C, sur les mêmes questions et index figés. Les identifiants ne sont écrits qu’après les calculs. Aucun benchmark complet, vectoriel ou hiérarchique, n’est annoncé comme déjà exécuté.

## Dernier état vérifié du suivi

`browser-jobs-check.json` : statut Redis réel du job complet, progression visible après rechargement, largeur 390, aucune erreur JavaScript et aucun POST de soumission. Le contrôle API réel est conservé dans jobs-real-api.json. Un doublon de route ancien/nouveau a été détecté par Ruff/OpenAPI et supprimé ; le test OpenAPI transforme désormais cet avertissement en échec. **46 tests réussis sans avertissement**, Ruff et formatage réussis.

Une régression navigateur séquentielle est en cours via `scripts/browser_suite.py`, sur l’image frontend incluant les erreurs de connexion du chat en français. Lire browser-suite.json et les journaux suite-browser_*.log avant d’annoncer la réussite des sept scripts. Les traitements GPU/CPU, les services et le contrôleur complet continuent indépendamment.

## Reprise après redémarrage de l’environnement à 17:47 UTC

Les six conteneurs ont redémarré. Le contrôleur et la suite navigateur avaient disparu ; le statut RQ réel était failed/AbandonedJobError, sans worker exécutant le job. Redis avait retrouvé une progression plus ancienne depuis son snapshot. Le même job a été remis en file via resume_index.py (resume_count 4), sans nouvelle identité ni suppression des index. Les caches et les deux collections fixes prêtes sont réutilisés.

Le contrôleur et la suite navigateur ont été relancés en processus détachés ; PID dans pipeline-controller.pid et browser-suite.pid. Le premier parcours de navigation est à nouveau réussi. Ne pas se fier à l’ancien pipeline-state.json en cas de nouvel arrêt : comparer systématiquement avec RQ et les workers vivants.

Redis AOF a été activé sur le service courant : aof_enabled=1, aof_rewrite_in_progress=0, aof_last_write_status=ok. **Cette activation à chaud n’ajoute pas un volume et ne modifie pas la commande de démarrage existante.** La persistance après recréation/redémarrage reste à finaliser et tester ; ne pas annoncer une garantie durable complète. Aucun benchmark complet n’a été annoncé ni simulé.

## Régression terminée après la dernière reprise

Les **sept scripts** de `browser_suite.py` sont réussis, `browser-suite.json` indique all_passed=true et gemini_real_call=false : navigation, RAG/comparaison/graphiques/exports, PDF.js, microscope, historique et grille déclarative, suivi des jobs, erreurs. Le dernier script vérifie **sept cas d’erreur injectés**, dont la connexion de chat interrompue avec message français. Aucune erreur JavaScript non gérée. Les données synthétiques de conversations/jugements ont été supprimées.

Le job complet reprend désormais recursive/baseline à partir du cache ; les deux collections fixes complètes restent conservées après vérification. Le contrôleur est vivant et attend le résultat avant audit et benchmarks complets. Les prochaines actions sont : terminer récursif original/enrichi puis sémantique original/enrichi ; vérifier les six collections et tous les offsets ; exécuter A/B/C et D complets ; traiter les éléments partiels de la checklist. Aucun appel Gemini réel ni conclusion de gagnant n’est revendiqué.

Précision Redis : Docker inspect révèle un **volume anonyme existant sur /data**. Il ne s’agit donc pas d’une absence totale de volume. L’AOF a été activé à chaud ; il reste à fixer explicitement le volume dans Compose et l’option appendonly au démarrage, puis tester la reprise sans perturber ce job actif. Ne pas supprimer le volume anonyme ni recréer Redis sans conservation explicite de ses fichiers.

## Finalisation demandée — microscope étendu

Ajout de la sélection par plage de caractères et par nœud section/article. Les fragments portent un source_start ; le moteur restitue les offsets dans la page originale et conserve les métadonnées des parents. Le comportement des pages entières reste inchangé. Trois nouveaux tests vérifient les fragments pour chacun des trois algorithmes ; **49 tests backend réussis**. Construction Docker en cours dans docker-microscope-scopes-build.log. Le script browser_microscope_check.py vérifie désormais page, plage 200–800 et article multipage avec reconstruction depuis chaque page originale. Attendre ce test avant de valider cette extension. Le worker actif n’est pas recréé.

Prochaine finalisation indépendante : export PDF serveur, persistance Redis explicite, nettoyage traçable, diversification des références et contrôles de concurrence. Les fonctions de contexte conversationnel et de support des affirmations restent des aides dont les limites doivent être explicites, sans prétendre à une certification juridique.

## Microscope et PDF — preuves actuelles

Microscope page/plage/article multipage validé dans Chromium : range_scope_verified et article_scope_verified true, texte reconstruit exactement depuis les pages originales ; aucun pageerror. Un premier essai à froid a échoué côté proxy ; l’API directe répondait 200. Le proxy Next.js est porté à 180 secondes pour ces traitements locaux coûteux (option vérifiée dans les types de la version installée).

**50 tests backend réussis.** Export PDF serveur ajouté avec PyMuPDF Story, sans nouvelle dépendance ni service payant. Test API réel sur PostgreSQL : experiments/report-real.pdf, 23 pages pour le benchmark enregistré de 72 mesures ; pdf-export-verification.json. Le contrôle navigateur du téléchargement suit le build docker-pdf-export-build.log. Ne pas le déclarer validé avant l’artefact correspondant.

## Reprise du 7 novembre, 20:42 UTC

Le téléchargement PDF a réussi : dix contrôles dans browser-rag-check.json, aucune erreur JavaScript. Un redémarrage de l’environnement à 18:12 a de nouveau laissé le job en failed/AbandonedJobError ; aucun worker actif. Les caches et index sont présents. La persistance Redis est migrée pendant cet arrêt utile vers le volume explicite bam-rag-redis, avec copie à froid du volume anonyme original conservé. La commande Compose active désormais AOF et fsync everysec à chaque démarrage. Voir redis-migration.json. Vérifier la présence du job après recréation puis reprendre avec resume_index.py avant le contrôleur.

## Persistance et vue de lecture

La migration Redis vers bam-rag-redis est testée par recréation réelle : job retrouvé et AOF actif (redis-migration.json). Job repris, contrôleur détaché relancé. Aucun volume original supprimé. Readiness réelle : quatre dépendances opérationnelles.

Ajout d’une vue de lecture conservatrice : espaces normalisés, tirets discrétionnaires retirés, correspondance source pour chaque caractère ; marges répétées signalées sans suppression, césures ambiguës conservées. Module preprocessing.py et tests dédiés. API documents/reading-view/{page} et composant explorateur intégrés ; build docker-reading-view-build.log et contrôle navigateur à compléter. Cette vue ne change pas les embeddings déjà calculés et ne prétend pas corriger automatiquement les tableaux/césures ambiguës.

## État de reprise exact

Le contrôleur actuel est détaché (PID pipeline-controller.pid), job original inchangé, resume_count 5. Les index prêts sont vérifiés puis conservés ; le récursif enrichi a dépassé les embeddings précédemment en cache. Le build actuel peut être lent sous la charge CPU/RAM ; ne pas lancer plusieurs builds identiques ni un deuxième worker.

Pour terminer la vue de lecture : attendre la fin réussie de docker-reading-view-build.log ; recréer seulement le frontend avec les deux fichiers Compose et --no-deps --no-build ; exécuter scripts/browser_reading_view_check.py ; mettre à jour la checklist avec son artefact. Le backend contenant l’endpoint a déjà été redémarré. Le PDF et le microscope étendu sont déjà validés par les artefacts cités.

API de lecture vérifiée après readiness : page 21, 2194 caractères normalisés, chacun avec une plage source. Le premier essai pendant le redémarrage a échoué par connexion réinitialisée ; le nouvel appel après démarrage est réussi. Artefact reading-view-page21.json.

## Validation de la vue de lecture

Contrôle Chromium réussi : browser-reading-view-check.json, page 21, **2194 caractères avec correspondance source**, texte brut préservé, aucune erreur JavaScript. API et interface réellement utilisées après déploiement. Le build docker-reading-view-build.log est réussi ; Ruff et formatage passent. **52 tests backend réussis.**

Le nettoyage reste volontairement conservateur : les vraies césures et les tableaux ne sont pas réécrits automatiquement, et la vue normalisée n’a pas remplacé les index scientifiques. Cette limitation est explicite dans l’interface et RAG_PIPELINE.md. L’indexation complète reste en cours sur recursive/contextualized ; consulter le statut RQ réel avant toute reprise. La génération Gemini réelle, l’annotation indépendante, la diversification du dataset et les derniers points de la checklist restent à traiter.

## Mission finale — inspection du 7 novembre 21:07 UTC

Worker et contrôleur vivants, même job 8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64, aucune nouvelle soumission. Quatre collections complètes prêtes : fixes 4565 chunks par mode, récursives 4635 par mode. Le worker calcule la segmentation sémantique ; son ancienne progression récursive peut rester visible pendant cette phase sans nouvelle mise à jour RQ. La cohorte active reste les six index de 30 pages. L’erreur AbandonedJobError historique est antérieure à la reprise courante ; elle n’est pas un nouvel échec. Aucun AGENTS.md trouvé dans le projet et les parents consultés ; le dossier n’est pas un dépôt Git (git status échoue explicitement), aucun reset ni initialisation forcée.

13 questions supplémentaires relues et ancrées dans le texte réel ont été ajoutées via scripts/extend_reviewed_dataset.py : vigilance, garanties de refinancement, taux créditeurs, centralisation des risques, inclusion financière, CFC, financement collaboratif. Toutes les ancres sont vérifiées avant mutation ; artefact reviewed-diversity-v2.json. Statut agent-reviewed explicite, aucune annotation humaine indépendante. Les anciens jeux et benchmarks sont conservés.

Évaluation complétée : couverture continue des caractères source par union des intervalles (sans double comptage), garde de document pour la pertinence ; latence d’expansion, temps total avec expansion et tailles des contextes conservés dans les prochains benchmarks D. Aucun ancien score réécrit. Test connu sur chevauchements et document incompatible ajouté ; suite en cours, lire pytest.log avant d’annoncer le nouveau total.

Gemini : documentation officielle consultée, le plan de facturation et les quotas du projet sont visibles dans AI Studio. Aucun accès authentifié à cet état du compte n’est établi à ce stade ; ne pas déduire la gratuité de la simple présence d’une clé ou d’un modèle. Aucune génération n’a encore été exécutée lors de cette reprise.

Complément dataset : deux questions multipassages relues, basées sur deux références distinctes déjà vérifiées, et deux exemples de difficulté (question hors édition 2023 et ambiguïté sans référent). Les défis restent non validés, sans références inventées et exclus du benchmark positif ; artefact multipassage-and-challenges.json. La couverture par parties a été calculée à partir des pages : les onze parties ont désormais au moins une question positive sourcée, avec un déséquilibre encore explicite. Le jeu positif attendu est de 65 questions distinctes ; confirmer dans la base avant benchmark. Les 13 nouvelles questions ont été importées avec succès. Suite backend : 53 tests réussis en 40,57 s.

Audit terminé des quatre collections complètes : provenance-audit-full-four.json, **18400 chunks** (2×4565 fixes + 2×4635 récursifs), reconstruction exacte et zéro caractère alphanumérique extrait omis par collection. Toujours aucune validation des collections sémantiques complètes. Base contrôlée : 65 questions positives distinctes, les onze parties couvertes ; deux défis non validés séparés.

Comparaison complétée : caractères source communs/exclusifs calculés à partir des offsets, contexte en tokens du modèle d’embeddings, somme des temps recherche/génération, indication explicite du mode sans génération. Test sur une page commune avec passages différents. Build docker-final-comparison-build.log ; déployer uniquement backend/frontend après réussite, puis browser_suite.py (désormais huit scripts, vue de lecture comprise). Ne pas recréer le worker actif.

Gemini revérifié : authentification acceptée, modèle disponible ; free_tier_verified=false. Les accès disponibles ne donnent pas le plan/quota du projet AI Studio ; génération bloquée par l’exigence de zéro dépense. Aucun appel de génération tenté et aucune facturation activée. Preuve gemini-check.json, documentation officielle https://ai.google.dev/gemini-api/docs/billing et /rate-limits. Ne pas répéter des appels génératifs pour contourner ce blocage.

Verrou conversationnel ajouté via dépendance FastAPI : verrou Redis par conversation, refus 409 d’un second envoi, maintien pendant le streaming et libération à la fermeture. Test unitaire ajouté. Déploiement backend à attendre après docker-conversation-lock-build.log ; conserver le worker actif. La suite pytest courante peut être lente sous la charge des builds ; lire son dernier résultat avant de compter les nouveaux tests.

L’audit du dataset a détecté une référence historique sans document_id. Elle n’est pas assimilée automatiquement au PDF actuel. L’audit la conserve dans une liste excluded_unbound_question_ids et contrôle uniquement les références liées explicitement au hash du document ; même filtre que le benchmark. Aucune vérité terrain inventée pour corriger le record historique.

Résultats courants : **55 tests réussis en 45,43 s**, Ruff et formatage de 17 fichiers Python réussis. L’intégration réelle retrieval/PostgreSQL/Redis et streaming à génération simulée est réussie après ajout du verrou (chat-lock-integration.log). La readiness des quatre dépendances est opérationnelle. Le cache comptait 12735 vecteurs avec 385 écritures dans les cinq minutes observées ; c’est une preuve de travail du calcul sémantique, pas une validation de sa collection.

Dataset-audit.json est réussi : 65 questions, 67 références, zéro paire de questions avec similarité textuelle >=0,85 ; le record historique sans document_id est exclu explicitement. Aucun statut expert indépendant.

## Défaut découvert par la régression finale

La suite courante a réussi navigation, RAG/comparaison/exports et PDF, puis **échoué au microscope** : timeout de réponse à 120 secondes pendant le premier chargement sous charge. Cet échec est conservé dans browser-suite.json et suite-browser_microscope_check.log ; les anciennes suites vertes ne le remplacent pas.

Correction en cours : séparation du tokenizer E5 et des poids du modèle via AutoTokenizer, même modèle et même révision. FixedChunker/RecursiveChunker n’ont plus à charger les poids pour calculer des offsets. Le worker déjà actif n’est pas modifié. Test interdisant le chargement des poids pour ces chunkers ajouté ; attendre pytest.log et docker-tokenizer-build.log puis déployer uniquement le backend. Le frontend de sélection historique est en construction (docker-benchmark-history-build.log) ; vérifier avec browser_benchmark_history_check.py après déploiement.

Le build de l’analyse de comparaison précédente est réussi ; le verrou est déployé et son intégration réelle est réussie. L’historique de benchmarks ajouté permet de sélectionner les archives avec leur périmètre/version, sans lancer un nouveau benchmark. Dernière suite complètement achevée avant ces derniers changements : ne pas l’assimiler à une validation finale de cette version.

## Retests ciblés réussis

Le retest à froid du microscope après séparation du tokenizer est réussi : browser-microscope-cold-retest.log, page/plage/article, offsets exacts et aucune erreur JavaScript. L’historique des benchmarks est également vérifié : browser-benchmark-history-check.json, archive a456f5fc-6043-4c8d-a1a6-3d1900462055, 72 lignes, métriques source-coverage-v3, aucun nouveau benchmark soumis. Migrations revérifiées : alembic-current-final.log, 001 (head).

Optimisation complémentaire : lecture directe du graphe tokenizer.json de la révision figée avec tokenizers, sans import de torch/transformers pour calculer les offsets. La parité IDs/offsets avec AutoTokenizer est contrôlée sur quatre extraits à accents/espaces dans tokenizer-parity.log. Attendre le résultat et docker-tokenizer-light-build.log avant déploiement final backend. La nouvelle suite globale comprendra neuf scripts, incluant historique des benchmarks et vue de lecture ; ne pas annoncer sa réussite avant son artefact daté.

## Registre RQ réparé sans interrompre le calcul

Vers 21:57, le conteneur worker est devenu unhealthy alors que son processus de calcul était vivant et le heartbeat du job récent. Le registre global des workers et des index d’exécution n’étaient plus complets ; les hashes renouvelés ne contenaient que le heartbeat. Après inspection du code RQ 3 installé et vérification du processus/heartbeat, le registre a été restauré pour l’exécution existante (pas de nouvelle exécution). Les champs d’exécution ont été récupérés depuis le job existant et son heartbeat ; created_at récupéré de job.started_at est explicitement documenté. Preuve worker-registration-repair.json. Aucune soumission, aucun redémarrage du worker ; readiness à nouveau opérationnelle.

Le script resume_index.py diffère maintenant une reprise d’un job started si son heartbeat est récent, même si la découverte des workers est défaillante. Cette garde réduit le risque de double indexation lors d’une expiration partielle du registre ; elle n’est pas présentée comme un test de reprise complète après tous types de panne.

La suite finale datée de 21:56 a déjà réussi navigation, RAG/comparaison/exports, PDF, microscope, historique et grille, jobs, erreurs. Les deux derniers scripts sont encore en contrôle. Le tokenizer léger a passé sa parité exacte et les 56 tests backend ; backend/frontend finaux sont déployés. Les indices sémantiques complets ne sont toujours pas déclarés prêts.

## Dernière régression et contrôles conclusifs de cette reprise

Neuf scripts Chromium réussis, suite datée 21:56–22:00 UTC (browser-suite.json, all_passed=true). Le timeout antérieur est corrigé et reste archivé. 56 tests backend réussis ; dix contrôles d’intégration réels réussis. Quatre recherches dirigées vers les quatre collections complètes réussies (full-four-retrieval.json), article 6/loi 40-17/page 21 retrouvé. Audit exhaustif de 18400 chunks réussi. Aucun appel Gemini réel.

Rapport détaillé actuel : docs/FINAL_COMPLETION_REPORT.md, statut APPLICATION PARTIELLEMENT VALIDÉE. Les tâches restantes du corpus complet ne sont pas clôturées : deux collections sémantiques, benchmarks A/B/C/D complets, conclusion correspondante et dernier parcours avec cohorte complète. Le contrôleur original reste actif et n’écrit les preuves qu’après calcul réel. Ne pas lire ce rapport intermédiaire comme une fin de projet.

Contrôle complémentaire de suivi conversationnel en cours dans chat-followup-integration.log : retrieval/PostgreSQL/Redis réels, génération toujours explicitement simulée. Le test ajoute une question de suivi, vérifie que la requête de recherche contient la question utilisateur précédente mais pas l’ancienne réponse assistant, vérifie quatre messages persistés et refuse une méthode d’assistant incompatible. Ne pas transformer ce test en preuve d’un appel Gemini réel.

## Choix des configurations du benchmark

L’API et le laboratoire permettent désormais de sélectionner un sous-ensemble des trois méthodes et des deux modes, tout en exigeant une cohorte compatible complète en amont. Les six configurations restent le défaut. Choix vides refusés, snapshot limité aux index choisis, tests d’API ajoutés. Le contrôleur scientifique complet conserve ses six configurations inchangées. Build docker-benchmark-selection-build.log en cours ; test frontend étendu dans browser_benchmark_history_check.py (choix et refus des sélections vides, aucun benchmark réellement soumis par ce test).

Choix du benchmark : 57 tests globaux réussis avant ajout du test de snapshot ; puis 19 tests API réussis avec celui-ci. Relancer la suite globale pour obtenir le total exact final après le nouveau test (ne pas additionner arbitrairement les résultats). Observer sémantique à 22:10 : 5579 fichiers de phrases sur 13454 distinctes, 7875 manquants ; ce n’est pas un pourcentage d’indexation finale.

Le contrôle de suivi conversationnel est maintenant réussi : quatre messages persistés, question précédente reprise et réponse précédente exclue de la requête, méthode incompatible refusée. Preuve chat-integration-mocked-generation.json ; génération simulée explicitement.

Total backend actualisé : **58 tests réussis en 15,21 s** après ajout des choix de méthodes/modes et du test de snapshot. Build docker-benchmark-selection-build.log réussi. Déploiement ciblé backend/frontend lancé dans docker-benchmark-selection-start.log ; contrôle frontend browser-benchmark-selection.log en cours. Aucun worker recréé. La dernière suite globale complète réussie comprend neuf scripts ; cette extension finale nécessite encore son contrôle ciblé avant validation.

## Reprise du 8 novembre — restauration et QA

Constat réel : hôte redémarré (~13:14 UTC), conteneurs BAM absents, contrôleur PID précédent absent. Images et volumes bam-rag-lab_pg, bam-rag-lab_qd et bam-rag-redis présents. Dépendances restaurées sans reconstruction ni effacement. Redis AOF=yes, job original failed (AbandonedJobError enregistré le 7 novembre 22:56), heartbeat ancien 22:54, aucun worker/file active. Reprise contrôlée du même ID 8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64, compteur 6 ; worker démarré une seule fois, contrôleur PID 16244, journal pipeline-recovery-20261108.log. Quatre index terminés explicitement vérifiés et conservés. Cache sémantique : 12968/13454 fichiers de phrases présents au premier contrôle ; cela ne prouve pas que les index sémantiques sont prêts.

Les neuf scripts Chromium ont réussi le 8 novembre 13:38–13:40 UTC, dont les nouveaux choix de méthodes/modes. 58 tests backend réussis avant modification des rapports. Rapports scientifiques étendus : meilleurs scores observés par mode/métrique (égalités conservées), analyse par type de question, effet hiérarchique et absence explicite de mesures historiques. Deux tests ajoutés ; total réel **60 réussis en 13,57 s**, pytest.log ; six tests reporting réussis dans reporting-final-test.log. Ruff et 17 fichiers formatés conformes. Dix contrôles d’intégration réels réussis après restauration.

Backend reconstruit et déployé seul pour ces rapports ; worker actif préservé. Retest navigateur des exports en cours dans browser-reporting-final.log. Aucun appel Gemini réel, aucun changement du corpus ou des index existants. Les benchmarks complets restent en attente des deux collections sémantiques.

### Audit renforcé et lisibilité des rapports

Le calcul des 13454 embeddings de phrases est terminé ; le worker indexe réellement 4853 chunks sémantiques en baseline. Ne pas assimiler un nombre de points partiel à une collection prête. L’audit exhaustif a été renforcé : dimensions et Cosine Qdrant, chaîne de parents persistée, absence de cycles/parents d’un autre document, référence et article, contexte déterministe exact et couverture alphanumérique obligatoire. Les quatre collections complètes ont repassé cet audit : provenance-audit-recovery.json, 18400 chunks.

Un contrôle PDF a découvert que les dernières colonnes d’un tableau large étaient coupées. Correction : tableaux par mode à quatre colonnes maximum ; distribution volumineuse remplacée dans le rapport par des statistiques calculées, liste intégrale conservée dans l’export JSON. Tests PDF sur la présence de toutes les métriques, avec normalisation Unicode des ligatures du moteur PDF. Retest navigateur en cours après déploiement backend ciblé.

La vérification complète appellera désormais write_scientific_results.py après A/B/C et D réels pour générer la conclusion française, les classements descriptifs, effets du contexte, coût logique et rapports. Aucun résultat complet n’est écrit avant réussite des six collections et de leur audit.

### Sémantique original complet et audit ciblé

semantic-baseline-audit.json : **4853 chunks complets**, provenance/contexte/parents/vecteurs vérifiés et collection réellement interrogée. Cinq configurations complètes sont donc auditées ; contextualized reste en cours. Le contrôle initial exigeait à tort que le premier résultat soit page 21 ; son assertion a échoué, sans erreur de reconstruction. Inspection réelle : pages par rang [516, 21, 339, 20, 5], article 6/loi 40-17 attendu au rang 2. Le test navigateur vérifie maintenant sa présence dans Top-K et le bon lien PDF, sans imposer un classement artificiellement identique. Le journal d’échec initial semantic-baseline-audit.log est conservé ; le contrôle corrigé est dans semantic-baseline-audit-confirmed.log.

Suite globale backend actuelle : **70 tests réussis en 9,76 s**, Ruff et formatage conformes (19 fichiers). Rapport PDF courant réellement téléchargé : 18 pages, toutes les métriques présentes ; pdf-export-current-verification.json et aperçu inspecté. La capture du dashboard d’évaluation est limitée au viewport pour éviter une image géante sur les 390 lignes attendues ; les 390 lignes restent vérifiées dans le DOM contre les données API lorsque le benchmark complet existera.

## Clôture technique du 8 novembre — corpus complet et livraison

Le job original a terminé le 8 novembre à 14:10 UTC, reprise 6. Six collections complètes queryables : fixes 4565, récursifs 4635, sémantiques 4853 par mode. Audit exhaustif renforcé de **28106 chunks**, zéro caractère alphanumérique omis ; provenance-audit-1268-pages.json. Cohorte active complète. Le contrôleur a terminé normalement à 14:19 après benchmarks et rapports.

A/B/C : a4fb4e73-26a3-4c76-ab77-664933344ee7 ; D : 880a6130-e19b-4840-a46e-e46e0f11f042. 65 questions, 390 lignes chacun. SCIENTIFIC_RESULTS.md et rapports HTML/PDF générés sur les mesures réelles ; second audit indépendant de 780 lignes et du CSV réussi (scientific-independent-audit.json). Pas de gagnant général ; meilleurs MRR descriptifs récursif original 0,6013 et sémantique enrichi 0,6082.

**76 tests backend réussis en 2,42 s**, Ruff/formatage de 20 fichiers conformes. Dix scripts Chromium réussis sur le corpus complet, suite du 8 novembre 14:33–14:38 UTC. Intégration dix contrôles réels et suivi de conversation avec génération simulée réussis. Backend/worker déployés identiques au code par SHA-256 ; quatre URLs HTTP 200 (deployed-code-final.json).

Défaut d’installation vierge corrigé : extraction maître complète et durable créée avant index partiel, représentation JSON canonique des blocs ; cache valide existant conservé. Deux tests sur vrais PDF temporaires et contrôles d’import de références ajoutés. L’import Docker portable de 67 questions (65 positives + 2 défis non validés) a été exécuté ; aucun statut humain inventé. Guide INSTALLATION_AMI.md fourni.

Échecs supplémentaires de QA : sélecteur de page avec frontière de mot incompatible avec score accolé ; test historique citant S1 malgré rang variable dans le corpus complet. Sélecteur corrigé sur le libellé exact, mocks/historique utilisant le rang réel et un passage effectivement supportant la réponse. Échecs conservés dans les journaux dédiés ; dernière suite complète verte. Le rapport PDF ne tronque plus les colonnes. Les exports de comparaison et de benchmark sont isolés, test navigateur dédié réussi.

À votre nouvelle demande, dépôt Git initialisé sans perte d’historique préexistant (aucun dépôt avant cette action). Destination choisie explicitement : nouveau dépôt privé CHAKRAbdedaym/bam-rag-intelligence-lab ; compte SSH vérifié, auteur CHAKRAbdedaym sans co-auteur. Dépôt privé créé, commit/push en préparation après contrôle des secrets. Ne pas confondre création distante et push vérifié.

État : APPLICATION FONCTIONNELLE AVEC LIMITATIONS. Restent externes/non revendiqués : génération Gemini réelle tant que la gratuité n’est pas établie, annotations indépendantes humaines et certification juridique exhaustive. Aucune indexation ou expérience complète n’est encore en attente. Prochaine action de livraison : finaliser archive sans secrets, contrôler le staging, committer et pousser vers le dépôt privé, vérifier le SHA distant et enregistrer la preuve.

Contrôle complémentaire final : browser-benchmark-job-check.json vérifie un lancement réel dans le navigateur (une question existante, fixe/original, corpus complet) jusqu’au worker RQ, à PostgreSQL et aux graphiques/exports. Métriques identiques à la ligne correspondante du benchmark complet. Job et record temporaire supprimés, absence vérifiée ; aucun résultat de démonstration ajouté à la science. Onze scripts vérifiés au total (suite de dix + ce parcours). scripts/browser_suite.py inclut ce onzième scénario pour les prochaines régressions.

## Livraison GitHub privée vérifiée

Push SSH initial terminé avec succès. Commit source bf2893598a5abb6517b64e908d054fad59374c2f identique à `git ls-remote origin refs/heads/main` ; GitHub CLI confirme le dépôt privé CHAKRAbdedaym/bam-rag-intelligence-lab. Auteur unique CHAKRAbdedaym, sans co-auteur. Preuve versionnée : experiments/github-delivery.json. La mise à jour finale ajoute les documents de livraison ; aucun code applicatif ne change après les tests. Archive source contrôlée, sans secrets, modèles ou volumes ; checksum local hors Git pour éviter une référence circulaire. Votre ami peut recevoir cette archive ou accéder au dépôt privé après invitation par le propriétaire. Les limites Gemini/annotations restent inchangées.

## Correction Gemini réelle — 8 novembre 2026

Après confirmation utilisateur du projet Free, reproduction réelle : **404 NOT_FOUND**, gemini-2.5-flash inaccessible aux nouveaux utilisateurs malgré models.get/list. `.env.local` était bien transmis, clé présente et aucune variable proxy dans Docker. Le backend masquait cette cause sans log spécifique. Le candidat 3.8 recommandé a rencontré des ReadTimeout (30/60 s). Modèle stable **gemini-3.6-flash** retenu après Bonjour réel en 1,868 s. Aucune activation de facturation.

Correction des défauts : modèle réel/default/example alignés, diagnostics français structurés et logs sans secrets ; exceptions httpx2 du SDK prises en charge ; clients fermés ; pas de retry 404/429 ; flux vide refusé. Frontend NDJSON robuste aux octets fragmentés, dernière ligne sans saut et arrêt sans done.

**RAG réel Chromium réussi en 3,418 s** : stabilité des prix [S3], loi 40-17/article 6/page PDF 21 ; cinq événements NDJSON dont trois textuels, citation PDF, persistance et réouverture après reload. Preuves gemini-generation-verification.json et browser-gemini-real-check.json ; captures inspectables. Le premier test QA CDP ne pouvait lire le body streamé ; remplacement par observation Response.clone du vrai fetch. Sa question enrichie d’une instruction de forme altérait les passages et obtenait une abstention justifiée. Test final canonique réussi ; aucune génération simulée dans cette preuve.

96 tests backend réussis en 2,63 s, cinq tests NDJSON ; six erreurs Chromium injectées réussies, sept contrôles erreurs historiques, intégration réelle dix contrôles et suivi avec génération simulée réussis. Régression retrieval/comparaison sans génération rejouée. Builds backend/frontend/worker réussis ; code déployé aligné par SHA-256. Six index inchangés, nombres Qdrant réels et deux benchmarks de 390 lignes conservés : gemini-fix-preservation-check.json.

État : génération réelle opérationnelle sur une question sourcée ; certification générale des réponses et annotations humaines indépendantes toujours non revendiquées. Diagnostic détaillé GEMINI_DIAGNOSTIC.md. Prochaine étape de livraison : vérifier le scan secrets et les derniers retours QA, committer/pousser la correction sur le dépôt privé existant, régénérer l’archive source.

### Livraison du correctif Gemini

Correctif 237abf5c54c9d35cbba6c458738b1ee66731fb8e poussé et vérifié identique à main distant sur le dépôt privé existant. Preuve mise à jour dans experiments/github-delivery.json. Auteur unique CHAKRAbdedaym. La génération réelle est opérationnelle sur le parcours vérifié ; services sains, six index et benchmarks complets préservés. Aucun appel supplémentaire n’est requis pour finaliser cette correction.

## Mission Hybrid terminée — checkpoint précis

Trois objectifs implémentés et vérifiés : quatrième assistant de retrieval Hybrid, comparaison à quatre avec note expérimentale /100 et correction ciblée de l’historique. `backend/app/hybrid.py` : une embedding, trois collections du même mode, RRF k=60, regroupement source/contraintes juridiques, provenance détaillée, sélection déterministe sous 4000 tokens. Aucune collection physique créée, aucun index reconstruit.

Bug reproduit : nouvelle conversation ne créait rien et conservait le brouillon. Correction React/API : création immédiate, réinitialisation, mode persistant par message/conversation, restauration du mode, updated_at/tri par activité, actions désactivées pendant réponse, liste actualisée même après première génération en échec. Politique conservée : couple question/réponse sauvegardé atomiquement seulement en réussite. Le suivi de conversation utilise uniquement les questions utilisateur antérieures.

Benchmarks : job 69da459a-d4b0-48c9-a6f4-27a7ddeea30f terminé, benchmark c9d51e5c-23e7-4c44-be5e-11e4ff71a0f2. 130 nouvelles lignes réelles ; anciens benchmarks et collections inchangés, hashes dans hybrid-benchmark-verification.json. Classement dans hybrid-score-ranking.json/CSV. Score Hybrid 54,52 original et 57,22 enrichi. Gain enrichi sur sémantique +0,515 point ; IC95 % [-1,910 ; 2,922], résultat général non concluant. 130 lignes, six métriques et RRF revérifiés indépendamment dans hybrid-independent-audit.json. Le script benchmark_hybrid.py détecte une exécution déjà persistée et ne lance pas de doublon.

108 tests backend verts en 5,01 s. Typecheck/build final Next.js réussi ; images backend/worker actualisées, services opérationnels. Trois scripts QA ciblés : check_hybrid_history.py (quatre méthodes, génération simulée, données synthétiques supprimées), browser_hybrid_check.py (deux modes, scores question connue/libre, quatre stratégies et responsive), browser_rag_check.py (trois recherches originales, comparaison, graphes et exports). Premier build TypeScript échoué sur Result.index absent du type, corrigé ; dernier build vert.

Un seul nouvel appel RAG Hybrid Gemini réel sur le projet Free confirmé : gemini-3.6-flash, 7,797 s, réponse française avec [S2], loi 40-17/article 6/page PDF 21 ; streaming, persistance et réouverture vérifiés. Conversation réelle conservée a52fb364-a456-462c-8002-f6527eb3cd4c. Aucun appel distant dans les 130 benchmarks ni dans les tests de persistance.

Documentation mise à jour : README, ARCHITECTURE, RAG_PIPELINE, EVALUATION, HYBRID_RAG, ACCEPTANCE_CHECKLIST et FINAL_VERIFICATION. Références agent uniquement, aucun gagnant universel. Pas de push GitHub ni de déploiement public. Modifications locales non committées ; aucune indexation en attente. Pour reprendre, consulter ces artefacts et l’état réel des services ; ne pas relancer les benchmarks historiques ou le PDF. Les seules limites scientifiques restent la revue humaine indépendante et la faible taille/dispersion du dataset. L’expansion hiérarchique Hybrid est volontairement refusée : elle est distincte du protocole RRF évalué.

## Publication de la mise à jour Hybrid

Après le checkpoint local ci-dessus, l’utilisateur a explicitement demandé le push GitHub. La livraison regroupe Hybrid, la comparaison à quatre avec scores, les correctifs d’historique, les tests et les preuves de benchmark. Destination : dépôt privé CHAKRAbdedaym/bam-rag-intelligence-lab, branche main ; auteur CHAKRAbdedaym. Aucun changement applicatif supplémentaire ni nouvelle indexation pour cette publication.

Push Hybrid réussi : commit source 8b2127483beee0b0b738a5c9d3331564ab31fc16 publié sur main. Dépôt privé confirmé ; preuve dans experiments/github-delivery.json. Normalisation des fins de lignes du CSV sans modification des valeurs scientifiques.

## Checkpoint final — comparaison pédagogique et RAG sourcé

P0/P1/P2 implémentés et vérifiés. Nouveau grounding.py, prompt bam-fr-grounded-v2 : blocs source avec texte original intégral, IDs, pages, références/articles et hiérarchie ; budget exact des blocs au tokenizer E5. source_map/generation_hits persistants ; contrôles de citations et valeurs numériques sur les seuls passages sélectionnés ; pas de note générative fabriquée. Sources conservées en cas d’absence de clé/erreur, arrêt des trois autres tentatives en cas d’échec commun de quota/auth/modèle/réseau.

Comparaison : K individuel variable, référence attendue depuis le cache brut et hiérarchie, choix du dataset et confirmation explicite d’une variante. Precision de nouveauté pour ne pas compter deux fois une référence ; protocole source-novelty-question-v1. Historique source-coverage-v3 conservé à K=5, même si la question utilise K=2. Conclusion par maximum de note ; égalités conservées, latence secondaire, pas de gagnant sans référence ni hit. Exports CSV/JSON/HTML/PDF cohérents. Détails techniques repliés et qualité générative séparée.

Preuves : comparison-question-verification.json (quatre recherches ciblées mode×K ; objectif BAM Baseline K=2, sémantique/hybride rang 2, 69,58 chacun, fixe/récursif 0). grounded-contexts-verification.json : huit configurations réelles de retrieval/SQL/Redis, SDK simulé inspecté, mapping relu et données synthétiques nettoyées. browser-comparison-grounding.json : douze contrôles, scores et exports actuels, responsive 390/768/1440, zéro exception JS. Historiques des quatre méthodes rejoués avec PostgreSQL réel et génération simulée ; succès.

135 tests backend réussis en 7,66 s ; typecheck/build uniques réussis. Premier lot de tests nouveaux avait une signature de mock incompatible avec les kwargs réels, corrigée sans modifier le contrat API. Version finale : compilation stricte et aucune erreur masquée. Les calculs du cas K=2 sont revérifiés indépendamment.

Un seul nouvel appel réel Gemini 3.6 Flash, projet Free confirmé auparavant : stabilité des prix [S2], source transmise article 6/loi 40-17/page 21. Conversation 35fa8cad-024f-433d-aeef-e33e808b33df sauvegardée et relue avant suppression. Le script a ensuite échoué sur un sélecteur de titre ambigu ; sélecteur corrigé et checkpoint intermédiaire ajouté pour les futures exécutions. Avant le recontrôle, DELETE via frontend a supprimé cette conversation à 20:53:37 UTC, comme d’autres conversations : ne pas restaurer ces suppressions et ne pas appeler à nouveau Gemini. Réouverture source/citations prouvée séparément sur les fixtures des quatre historiques ; limite explicite dans browser-grounded-gemini-real-check.json. Durée/fragments de ce test non conservés, ne pas les inventer.

Aucune réindexation ni benchmark relancé ; vérifier les hashes des trois benchmarks dans comparison-question-verification.json. Les sources, index et expériences scientifiques sont conservés. Nouvelles comparaisons de contrôle ajoutées ; seuls les résultats/conversations synthétiques créés par les scripts sont nettoyés. Documentation COMPARISON_AND_GROUNDING.md, README, RAG_PIPELINE, EVALUATION, ACCEPTANCE_CHECKLIST et FINAL_VERIFICATION actualisée.

État : FONCTIONNEL AVEC LIMITATIONS (annotations agent, contrôles génératifs formels non certifiants). Pas de push GitHub, pas de commit requis, changements locaux conservés. Reprise : lire ce checkpoint et les preuves finales ; aucun développement P0 en attente, aucun traitement long ou appel Gemini supplémentaire nécessaire. Les scripts de contrôle ne doivent pas être confondus avec de nouveaux benchmarks.

Contrôle final terminé : comparison-rag-final-verification.json confirme le SHA-256 des modules déployés backend/worker/frontend, les six index complets inchangés, les trois hashes de benchmarks historiques identiques et les URLs HTTP 200. Scan de 443 fichiers sans clé exposée ; Ruff/formatage et git diff --check conformes. Aucun travail P0 restant ni nouvelle génération nécessaire.

## Autorisation de publication — comparaison et RAG sourcé

Après la clôture locale ci-dessus, l’utilisateur a demandé explicitement le push. Cette livraison inclut le contexte Gemini structuré, la comparaison individuelle à K variable, les références/conclusions, les exports et leurs preuves de validation. Destination : dépôt privé CHAKRAbdedaym/bam-rag-intelligence-lab, branche main. Auteur des nouveaux commits : CHAKRAbdedaym. Aucun changement applicatif ni nouveau test distant pour la publication.

## Mission UI/UX et soutenance — 8 novembre 2026 (contrôles finaux en cours)

Refonte frontend ciblée : variables de thème vert/ivoire, typographie système sans téléchargement, tableaux denses, navigation en quatre groupes, sidebar mobile, historique secondaire des quatre assistants, cartes de sources compactes. Dashboard alimenté par status/scientific-scores, comparaison individuelle et benchmark historique visuellement séparés, résumé d’expérience Évaluation. Nouveau /presentation : neuf écrans, clavier, plein écran, thèmes, exemple persisté et métriques réelles. Les schémas de segmentation sont explicitement pédagogiques.

Preuves déjà acquises : typecheck et lint sans erreur ; cinq tests NDJSON réussis ; build Docker frontend réussi ; comparaison Chromium (12 contrôles, quatre méthodes, K=2/5, modes, exports CSV/JSON/HTML/PDF), PDF.js page 21/recherche et microscope page/plage/article/offsets/dialogue/thème sombre réussis ; sept erreurs injectées correctement rendues. Aucun nouvel appel Gemini, benchmark ou indexage. Code backend inchangé. Six comptes Qdrant et hashes des trois benchmarks historiques identiques : experiments/ui-preservation-check.json.

Reprise immédiate : terminer les sessions de contrôle UI responsive et historique ; vérifier experiments/ui-design-production-check.log et ui-history-production-check.log avant toute validation finale. Le premier lancement concurrent a eu des délais d’attente (pression mémoire) et un sélecteur de test ambigu lorsque des conversations synthétiques portaient le nom « Nouvelle conversation ». Sélecteur précisé ; le contrôle d’historique réutilise désormais le véritable retrieval HTTP du backend pour ne pas charger une seconde copie du modèle. Génération toujours explicitement simulée. Aucun changement de persistance applicative. Le frontend compilé est déjà en service sur localhost:3000 ; seuls ses conteneurs ont été remplacés. Aucun push.

### Clôture UI/UX — version compilée vérifiée

Les derniers contrôles sont terminés. Typecheck, lint et build réussis ; 5/5 tests frontend NDJSON. Chromium : 16 contrôles UI (dont dashboard/explorateur/évaluation/paramètres à 390/768/1440 px et Présentation), 12 contrôles de comparaison, CRUD/historique/citations/erreurs/rechargement des quatre assistants, PDF.js et microscope (21 chunks, offsets page/plage/article), 7 erreurs injectées. Zéro exception JavaScript. Les tests synthétiques nettoient leurs propres conversations ; PostgreSQL, Qdrant et Redis sont réels, Gemini est simulé.

Le délai de renommage du premier lancement n’est pas reproduit lors du contrôle final instrumenté (PATCH HTTP 200 vérifié). Pour réduire la pression mémoire observée, le test d’historique réutilise désormais le retrieval HTTP réel du backend plutôt que charger une seconde copie du modèle. Le sélecteur UI distingue le bouton de création des conversations de même titre. Une course d’hydratation dans la nouvelle Présentation a été corrigée avant le build : les boutons attendent le montage et l’écran initial n’est modifié que si le paramètre step existe.

Preuve consolidée : experiments/ui-final-verification.json. Six index et 28 106 vecteurs inchangés, trois hashes historiques inchangés, sources frontend déployées identiques aux fichiers, six services sains. Aucun code backend modifié, aucune indexation/expérience/appel Gemini supplémentaire. Serveur de prévisualisation 3001 arrêté. Aucun commit, push ou déploiement public.

Accès : http://127.0.0.1:3000 et /presentation ; API http://127.0.0.1:8000/docs. Reprise : aucun travail UI prioritaire en attente. Limites : contrôle Chromium ciblé, pas de certification WCAG ni de couverture Safari/Firefox ; génération distante non retestée. Conserver les changements locaux pour revue.

## Correctif comparaison affichant des tirets — 9 novembre 2026

Cause reproduite sur les comparaisons persistées : la question libre « Quel est l’objectif principal de Bank Al-Maghrib ? » n’est pas automatiquement identique à la question annotée « … dans le statut ? ». Les quatre recherches réussissent mais les métriques individuelles sont nulles faute d’association explicite ; huit lignes de benchmark historique restent disponibles. Ne pas fabriquer de scores ni associer silencieusement une référence juridique.

Correctif frontend : explication visible, cellules indisponibles regroupées au lieu de séries de tirets, temps conservés, bouton donnant le focus au sélecteur de question évaluée et aide avant la saisie. Une référence non retrouvée est nommée explicitement « Non retrouvé ». Aucun calcul/API/index modifié. Typecheck/lint réussis ; build et contrôle Chromium ciblé en cours. Reprise : consulter comparison-empty-build.log, lancer browser_comparison_empty_check.py après mise à jour du frontend compilé ; conclure uniquement après vérification des deux modes et du cas sans référence.

### Validation du correctif d’affichage — 9 novembre 2026

VALIDÉ sur le frontend compilé localhost:3000 : typecheck, lint et build réussis ; Chromium vérifie la question libre sans tirets ni note inventée, quatre latences réelles, benchmark historique conservé, bouton vers le sélecteur, puis les quatre notes/rangs égaux à l’API pour une question annotée en Baseline et Contextualized. Largeurs 390/768/1440 contrôlées ; zéro exception JavaScript. Les trois comparaisons synthétiques ont été supprimées par leur identifiant ; aucun appel Gemini, aucune modification d’index/benchmark/backend. Hashes des deux modules frontend déployés vérifiés. Preuve : experiments/comparison-empty-check.json ; captures comparison-no-reference-fixed.png et comparison-reference-fixed.png ; journaux comparison-empty-*.log.

Utilisation : pour obtenir des notes individuelles, choisir une « Question du jeu d’évaluation », puis relancer « Comparer les quatre méthodes ». Une reformulation peut être reliée à la référence sélectionnée via la confirmation explicite existante ; elle n’est jamais associée silencieusement. Aucun travail restant pour ce correctif, aucun push effectué.

## Correctif de fond — références perdues entre comparaisons (9 novembre 2026)

Le correctif visuel précédent ne suffisait pas. Diagnostic réel : la question existante 85fa71a1-071f-47e7-8df1-542d418d14b2 (« À quelle date le recueil est-il mis à jour ? ») était marquée validée mais ses offsets ne portaient aucun document_id. Une sélection explicite renvoyait alors quatre métriques nulles. Après contrôle de la page PDF 1 et de ses offsets [406,435[, ajout du seul document_id manquant ; texte et statut de validation conservés. Sauvegarde avant/après : experiments/comparison-reference-repair.json.

Autre cause : une formulation déjà explicitement associée à une question de référence perdait cette association lors d’un nouvel appel sans reference_question_id. Le backend réutilise maintenant une association exacte précédemment confirmée et effectivement évaluée, si la question source est toujours validée et liée au corpus actif. Les associations non confirmées, contradictoires, appartenant à une autre formulation ou à un autre document ne deviennent pas une vérité terrain. Une référence explicitement sélectionnée mais incompatible produit une erreur claire. Les doublons incomplets ne masquent plus une référence exacte complète. Aucune similarité approximative n’attribue une note.

Validation : PYTHONPATH=backend OMP_NUM_THREADS=2 .venv/bin/pytest backend/tests/test_comparison_grounding.py backend/tests/test_hybrid.py -q → 45 réussis ; Ruff/formatage conformes. Image backend reconstruite via le profil offline, seul backend remplacé après confirmation d’absence de jobs actifs. Chromium réel : question date répétée deux fois ; formulation libre BAM déjà confirmée répétée, modes Baseline/Contextualized, rechargement navigateur ; les quatre notes/rangs correspondent à l’API. Deux questions concaténées restent sans note inventée. Zéro exception JavaScript ; aucun appel Gemini. Les comparaisons synthétiques du contrôle sont nettoyées. Preuve : experiments/comparison-reference-browser.json ; capture comparison-reference-repeat.png. Les six index (28 106 vecteurs) et les hashes des trois benchmarks historiques sont inchangés ; hash du module backend déployé vérifié.

Les anciens rapports sont conservés avec leur résultat historique ; relancer la comparaison pour obtenir le résultat corrigé. Aucune réindexation, expérience, modification de formule, modification de prompts ou publication GitHub. Aucun travail restant pour ce correctif.

## Publication autorisée — 16 novembre 2026

L’utilisateur demande le push de la dernière version. Livraison sur main du dépôt privé CHAKRAbdedaym/bam-rag-intelligence-lab : refonte UI/UX, neuf écrans de Présentation, clarification des notes indisponibles et correction des références de comparaison. Auteur unique des nouveaux commits : CHAKRAbdedaym. Contrôle de secrets relancé : 495 fichiers inspectés sans clé ; git diff --check conforme ; origin/main synchronisé avant commit. Les validations applicatives sont celles documentées ci-dessus ; aucun benchmark, indexage ou appel Gemini supplémentaire pour cette publication. Les bases et modèles locaux restent exclus de Git.

## Phase 2 multi-agents — checkpoint du 23 novembre 2026

Nouveaux modules backend/app/multiagent : schémas Pydantic, cinq rôles, SDK GenAI async JSON, contrôles de provenance/affirmations/options, orchestrateur RQ avec quatre contrôleurs parallèles, corrections/réexamen, budgets, deadline 900 s, annulation durable séparée, checkpoints SQL et journal JSONL atomique dans data/agent_logs. Routes /api/v1/multiagent, exports JSON/JSONL/HTML/PDF, baseline mono-agent et banc d’évaluation apparié séparé des anciens benchmarks. Routes frontend /multiagent et /multiagent/evaluation ajoutées, navigation depuis la sidebar. Aucun index modifié.

Dataset : 20 scénarios complexes, 62 passages contrôlés directement dans le PDF ; références relues par agent, pas par un juriste indépendant. Fichiers experiments/multiagent/complex_questions.json, dataset_verification.json et copie embarquée backend/app/multiagent/dataset.json. Les options attendues sont des voies décisionnelles conditionnelles ; leur exhaustivité juridique n’est pas certifiée.

Tests : 40 tests nouveaux ciblés passent ; 176 tests de la suite globale passaient avant les cinq derniers tests ajoutés. Typecheck et lint frontend passent sans avertissement. Construction Docker backend/worker/frontend en cours ; ne pas déclarer encore l’intégration navigateur validée. Scripts QA isolés prévus avec vraie PostgreSQL/Qdrant/Redis/RQ, Gemini explicitement simulé ; ne jamais les compter comme expériences scientifiques.

Fournisseur : projet Free sans facturation confirmé par l’utilisateur. Un seul appel minimal réel a retourné 504 DEADLINE_EXCEEDED (~19,5 s), preuve dans data/multiagent_experiments/provider-probe.json. Ne pas multiplier les essais ; une expérience appariée réelle bornée sera lancée après déploiement puis arrêtée au premier blocage. Aucun résultat de qualité inventé.

Reprise : vérifier experiments/multiagent/docker-build.log ; déployer uniquement les images nécessaires après vérification qu’aucun job actif n’existe. Lancer la QA Chromium/RQ isolée, corriger les défauts. Lancer le banc réel si fournisseur accessible ; exporter ses résultats réels ou son rapport partiel. Finir tests/régressions, audits et documentation. Aucun push autorisé pour cette phase.

Contrôle intermédiaire : 43 tests multi-agents ciblés réussis ; suite globale de 181 tests réussie avant ajout des trois derniers cas. Un parcours API/RQ réel isolé a atteint VALIDATED avec deux versions et quatre contrôles par cycle, fournisseur SIMULÉ. Le script initial l’a déclaré en attente trop tôt (120 s), alors que le job a réellement terminé en environ 187,5 s sous forte saturation I/O. Résultat inspecté dans PostgreSQL puis données synthétiques supprimées après libération du verrou. Ne pas substituer cette inspection au parcours Chromium complet, encore à exécuter après compilation. Les essais suivants doivent attendre la fin effective du job avant nettoyage. Nouveau journal JSONL contient sorties structurées et versions complètes, pas seulement des références à des messages « terminé ».

Validation intermédiaire phase 2 : parcours Chromium/RQ complet réussi (8 groupes de contrôles), vraie PostgreSQL/Qdrant/Redis et fournisseur SIMULÉ, zéro exception JavaScript. Deux drafts, huit rapports de contrôle, dix appels simulés et trois remarques résolues ; scénario final mesuré à ~32 s. Journaux/versions/matrice/export PDF/JSONL, rechargement, responsive 390/768/1440, thème sombre, annulation et erreur fournisseur vérifiés. Données synthétiques nettoyées. Preuves : experiments/multiagent/browser-check.json, decision-matrix.png et software-test-log.jsonl (explicitement simulé).

Expérience réelle : cee28ef7-77e3-45ae-ac4e-daa1a97fd7f5. 20 questions / 40 configurations planifiées. Premier scénario baseline réellement tenté, retrieval réel réussi puis Google 503 UNAVAILABLE ; 29,9 s, 1 tentative LLM, aucune réponse générée ni score. Arrêt immédiat, 39 configurations NOT_RUN. Rapports partiels réels : experiments/multiagent/results.csv, results.json, analysis.md, final_report.pdf. Aucun nouveau retry fournisseur autorisé automatiquement tant que ce blocage persiste. Le test minimal séparé avait retourné 504. Projet Free confirmé ; aucune facturation activée.

Audit en cours : ajout des recherches à la demande du principal, consultation des articles voisins par le contrôleur d’exhaustivité, et mesures murales par étape ; 186 tests backend réussis, typecheck/lint sans erreur. Dernière compilation synchronise ces compléments et l’affichage des métadonnées, durées et reprise des expériences non exécutées. Reprise : vérifier final-build.log/final-start.log, effectuer le dernier parcours Chromium après synchronisation, vérifier les hashes des index/benchmarks et modules déployés, terminer rapport/checklist. Aucun push.

## Clôture phase 2 — 23 novembre 2026

FONCTIONNEL AVEC LIMITATIONS : 188 tests backend (47 nouveaux), 5 frontend, typecheck/lint/build réussis ; Chromium logiciel 8 groupes et évaluation réelle partielle 4 groupes, zéro exception JavaScript. Reprise PostgreSQL/RQ après échec simulé : trois appels réussis réutilisés, deux versions, huit contrôles, deadline non prolongée. Régression des quatre méthodes et PDF réussie. Les derniers diagnostics distinguent clé absente, retrieval indisponible et Google 503.

20 scénarios et 62 passages PDF préparés ; expérience réelle cee28ef7-77e3-45ae-ac4e-daa1a97fd7f5 bloquée au premier essai par Google 503 : 1 configuration tentée, 0 réponse, 0 note, 39 NOT_RUN, aucune paire complète. Aucun retry ni gain scientifique inventé. Résultats et PDF partiels dans experiments/multiagent/. Projet Free confirmé ; aucune facturation activée.

Six collections (28 106 vecteurs), anciens benchmarks et sources déployées contrôlés : inchangés/conformes. Logs et analyses persistants après redémarrage ; données QA synthétiques nettoyées. Rapport complet docs/MULTIAGENT_FINAL_REPORT.md, checklist docs/MULTIAGENT_ACCEPTANCE.md, manifeste experiments/multiagent/final-verification.json.

Reprise précise : aucune fonctionnalité logicielle prioritaire en attente. Débloquer le fournisseur, vérifier une première réponse structurée réelle puis reprendre les configurations NOT_RUN via l’interface ; ne pas rejouer les résultats réussis. Les essais en échec restent conservés et nécessitent une nouvelle expérience si on veut les retester. Ne pas réindexer, recalculer les embeddings ou relancer les benchmarks historiques. Aucun push autorisé/effectué.

## Correctif UX et refus Gemini 400 — 24 novembre 2026

Retour utilisateur : pages incompréhensibles, essais tous bloqués et tableaux de 40 lignes non exécutées. Cause provider reproduite réellement : HTTP 400 INVALID_ARGUMENT, « specified schema produces a constraint that has too many states for serving ». Le schéma JSON de DraftContent cumulait des bornes maxItems/maxLength imbriquées ; Google ne pouvait pas construire son décodeur contraint. Nouveau provider_schema conserve forme/propriétés/enum/références et retire les bornes de génération coûteuses ; validation Pydantic complète conservée localement. Attention : conserver la propriété métier Option.title en retirant seulement le mot-clé de schéma title. 48 tests ciblés réussis, dont cette non-régression.

UX en cours de déploiement : question + bouton, contexte et paramètres repliés ; anciennes analyses dans un historique compact ; erreur unique et distinction recherche documentaire/rédaction ; boutons de relance créant un nouvel essai (une ancienne deadline peut être expirée). Pas de cartes d’agents et de sections vides avant un premier draft ; sources et chronologie repliées. Comparaison : un scénario par défaut, essais via sélecteur, aucun tableau de configurations non exécutées ni graphique de temps en l’absence de qualité évaluée. Exports, protocole et test des vingt scénarios restent accessibles dans les détails.

Reprise : attendre simple-build.log/simple-start.log et contrôle de hash ; tester un parcours réel borné après correction (projet Free confirmé), sans relancer le benchmark complet. Le premier contrôle distant du schéma allégé n’a pas pu enregistrer son résultat à cause d’un PermissionError local dans le répertoire de rapports appartenant au conteneur ; ne pas le compter comme validation attestée. Détail : schema-fix-provider-recording-error.json. Prévoir un résultat privé dans data/agent_logs (accessible) ou utiliser directement les routes/worker pour la preuve suivante. Terminer Chromium responsive et vérification de la comparaison vide. Préserver tous les anciens essais, index et benchmarks. Aucun push.

## Livraison UX simplifiée et correction Gemini — 24 novembre 2026

**État : FONCTIONNEL AVEC LIMITATIONS.** Frontend simplifié déployé sur http://localhost:3000/multiagent ; comparaison sur /multiagent/evaluation. Un champ question et une action principale, exemple prérempli sans appel IA, paramètres/contexte/historique repliés. Les erreurs sont expliquées une seule fois ; sources et diagnostic restent consultables. La comparaison teste un scénario par défaut, conserve les options du lot complet et n’affiche plus de tableau de quarante configurations absentes ni de graphiques de temps sans réponse évaluée. Aucune donnée historique supprimée.

**Cause corrigée et preuve réelle.** Le refus HTTP 400 INVALID_ARGUMENT provenait du schéma de décodage JSON trop complexe (« too many states for serving »). Le schéma envoyé à Google conserve la structure et retire les contraintes combinatoires ; Pydantic applique toujours toutes les bornes localement. L’analyse réelle `16e620f9-cc5a-4f16-81fa-fb21bfc9bb66`, modèle `gemini-3.6-flash`, a produit un draft (trois affirmations, deux options) et deux rapports de contrôle réels. Deux autres contrôleurs ont atteint leur délai individuel de 80 s : arrêt BLOCKED / GEMINI_TIMEOUT, Google 504 DEADLINE_EXCEEDED, total 146,7 s. Cinq appels tentés, cinq sources, aucune validation globale. Ne pas présenter cette réponse comme juridiquement vérifiée. Preuve : `experiments/multiagent/schema-fixed-rag-real.json`.

Un audit déterministe en lecture seule de ce draft retrouve trois citations non littérales ; pages, lois, articles et sources existent mais cela ne suffit pas à valider les affirmations. Preuve : `simple-real-source-check.json`. Correction supplémentaire : même lorsqu’un autre contrôleur échoue, les rapports déjà reçus et anomalies déterministes restent dans les remarques et la synthèse provisoire des nouvelles analyses. Les anciennes traces restent intactes.

Pour les nouvelles analyses, délai individuel configurable `MULTIAGENT_AGENT_TIMEOUT_SECONDS=120`, borné 10–180 s, toujours limité par la deadline globale de 900 s. Les anciens checkpoints gardent leur configuration. Cette nouvelle limite ne garantit pas la disponibilité du fournisseur et n’a pas fait l’objet d’un nouvel appel réel. Aucun benchmark complet relancé ; aucune facturation activée.

**Vérifications exécutées.**

- Suite backend : **191 tests réussis**, `simple-backend-tests.log` ; Ruff ciblé réussi (`simple-final-lint.log`).
- Frontend : typecheck et lint réussis (`simple-typecheck.log`, `simple-lint.log`), build production réussi (`simple-final-build.log`). Frontend/backend/worker redéployés ; six services sains.
- Chromium UX : **5 groupes réussis**, aucun `pageerror`, largeurs 390/768/1440, sombre ; nouvelle demande et test unitaire de scénario interceptés explicitement (aucun appel fournisseur). Lecture du vrai draft provisoire, matrice, deux rapports, liens PDF, rechargement et exports JSON/HTML/PDF vérifiés. Preuve : `simple-browser-check.json`, captures `simple-*.png`.
- Chromium expérience historique : **4 groupes réussis**, vraie SQL/JSONL et exports JSON/CSV/HTML/PDF cohérents ; aucun appel IA, aucune ligne non exécutée affichée par défaut. Preuve : `evaluation-browser-check.json` et `simple-evaluation-browser.log`.
- Préservation : six collections, **28 106 vecteurs**, hashes des benchmarks historiques inchangés ; sources déployées identiques au workspace ; aucun secret dans les bundles client. Preuve : `delivery-preservation.json`, `simple-preservation-check.log`.

**Reprise éventuelle.** Utiliser la page principale pour une question, plutôt que le laboratoire d’expériences. « Réessayer cette question » crée un nouvel essai avec une deadline neuve ; les anciens essais en erreur ne sont pas des appels de la version corrigée. Les vingt scénarios n’ont toujours aucune comparaison réelle complète : ne pas inventer de score. Attendre la disponibilité du fournisseur puis reprendre de manière bornée, sans réindexation ni modification des anciens benchmarks. Aucun push effectué.

Contrôle final complémentaire : build frontend après correction du libellé d’annulation réussi (`simple-cancel-build.log`, déployé). Suite Chromium complète réexécutée sur cette version : **8 groupes réussis**, zéro exception JavaScript ; vrais PostgreSQL/Redis/RQ/Qdrant et fournisseur explicitement simulé. Boucle de révision sur deux cycles, versions, matrice, sources, téléchargements, historique, annulation, panne fournisseur, scénarios et navigation historique vérifiés (`browser-check.json`, `simple-full-qa.log`). Le wrapper `scripts/run_multiagent_simple_qa.py` lance les processus QA dédiés et les arrête après le test ; les analyses synthétiques créées sont nettoyées. Les cinq groupes UX et les quatre groupes d’exports historiques restent complémentaires, pas des évaluations scientifiques. Aucune nouvelle génération réelle pour ces contrôles.

## Rotation de clé Gemini et tests réels — 24 novembre 2026, après le rapport initial

La nouvelle clé fournie par l’utilisateur a été remplacée dans `.env.local` (ignoré Git, permissions 600), sans être imprimée ni copiée dans la documentation. Aucun job actif avant recréation du backend et du worker, sans build. Présence et égalité de la clé vérifiées dans les deux conteneurs. Modèle conservé : `gemini-3.6-flash`. Projet Free confirmé ; aucune facturation activée.

Vérifications effectuées :

- Génération minimale réelle depuis le conteneur : « Bonjour. », deux événements de streaming, succès en 6,279 s (`experiments/gemini-key-rotation-20261124-minimal.json`).
- Vrai RAG Hybrid dans Chromium : question sur l’objectif principal de BAM, réponse française, citations [S2] vers loi 40-17 / article 6 / page PDF 21, cinq événements NDJSON, sauvegarde et réouverture après rechargement vérifiées. Durée du parcours 88,123 s ; zéro exception JavaScript (`gemini-key-rotation-20261124-rag-check.json`).
- Huit configurations de retrieval (quatre méthodes × deux modes) testées à K=2 sans génération, provenance des seize passages contrôlée ; aucun nouvel index (`gemini-key-rotation-20261124-retrieval.json`).
- Suite backend : 191 tests réussis en 11,41 s. Six services sains ; six collections et 28 106 vecteurs préservés ; scan des bundles client sans nouvelle clé.
- Un véritable essai multi-agents borné a été exécuté sur le scénario utilisateur d’agrément / sous-traitance : run `713705ad-a067-4cb1-8611-962e961fd478`, Hybrid contextualisé, K=5, deux cycles maximum, douze appels maximum, quatre recherches maximum, deadline 600 s, timeout individuel 120 s. Il a produit un draft réel mais s’est arrêté sur **Google 503 UNAVAILABLE** pendant les contrôles : cinq appels tentés, zéro rapport terminé, cinq remarques conservées, durée totale 73,18 s. Aucun cycle de correction réel complet ; aucune validation juridique globale. Preuve `experiments/multiagent/key-rotation-20261124-result.json`. La nouvelle clé ne supprime donc pas l’indisponibilité du fournisseur.
- Liste de modèles consultée sans génération. Un contrôle réel unique du vérificateur de références sur `gemini-2.5-flash`, pourtant listé, a reçu **404 NOT_FOUND** : modèle inaccessible à ce projet. Aucun basculement silencieux et modèle 3.6 conservé (`key-rotation-20261124-alternative-model.json`).

Le statut reste **FONCTIONNEL AVEC LIMITATIONS** : clé et chat RAG réel validés ; contrôles multi-agents réels toujours bloqués par Google 503. Aucun benchmark historique ni dataset réécrit, aucune réindexation, aucun push. Aucun nouveau build frontend nécessaire : changement de configuration serveur uniquement. Ne pas promettre que tous les agents fonctionnent réellement à partir du seul succès du chat. Bilan consolidé : `experiments/gemini-key-rotation-20261124-final.json`.

## Publication publique demandée — 19 décembre 2026

L’utilisateur autorise explicitement le push de la dernière version et le passage du dépôt à public. Préparation de la livraison de la phase 2 et des corrections UX/Gemini existantes ; copie du rapport du workspace vers `rep/final.md`, instructions de clonage HTTPS et configuration personnelle. L’historique Git (8 commits / 385 blobs) et les fichiers préparés ont été contrôlés sans clé détectée. Cinq alertes génériques du scanner sont des SHA-256 et un identifiant UUID de test, vérifiés manuellement. Les volumes et journaux privés restent exclus. Les services restent arrêtés et aucun appel fournisseur n’est lancé. Voir `docs/PUBLICATION.md` et `experiments/publication-20261219-check.json`.

Contrôles de publication terminés : 381 fichiers de l’index Git examinés sans clé détectée, 191 tests backend réussis en 9,07 s après isolation de deux fixtures de comparaison vis-à-vis de PostgreSQL, typecheck et lint ciblé réussis. Les services et données persistantes restent arrêtés et conservés.
