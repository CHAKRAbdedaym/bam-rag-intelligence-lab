# Vérification courante — 8 novembre 2026

**APPLICATION PARTIELLEMENT VALIDÉE.** Ce relevé remplace les états historiques conservés plus bas. Les six index complets et les benchmarks correspondants ne sont pas encore tous validés.

## État et preuves actuelles

- Redémarrage réel de l’hôte constaté ; conteneurs absents, images et volumes conservés. Six services rétablis sans effacement, Redis AOF actif, migrations 001 (head). Dix contrôles réels d’intégration réussis dans integration-recovery-20261108.log.
- Même job 8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64 repris après vérification de son abandon et absence de worker ; reprise 6. Contrôleur PID dans pipeline-controller.pid, journal pipeline-recovery-20261108.log. Aucun doublon lancé.
- PDF original de 1268 pages, extraction brute complète, onze parties et 3871 articles détectés heuristiquement.
- Fixes complets : 4565 chunks par mode ; récursifs complets : 4635 par mode. Audit renforcé des 18400 chunks : offsets, reconstruction, couverture complète des caractères alphanumériques, parents persistés, absence de cycles, références/articles/contexte, dimensions 768 et Cosine ; provenance-audit-recovery.json.
- Les 13454 embeddings distincts de phrases sémantiques sont en cache ; segmentation de 4853 chunks. Baseline complet, audité et interrogé (semantic-baseline-audit.json, source page 21 au rang 2) ; contextualized en indexation. Lire RQ et Qdrant, pas seulement les compteurs historiques. Cohorte publiée encore limitée à 30 pages tant que les six configurations complètes manquent.
- Dataset courant : 65 questions positives distinctes, 67 références, onze parties, zéro paire proche au seuil 0,85 ; dataset-audit.json. Deux questions multipassages, deux défis non validés séparés ; aucune revue humaine indépendante.
- Dernière suite backend : **70 tests réussis en 9,76 s** (pytest.log). Ruff et formatage de 19 fichiers conformes. Les tests scientifiques de livraison emploient des fixtures explicitement identifiées dans un dossier temporaire, jamais annoncées comme résultats réels.
- Neuf scripts Chromium réussis le 8 novembre 13:38–13:40 UTC ; browser-suite.json. Choix des méthodes/modes, archives, neuf parcours, responsive et erreurs testés.
- Retest après correction des rapports : dix contrôles navigateur réussis, browser-reporting-print-final.log. PDF téléchargé réel : 18 pages, toutes les métriques et sections présentes, pdf-export-current-verification.json. Le défaut de colonnes PDF tronquées a été corrigé par des tableaux séparés par mode ; aperçu inspecté.
- Rapports enrichis : classements descriptifs par métrique/mode avec égalités, ventilation par type, effets hiérarchiques sans fausses valeurs historiques. Génération de SCIENTIFIC_RESULTS.md et rapports complets branchée au contrôleur après les benchmarks réels ; ne pas confondre code testé et expériences encore en attente.
- Secret absent des 278 fichiers inspectés à ce contrôle ; permissions 600, aucun appel Gemini réel. Plan gratuit/quota non vérifiables depuis les accès disponibles ; aucune dépense engagée.

## Validation encore ouverte

Finir et auditer les deux configurations sémantiques complètes, exécuter A/B/C/D sur le dataset figé et les six collections, contrôler les rapports puis rejouer le parcours global sur cette cohorte. Le worker reste préservé pendant ce travail. Après sa fin, aligner son image sur le code courant avant de valider les benchmarks lancés par l’interface. La génération Gemini réelle reste bloquée tant que la gratuité n’est pas établie ; les mocks n’y suppléent pas.

## Historique des vérifications précédentes

Les notes ci-dessous sont conservées pour traçabilité. Leurs compteurs, travaux restants et états d’infrastructure ne décrivent pas nécessairement le runtime actuel ; le relevé courant ci-dessus prévaut.

# Vérification courante — 7 novembre 2026

**État : projet fonctionnel sur un sous-ensemble, avec limitations ; développement et indexation complète en cours. Aucune validation globale.** Les fichiers cités ci-dessous sont dans `experiments/`, sauf indication contraire.

## Infrastructure et données

Les six services Docker ont été construits et démarrés réellement : frontend, backend, PostgreSQL, Qdrant, Redis et worker RQ. Les six contrôles de santé passent. Le worker a exécuté un job avec accès PostgreSQL/Qdrant (`docker-services.json`, job `f704d270-b3e6-44b9-91f4-8ffe116f7bf9` et journaux worker). `http://127.0.0.1:3000`, `/api/v1/health`, `/api/v1/readiness` et `/docs` ont été ouverts. Les migrations Alembic ont été exécutées. La construction hors réseau utilise les 97 wheels publiques disponibles et les dépendances Node locales ; ce profil a été exécuté, pas seulement écrit.

Le PDF fourni est présent : **1268 pages**, 12 862 071 octets, édition fin 2023. Extraction complète persistée : **4 477 751 caractères**, **18 pages sans texte**. Les octets servis par le backend Docker ont été comparés au fichier original. La hiérarchie v3 détecte 11 parties et 3871 articles ; elle reste heuristique. La source « objectif principal » est bien l’article 6 de la loi **40-17**, page PDF 21 ; correction vérifiée dans `real-retrieval-v3.json` et `hierarchy-v3-audit.json`.

## RAG réellement vérifié

`verification-30-pages.json` prouve six collections cohérentes sur **30 pages** :

| Méthode | Original | Enrichi |
|---|---:|---:|
| Fixe | 74 | 74 |
| Récursif | 78 | 78 |
| Sémantique | 84 | 84 |

Embeddings réels : **intfloat/multilingual-e5-base**, dimension 768, révision `d128750597153bb5987e10b1c3493a34e5a4502a`, CPU, requêtes et passages préparés selon E5. Politique de fenêtres `window-mean-v1`, normalisation, cache persistant. Les textes juridiques originaux et les contextes déterministes restent séparés. Les chunks multipages se reconstruisent par concaténation de leurs plages source exactes.

L’indexation des 1268 pages est **en cours**, job `8cfdf7cc-db1d-4cb3-b85e-d4c475f3aa64`. Le fixe original complet contient déjà 4565 chunks. Lire le statut RQ réel et `pipeline-state.json` pour les étapes suivantes ; ce document ne prétend pas que les six configurations complètes sont disponibles. Le choix des index actifs conserve une cohorte complète de six, sans mélange silencieux des périmètres.

## Expériences effectuées

- 50 questions avec ancres source relues par l’agent, **aucune annotation humaine ou experte revendiquée** (`reviewed-questions.json`). Répartition concentrée sur quelques pages ; cas ambigus, multipassages et sans réponse insuffisants.
- A/B/C sur 30 pages : **12 questions, 72 mesures** réellement calculées. Benchmark original `5d3fa1f7-c8aa-4374-8909-f2e5271efab0`.
- D hiérarchique : **12 questions, 72 mesures**, delta moyen de couverture **0** sur cet échantillon ; benchmark `736020bb-baf7-4fbd-85d1-45ddce8e7fbd`.
- Correction des métriques vers source-coverage-v3 à partir des hits persistés, sans nouveau retrieval : benchmarks dérivés `a456f5fc-6043-4c8d-a1a6-3d1900462055` et `fd45e85a-0b14-4994-8625-ca84c6a1e637`, `metrics-v3-recalculation.json`. La précision standard et la précision non redondante sont désormais distinctes.
- Rapports CSV/JSON/HTML réels, synthèse descriptive et bootstrap apparié. **Résultat non concluant pour désigner une meilleure méthode sur le corpus entier.**

## Tests et parcours

| Commande ou script | Résultat et portée |
|---|---|
| `PYTHONPATH=backend .venv/bin/python -m pytest backend/tests -q` | 46 tests réussis en 14,00 s ; pytest.log |
| `.venv/bin/ruff check backend` | ruff.log |
| `cd frontend && npm run typecheck` | TypeScript strict, skipLibCheck=false ; typecheck.log |
| Construction Docker frontend | docker-responsive-build.log ; graphiques/historique contrôlés ; grille corrigée dans docker-review-accessibility-build.log puis testée dans le navigateur |
| `.venv/bin/python scripts/integration.py` | 10 contrôles PostgreSQL/Qdrant/Redis/conversations/PDF ; integration.json |
| `.venv/bin/python scripts/check_chat_with_mock.py` | retrieval et PostgreSQL réels, génération explicitement simulée ; aucune preuve d’appel Gemini |
| `.venv/bin/python scripts/browser_rag_check.py` | 9 contrôles réels : trois méthodes, sources PDF, comparaison 15 sources, 72 lignes, rapport HTML, responsive 768/390 ; aucune erreur JavaScript |
| `.venv/bin/python scripts/browser_pdf_check.py` | PDF.js réel page 21, texte Rabat, recherche ; browser-pdf-check.json |
| `.venv/bin/python scripts/browser_microscope_check.py` | 21 chunks des trois méthodes, offsets exacts, focus/Escape, thème sombre ; browser-microscope-check.json |

Les captures `comparison-real-desktop.png`, `evaluation-real-desktop.png`, `explorer-pdf.png` et `microscope-dark.png` documentent les parcours réellement ouverts dans Chromium. Elles ne prouvent pas une validation exhaustive de toute l’application. L’historique a été vérifié avec réponse synthétique et sources réelles : browser-history-check.json. Six erreurs injectées ont été contrôlées sans appel IA : browser-errors-check.json. La grille de jugement a également passé le parcours navigateur : snapshot enregistré dans PostgreSQL, auteur et cinq notes ; fixture synthétique explicitement identifiée puis supprimée. Capture answer-review-real-sources.png.

## Incidents corrigés

- Types Next.js dev/production séparés et Node 22 ; module PDF.js minifié pour Webpack.
- Faux titres légaux dans le corps, parenté Dahir/loi et notes en exposant ; anciens index conservés comme superseded.
- Reprise d’un job RQ abandonné après interruption, sans duplication d’un worker vivant.
- Chemin DATA_DIR corrigé dans Docker.
- Cache NPY réellement vide : quarantaine et recalcul, validation des vecteurs, fsync avant renommage atomique.
- Débordements mobile des tables, sélecteurs, légendes et longs textes ; retest Chromium réussi.
- Vérification des index désormais sur une cohorte cohérente avec collection explicitement figée, et contrôle optionnel du nombre de pages attendu.

## Gemini et limites restantes

Secret conservé côté serveur dans `.env.local` ignoré, mode 600. Authentification et disponibilité du modèle vérifiées par liste des modèles. Modèle configuré : **gemini-2.5-flash**. **Aucune génération réelle testée** ; pas de dépense engagée. Les tests simulés couvrent les instructions, erreurs et citations sans les présenter comme preuve du service réel.

Restent notamment : six index complets et benchmark correspondant, nettoyage juridique traçable plus complet, diversification et annotation indépendante des références, évaluation générative, sélections microscope hors page, coût de stockage mesuré par configuration, persistance Redis après recréation, concurrence conversationnelle et audit final exhaustif. La checklist détaille chaque périmètre. Aucune conclusion scientifique générale ni validation complète du projet ne doit être déduite de ce rapport intermédiaire.

## Audit complémentaire de traçabilité

`provenance-audit-30-pages.json` : **472 chunks** parcourus réellement dans Qdrant, tous les offsets reconstruits et **zéro caractère alphanumérique source omis** pour chacune des six collections. Le script distingue reconstruction des chunks et couverture du texte : deux propriétés différentes. Les octets de payload JSON et le volume logique float32 sont enregistrés, sans prétendre mesurer le coût disque.

`provenance-audit-full-fixed.json` : **9130 chunks** contrôlés dans les deux collections fixes complètes. L’artefact a été régénéré avec le contrôle de couverture : zéro caractère alphanumérique extrait omis dans chacune des deux collections fixes complètes. Les quatre autres collections complètes restent à finir.

## Suivi des jobs

GET /api/v1/jobs a été interrogé réellement (`jobs-real-api.json`). Le navigateur retrouve le job actif après rechargement et à 390 pixels (`browser-jobs-check.json`), sans aucune soumission de travail. Le modèle Gemini configuré est visible dans les paramètres. Les états seulement archivés dans PostgreSQL ne sont pas présentés comme preuve d’un worker actif.

## Dernière régression réelle après redémarrage

`browser-suite.json` : **sept scripts réussis**, génération Gemini réelle false. Navigation ; trois recherches et comparaison ; graphiques et rapport ; PDF ; microscope ; historique/grille ; jobs ; sept erreurs injectées. Aucun échec dans cette dernière suite. `browser-errors-check.json` inclut maintenant la connexion de chat refusée et son message français. Les fichiers suite-browser_*.log conservent les sorties exactes. L’indexation complète est toujours en cours : aucune réussite globale des six collections complètes n’est déduite de ces tests.

Après le redémarrage de l’environnement, un AbandonedJobError RQ a été diagnostiqué et le même job a été repris (resume_count 4). Redis dispose d’un volume Docker anonyme réel ; AOF activé à chaud et écriture déclarée OK. Volume nommé/commande de démarrage durable et test après recréation restent à finaliser ; ne pas effacer le volume existant.

## Finalisations supplémentaires du 7 novembre

- Le microscope page/plage/article est vérifié dans Chromium, y compris reconstruction exacte d’un article multipage (`browser-microscope-check.json`).
- Le rapport PDF réel de 23 pages est généré à partir des 72 mesures stockées, puis téléchargé depuis l’interface (`pdf-export-verification.json`, `browser-rag-check.json`, dix contrôles). Première page inspectée visuellement : report-pdf-first-page.png.
- Redis a été migré à froid vers le volume explicite bam-rag-redis ; le volume anonyme original reste conservé. Après recréation réelle, le job est toujours présent et AOF actif avec écriture OK (`redis-migration.json`).
- 52 tests backend réussis après ajout de la vue de lecture et des tests de provenance de normalisation. La vue de lecture intégrée attend son contrôle navigateur après le build courant ; cette preuve ne doit pas être déduite des tests unitaires.

Vue de lecture API + Chromium validée : browser-reading-view-check.json, page 21, 2194 caractères mappés vers le texte original, aucune erreur JavaScript. Déploiement frontend/backend construit et exécuté ; nettoyage conservateur séparé des index existants. Le texte brut reste intact. 52 tests backend réussis, Ruff et formatage Python réussis.

## Mission finale en cours — inspection réelle et extension scientifique

Le 7 novembre vers 21:07 UTC : worker et contrôleur actifs, quatre collections complètes prêtes (fixe 4565 par mode, récursif 4635 par mode), sémantique en préparation. Aucun nouveau job soumis. Cohorte active encore limitée à 30 pages. Audit complet des quatre collections lancé dans provenance-audit-full-four.log ; ne pas confondre son lancement avec sa réussite.

53 tests backend réussis après ajout de la couverture source continue par union des intervalles, protection contre la correspondance d’un document différent, et mesures de latence/contextes d’expansion pour les prochains benchmarks. Les anciens benchmarks ne sont pas réécrits.

Le dataset est étendu par 13 questions sourcées sur des parties auparavant absentes et deux questions multipassages. Deux défis hors périmètre/ambigus sont explicitement proposés non validés. Aucun statut d’annotation humaine indépendante n’est attribué. Artefacts reviewed-diversity-v2.json et multipassage-and-challenges.json ; les benchmarks complets devront figer le nouvel ensemble réellement présent dans PostgreSQL.

Audit des quatre collections complètes réussi : 18400 chunks, zéro caractère alphanumérique extrait omis ; provenance-audit-full-four.json. Fixe baseline/contextualized : 4565 chacun ; récursif baseline/contextualized : 4635 chacun. Sémantique complet encore en préparation et benchmark complet non exécuté.

Gemini revérifié à cette reprise : authentification acceptée et modèle accessible ; génération non testée, gratuité du projet non vérifiable avec la seule clé disponible. Les conditions du projet doivent être établies via le compte AI Studio avant d’autoriser un test sans frais. Aucun appel payant, aucun changement de facturation.

Derniers tests backend : **55 réussis en 45,43 s** ; Ruff et formatage de 17 fichiers réussis. Verrou par conversation testé, intégration de chat avec retrieval/PostgreSQL/Redis réels réussie sous génération simulée (chat-lock-integration.log).

La nouvelle régression navigateur comprend huit scripts et doit être évaluée sur son horodatage courant, pas sur les anciens sept scripts. Déploiements ciblés backend/frontend effectués après builds ; le worker n’a pas été recréé. Les deux index sémantiques complets et les benchmarks complets restent non validés à ce checkpoint.

**Régression courante : non entièrement réussie.** Après succès navigation/RAG/PDF, le microscope a dépassé 120 secondes à froid sous charge. Échec enregistré dans browser-suite.json. Correction du chargement du tokenizer en cours ; retest requis. La sélection explicite de benchmarks historiques est également en cours de build et validation. Aucun sign-off global n’est annoncé.

Retests ciblés après le timeout : microscope page/plage/article réussi (browser-microscope-cold-retest.log) ; sélection historique d’expérience réussie (browser-benchmark-history-check.json, 72 lignes et bon identifiant d’export). Migrations : 001 (head), alembic-current-final.log. Le correctif de performance reste soumis à la régression globale de la version finale ; l’échec antérieur est conservé.

Registre RQ : perte partielle d’enregistrement détectée avec processus de calcul et heartbeat du job toujours vivants. Réparation ciblée documentée dans worker-registration-repair.json, sans relance du job ni du worker ; readiness opérationnelle ensuite. Ne pas assimiler un registre vide à l’absence d’un calcul vivant. Le script de reprise diffère également la relance si un heartbeat récent est observé.

Extension des choix de benchmark : 58 tests backend réussis (15,21 s) et build Docker réussi. Les six configurations restent le défaut ; un sous-ensemble non vide peut être choisi et son snapshot est testé. Déploiement et contrôle navigateur ciblé dans docker-benchmark-selection-start.log / browser-benchmark-selection.log ; ne pas annoncer ce contrôle terminé avant son résultat.
