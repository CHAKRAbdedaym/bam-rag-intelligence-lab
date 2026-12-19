# Vérification finale — 8 novembre 2026

**APPLICATION FONCTIONNELLE AVEC LIMITATIONS.** Gemini réel est désormais vérifié sur une question sourcée ; aucune certification humaine du dataset n’est revendiquée. Les vérifications historiques et incidents sont conservés dans FINAL_VERIFICATION_HISTORY.md et PROGRESS.md.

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
| Backend pytest | pytest-gemini-fix.log : **96 réussis en 2,63 s**, zéro échec final |
| Ruff et formatage | tous contrôles réussis ; 22 fichiers conformes |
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

Gemini : génération réelle vérifiée avec gemini-3.6-flash après confirmation utilisateur du plan Free ; aucune facturation activée. Le modèle 2.5 précédent renvoyait 404 NOT_FOUND, retiré pour les nouveaux utilisateurs. Voir GEMINI_DIAGNOSTIC.md et gemini-generation-verification.json. Aucune validation humaine indépendante ou certification juridique exhaustive. Hiérarchie heuristique, césures ambiguës et tableaux préservés avec prudence, suivi conversationnel simple, application locale sans authentification publique. Ces limites restent visibles dans le rapport final et la checklist.

## Correction Gemini et nouvelle vérification réelle

Erreur initiale réelle 404 NOT_FOUND : gemini-2.5-flash retiré pour les nouveaux utilisateurs, malgré les métadonnées accessibles. Remplacement vérifié gemini-3.6-flash ; essai 3.8 non retenu après ReadTimeout. Clé présente dans Docker, .env.local transmis, aucune clé exposée. Erreurs fournisseur structurées et journalisées sans contenu sensible ; httpx et httpx2 pris en compte.

Minimal réel Bonjour en 1,868 s. RAG réel depuis Chromium en 3,418 s : stabilité des prix [S3], loi 40-17/article 6/page PDF 21 vérifiés ; cinq événements NDJSON dont trois textuels, persistance et réouverture après rechargement. browser-gemini-real-check.json et captures associées. Le premier essai navigateur comportait une instruction de forme ajoutée à la question, dégradait le retrieval et obtenait une abstention ; l’outil CDP ne pouvait pas lire le body streamé. Le contrôle corrigé conserve la question canonique et observe une copie du vrai flux avec Response.clone, sans mock fournisseur.

96 tests backend, cinq tests NDJSON, six scénarios Chromium d’erreurs injectées ; tests historiques de retrieval, comparaison sans génération et erreurs rejoués. gemini-fix-preservation-check.json compare les index avant/après et le SHA-256 des modules déployés backend/worker. Les expériences scientifiques antérieures ne sont pas recalculées ni modifiées par ce changement de modèle de génération.

## Vérification finale de la mission Hybrid

- Backend : **108 tests réussis en 5,01 s**, zéro échec final ; hybrid-pytest.log. Ruff et formatage conformes (25 fichiers). Les deux assertions héritées limitant la comparaison à trois pipelines ont été adaptées à quatre ; aucun test supprimé. Défaut de typage Result.index trouvé au premier build puis corrigé, sans masquer TypeScript.
- Frontend : typecheck et build Docker réussis ; hybride, comparaison à quatre, score individuel connu/absent, huit scores historiques et graphiques vérifiés dans Chromium. Responsive 1440/768/390 sans débordement de page.
- Historique : bug constaté avant correction ; quatre parcours PostgreSQL/Redis/Qdrant réels, génération simulée. Deux échanges et deux conversations, reload, rôles/sources/citations, modes, ordre, renommage, suppression isolée et échec de génération sans persistance partielle. Toutes les données synthétiques de ces parcours sont supprimées.
- Régression : trois recherches originales, comparaison quatre stratégies/20 passages, graphe des 130 mesures Hybrid, exports HTML/PDF et responsive ; dix contrôles réussis, browser-rag-check.json.
- Gemini Hybrid réel : gemini-3.6-flash, projet Free déjà confirmé par utilisateur, **7,797 s**, cinq événements NDJSON dont trois textuels ; stabilité des prix [S2], loi 40-17/article 6/page PDF 21. Réponse sauvegardée et réouverte, zéro erreur JavaScript. Aucun appel Gemini pour les benchmarks.
- Nouvelle science : benchmark **c9d51e5c-23e7-4c44-be5e-11e4ff71a0f2**, 65 questions × deux modes = 130 lignes réelles. Six métriques et scores RRF recalculés indépendamment, aucune réexécution des 780 mesures historiques. Qdrant inchangé et hashes des deux benchmarks d’origine identiques.
- Score /100 : fixe 53,43/54,19 ; récursif 54,52/55,44 ; sémantique 53,80/56,70 ; hybride 54,52/57,22 (Baseline/Contextualized). IC95 % des différences Hybrid−récursif original [-1,256 ; 1,256], Hybrid−sémantique enrichi [-1,910 ; 2,922] : pas de supériorité générale établie. Annotation agent, pas d’expertise humaine indépendante.

La politique rrf-source-v1, la formule, les limites et les commandes ciblées sont décrites dans HYBRID_RAG.md. Le stockage et les migrations existants sont conservés. Aucun nouvel index, aucune dépense activée, aucun push ni déploiement public.

## Mission finale : comparaison par question et contexte Gemini structuré

**FONCTIONNEL AVEC LIMITATIONS SCIENTIFIQUES.** 135 tests backend réussis en 7,66 s (comparison-rag-pytest.log), Ruff et formatage conformes ; typecheck et une construction backend/worker/frontend réussis. Aucun modèle d’embeddings, index ou benchmark historique reconstruit.

Correction du blocage K≠5 et du masquage de l’historique : question actuelle évaluée au K demandé, historique K=5 affiché séparément. Precision individuelle mesure les nouveaux passages pertinents, protocole source-novelty-question-v1 ; ancien protocole source-coverage-v3 conservé. Conclusion par maximum de la note avec égalités et absence de gagnant sans vérité terrain. Sources attendues exactes et statut visibles ; variantes associées seulement après confirmation explicite.

Question réelle objectif BAM, Baseline K=2 : fixe/récursif absents ; sémantique et hybride pertinents au rang 2, 69,582541375/100. Baseline K=5 : rangs 3/4/2/2. Contextualisé K=2/5 : quatre rangs 1. Ces nouvelles recherches ciblées sont dans comparison-question-verification.json, les données scientifiques antérieures ne changent pas.

grounded-contexts-verification.json : huit configurations avec Qdrant/SQL/Redis réels, SDK simulé ; contenu réellement soumis au SDK inspecté, IDs/texte/pages/modes et budget vérifiés. Contexte bam-fr-grounded-v2 avec métadonnées séparées. Citations et support contrôlés sur generation_hits, pas tous les résultats. Source_map conservé en historique. Pas de répétition des tentatives sur erreur commune de quota/modèle/clé.

browser-comparison-grounding.json : douze contrôles réels de l’interface, scores API/UI, questions libres/dataset/variantes, modes et K, référence, égalité, benchmark historique, exports JSON/CSV/HTML/PDF et responsive. Réponses et quota simulés dans cette phase, zéro appel fournisseur. hybrid-history-check.json : quatre historiques et citations après reload, données de test supprimées.

Un seul nouvel appel réel, Gemini 3.6 Flash : réponse française de stabilité des prix [S2], réellement transmise, loi 40-17/article 6/page 21. Streaming terminé, lien source et sauvegarde SQL contrôlés. Le sélecteur de réouverture du script QA a rencontré des titres identiques ; correction du sélecteur sans modifier l’application. Avant le recontrôle, la conversation a été supprimée par une requête DELETE du frontend (20:53:37 UTC), sans restauration ni nouvel appel. Les nombres de fragments et durée non récupérés ne sont pas inventés. Voir browser-grounded-gemini-real-check.json ; la réouverture est prouvée séparément avec génération simulée.

Aucune certification générale de fidélité Gemini ni annotation humaine indépendante. La comparaison distingue entièrement qualité du retrieval, contrôles génératifs estimés et meilleur score global observé. Documentation : COMPARISON_AND_GROUNDING.md. Modifications locales, aucun push GitHub.

## Livraison UI/UX et soutenance — 8 novembre 2026

Statut : **frontend terminé et vérifié dans Chromium, avec limites de validation documentées**. Backend, corpus, prompts, fusion RRF, métriques et benchmarks préservés.

| Élément | État et preuve |
|---|---|
| Design system | VALIDÉ : thèmes vert/ivoire et sombre, typographie système, chiffres tabulaires, focus et mouvement réduit ; captures ui-dashboard-desktop.png et ui-presentation-dark-mobile.png |
| Navigation | VALIDÉ : groupes Explorer/Interroger/Analyser/Configuration, sidebar rétractable, mobile/Escape et thème persistant |
| Dashboard | VALIDÉ : pages/index/stratégies/modèle/statut et meilleure note lus depuis les APIs ; vérification numérique avec les réponses serveur |
| Quatre assistants | VALIDÉ : historique secondaire, mobile repliable, messages et sources compactes ; CRUD, isolation, recharge, rôles et citations régressés |
| Comparaison | VALIDÉ : verdict individuel, égalités, références/tableau/graphe, réponses et détails ; historique global distinct. Calculs inchangés |
| Évaluation | VALIDÉ : résumé d’expérience, tableaux et graphiques harmonisés ; affichage/navigation responsive. Aucun benchmark relancé |
| PDF et microscope | VALIDÉ : PDF.js page 21, texte/recherche, dialogue clavier, 21 chunks reconstruits, plage et article, mode sombre |
| Mode Présentation | VALIDÉ : neuf écrans, diagrammes explicitement pédagogiques, comparaison persistée et scores serveur, clavier/plein écran/thèmes, trois largeurs |
| Responsive | VALIDÉ : 390/768/1440 px, navigation/tableaux/graphiques ; pas de débordement de page dans les scénarios contrôlés |
| Non-régression données | VALIDÉ : six comptes Qdrant (28 106 vecteurs), hashes des trois benchmarks identiques et sources déployées vérifiées |

Commandes réellement exécutées depuis la racine :

```sh
cd frontend
npm run typecheck
npx next lint
node --experimental-strip-types --test tests/generation-stream.test.ts
cd ..
docker compose -f docker-compose.yml -f docker-compose.offline.yml build frontend
docker compose -f docker-compose.yml -f docker-compose.offline.yml up -d --no-deps --no-build frontend
.venv/bin/python scripts/browser_ui_design_check.py
.venv/bin/python scripts/browser_comparison_grounding.py
OMP_NUM_THREADS=2 .venv/bin/python scripts/check_hybrid_history.py
.venv/bin/python scripts/browser_pdf_check.py
.venv/bin/python scripts/browser_microscope_check.py
.venv/bin/python scripts/browser_errors_check.py
.venv/bin/python scripts/check_secret_exposure.py
git diff --check
```

Résultats : typecheck/lint/build réussis ; 5 tests frontend réussis ; 16 contrôles UI, 12 contrôles comparaison, 4 parcours complets d’historique, 2 parcours documentaires et 7 erreurs injectées réussis. Zéro exception JavaScript. Les exports JSON/CSV/HTML/PDF sont cohérents avec les métriques API. Les services frontend/backend/PostgreSQL/Qdrant/Redis/worker sont sains. URLs frontend / et /presentation, API /api/v1/health : HTTP 200. Manifeste : experiments/ui-final-verification.json ; journaux ui-*-production-check.log et ui-frontend-build.log.

Incidents traités : course d’hydratation de Présentation corrigée avant compilation ; sélecteur de test « Nouvelle conversation » précisé ; délais du lancement concurrent sous pression mémoire, puis validation finale des historiques avec suivi du PATCH et retrieval HTTP réel sans double modèle. Aucune modification applicative de la persistance.

Limites : pas de nouvelle génération réelle Gemini (mocks explicites pour la régression), pas de certification d’accessibilité exhaustive ni d’essai Safari/Firefox. Les anciennes garanties scientifiques restent celles des expériences historiques ; aucune nouvelle expérience n’est revendiquée. Aucun push, déploiement public, suppression de données existantes ou nouvel index.

Démarrage des images locales existantes : `docker compose up -d`. Ouvrir http://127.0.0.1:3000 ; soutenance http://127.0.0.1:3000/presentation ; OpenAPI http://127.0.0.1:8000/docs. La reconstruction ciblée ci-dessus utilise le cache de dépendances local du profil offline.

### Validation du correctif d’affichage — 9 novembre 2026

VALIDÉ sur le frontend compilé localhost:3000 : typecheck, lint et build réussis ; Chromium vérifie la question libre sans tirets ni note inventée, quatre latences réelles, benchmark historique conservé, bouton vers le sélecteur, puis les quatre notes/rangs égaux à l’API pour une question annotée en Baseline et Contextualized. Largeurs 390/768/1440 contrôlées ; zéro exception JavaScript. Les trois comparaisons synthétiques ont été supprimées par leur identifiant ; aucun appel Gemini, aucune modification d’index/benchmark/backend. Hashes des deux modules frontend déployés vérifiés. Preuve : experiments/comparison-empty-check.json ; captures comparison-no-reference-fixed.png et comparison-reference-fixed.png ; journaux comparison-empty-*.log.

Utilisation : pour obtenir des notes individuelles, choisir une « Question du jeu d’évaluation », puis relancer « Comparer les quatre méthodes ». Une reformulation peut être reliée à la référence sélectionnée via la confirmation explicite existante ; elle n’est jamais associée silencieusement. Aucun travail restant pour ce correctif, aucun push effectué.

## Correctif de fond — références perdues entre comparaisons (9 novembre 2026)

Le correctif visuel précédent ne suffisait pas. Diagnostic réel : la question existante 85fa71a1-071f-47e7-8df1-542d418d14b2 (« À quelle date le recueil est-il mis à jour ? ») était marquée validée mais ses offsets ne portaient aucun document_id. Une sélection explicite renvoyait alors quatre métriques nulles. Après contrôle de la page PDF 1 et de ses offsets [406,435[, ajout du seul document_id manquant ; texte et statut de validation conservés. Sauvegarde avant/après : experiments/comparison-reference-repair.json.

Autre cause : une formulation déjà explicitement associée à une question de référence perdait cette association lors d’un nouvel appel sans reference_question_id. Le backend réutilise maintenant une association exacte précédemment confirmée et effectivement évaluée, si la question source est toujours validée et liée au corpus actif. Les associations non confirmées, contradictoires, appartenant à une autre formulation ou à un autre document ne deviennent pas une vérité terrain. Une référence explicitement sélectionnée mais incompatible produit une erreur claire. Les doublons incomplets ne masquent plus une référence exacte complète. Aucune similarité approximative n’attribue une note.

Validation : PYTHONPATH=backend OMP_NUM_THREADS=2 .venv/bin/pytest backend/tests/test_comparison_grounding.py backend/tests/test_hybrid.py -q → 45 réussis ; Ruff/formatage conformes. Image backend reconstruite via le profil offline, seul backend remplacé après confirmation d’absence de jobs actifs. Chromium réel : question date répétée deux fois ; formulation libre BAM déjà confirmée répétée, modes Baseline/Contextualized, rechargement navigateur ; les quatre notes/rangs correspondent à l’API. Deux questions concaténées restent sans note inventée. Zéro exception JavaScript ; aucun appel Gemini. Les comparaisons synthétiques du contrôle sont nettoyées. Preuve : experiments/comparison-reference-browser.json ; capture comparison-reference-repeat.png. Les six index (28 106 vecteurs) et les hashes des trois benchmarks historiques sont inchangés ; hash du module backend déployé vérifié.

Les anciens rapports sont conservés avec leur résultat historique ; relancer la comparaison pour obtenir le résultat corrigé. Aucune réindexation, expérience, modification de formule, modification de prompts ou publication GitHub. Aucun travail restant pour ce correctif.

## Clôture phase 2 — 23 novembre 2026

FONCTIONNEL AVEC LIMITATIONS : 188 tests backend (47 nouveaux), 5 frontend, typecheck/lint/build réussis ; Chromium logiciel 8 groupes et évaluation réelle partielle 4 groupes, zéro exception JavaScript. Reprise PostgreSQL/RQ après échec simulé : trois appels réussis réutilisés, deux versions, huit contrôles, deadline non prolongée. Régression des quatre méthodes et PDF réussie. Les derniers diagnostics distinguent clé absente, retrieval indisponible et Google 503.

20 scénarios et 62 passages PDF préparés ; expérience réelle cee28ef7-77e3-45ae-ac4e-daa1a97fd7f5 bloquée au premier essai par Google 503 : 1 configuration tentée, 0 réponse, 0 note, 39 NOT_RUN, aucune paire complète. Aucun retry ni gain scientifique inventé. Résultats et PDF partiels dans experiments/multiagent/. Projet Free confirmé ; aucune facturation activée.

Six collections (28 106 vecteurs), anciens benchmarks et sources déployées contrôlés : inchangés/conformes. Logs et analyses persistants après redémarrage ; données QA synthétiques nettoyées. Rapport complet docs/MULTIAGENT_FINAL_REPORT.md, checklist docs/MULTIAGENT_ACCEPTANCE.md, manifeste experiments/multiagent/final-verification.json.

Reprise précise : aucune fonctionnalité logicielle prioritaire en attente. Débloquer le fournisseur, vérifier une première réponse structurée réelle puis reprendre les configurations NOT_RUN via l’interface ; ne pas rejouer les résultats réussis. Les essais en échec restent conservés et nécessitent une nouvelle expérience si on veut les retester. Ne pas réindexer, recalculer les embeddings ou relancer les benchmarks historiques. Aucun push autorisé/effectué.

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
