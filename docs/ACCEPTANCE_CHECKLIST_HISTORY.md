# Audit d’acceptation — 8 novembre 2026

États : **VALIDÉ**, **IMPLÉMENTÉ NON TESTÉ**, **PARTIEL**, **BLOQUÉ**, **NON COMMENCÉ**. VALIDÉ désigne uniquement le périmètre indiqué et sa preuve. L’application entière n’est pas déclarée terminée.

| Exigence | État | Périmètre et preuve dans experiments/ |
|---|---|---|
| Préserver le document fourni | VALIDÉ | PDF original conservé, 1268 pages, édition fin 2023 |
| Extraction complète page/blocs/positions/texte brut | VALIDÉ | pages.json et manifest.json dans data/processed ; 18 pages sans texte |
| Nettoyage traçable des césures/en-têtes/tableaux | PARTIEL | vue de lecture testée (2194 caractères source), tirets discrétionnaires/espaces normalisés ; marges signalées ; césures ambiguës/tableaux conservés ; index originaux explicites |
| Vue de lecture avec provenance | VALIDÉ | browser-reading-view-check.json : API et Chromium, texte brut préservé et correspondance exacte |
| Passages traversant plusieurs pages | VALIDÉ | tests multipages et reconstruction par source_offsets |
| Détection des parties/textes/articles | PARTIEL | hierarchy-v3-audit.json ; 11 parties, 3871 articles ; heuristique sans revue exhaustive |
| IDs légaux et articles non ambigus | VALIDÉ | tests de parenté, loi 40-17/article 6, notes en exposant ; recherche réelle page 21 |
| Métadonnées hiérarchiques/contextuelles | VALIDÉ | contrôles index et microscope sur 30 pages ; champs inconnus nuls |
| ContextEnricher déterministe/original préservé | VALIDÉ | tests d’immuabilité et six index réels |
| Fixed tokens et overlap configurables | VALIDÉ | tests + 74 chunks sur 30 pages par mode |
| Recursive paragraphes/phrases/tokens | VALIDÉ | tests + 78 chunks sur 30 pages par mode |
| Semantic embeddings/ruptures/min/max/fenêtre | VALIDÉ | tests + 84 chunks sur 30 pages par mode ; paramètres API |
| Modèle E5 local/requêtes/passages/normalisation | VALIDÉ | modèle réel 768 dimensions, révision figée ; recherche et indexation réelles |
| Cache embeddings et reprise sur corruption | VALIDÉ | cache NPY vide réellement rencontré, quarantaine/recalcul ; tests dédiés |
| Collections versionnées et six modes isolés | VALIDÉ | verification-30-pages.json ; modèle/configuration/version enregistrés |
| Indexation idempotente et progression RQ | VALIDÉ | reprise réelle ; index fini vérifié et conservé, IDs stables |
| Indexation complète six configurations | PARTIEL | même job repris après arrêt, reprise 6 ; fixes 4565 et récursifs 4635 par mode, quatre collections auditées ; sémantique non finalisé |
| Recherche vectorielle Top-K/score/filtres | VALIDÉ | integration.json, verification-30-pages.json, navigateur trois assistants |
| Parents/voisins et mode hiérarchique distinct | VALIDÉ | expérience D réelle, résultats persistés ; corpus limité à 30 pages |
| PostgreSQL/Qdrant/Redis/worker | VALIDÉ | six conteneurs sains et job worker_health réellement exécuté |
| Backend/frontend Docker et connexions | VALIDÉ | Dockerfiles hors réseau construits ; API/readiness et interface HTTP 200 |
| Compose/migrations/healthchecks | VALIDÉ | configuration contrôlée ; Alembic exécuté ; dépendances réellement interrogées |
| Persistance | VALIDÉ | PostgreSQL/Qdrant/data persistants ; Redis volume explicite bam-rag-redis, AOF au démarrage, job conservé après recréation réelle (redis-migration.json) |
| Redémarrage automatique des conteneurs | IMPLÉMENTÉ NON TESTÉ | unless-stopped appliqué aux six conteneurs ; panne/reboot non provoqué pendant l’indexation |
| Dashboard statistiques réelles | VALIDÉ | statut API et parcours navigateur ; aucun indicateur fictif |
| Interface française/navigation/mobile | VALIDÉ | browser-check.json et browser-rag-check.json, largeurs 1440/768/390 |
| Clair/sombre/sidebar/dialogue clavier | VALIDÉ | browser-microscope-check.json ; pas d’audit WCAG exhaustif |
| Trois assistants séparés | VALIDÉ | retrieval réel et parcours des trois pages |
| Conversations PostgreSQL CRUD | VALIDÉ | integration.json ; génération simulée explicitement dans chat-integration-mocked-generation.json |
| Réouverture visuelle avec rôles/sources | VALIDÉ | browser-history-check.json : rôles, citations page 21 après rechargement, isolation et suppression ; génération synthétique identifiée |
| Contexte conversationnel | PARTIEL | deux dernières questions utilisateur concaténées ; pas de reformulation linguistique autonome |
| SDK Gemini/streaming/retries/timeout | PARTIEL | SDK officiel et tests simulés ; authentification/liste modèles réelles ; génération réelle non vérifiée |
| Citations récupérées et contrôle de support | PARTIEL | IDs vérifiés et alertes numériques ; aucune preuve sémantique générale de fidélité |
| Comparaison même question/trois index | VALIDÉ | browser-rag-check.json : 15 sources ; configuration enregistrée, contrôle de compatibilité |
| Réponses Gemini côte à côte | IMPLÉMENTÉ NON TESTÉ | aucun appel génératif réel ; erreurs et mocks séparés |
| Analyse sources communes/exclusives | VALIDÉ | pages et intersections exactes de caractères source ; test unitaire et navigateur ; pas d’équivalence juridique exhaustive |
| PDF.js/pages/recherche/texte | VALIDÉ | browser-pdf-check.json ; page 21 et texte Rabat ; aucun surlignage précis simulé |
| Navigation documentaire hiérarchique | PARTIEL | arborescence disponible ; qualité dépend de la détection heuristique |
| Microscope exact trois algorithmes | VALIDÉ | browser-microscope-check.json : 21 chunks, offsets exacts page 21 |
| Sélection microscope section/article/plage | VALIDÉ | browser-microscope-check.json : plage exacte 200–800 et article multipage reconstruits ; limite 51 pages explicite |
| Dataset diversifié et sourcé | VALIDÉ | dataset-audit.json : 65 questions distinctes, 67 références, onze parties ; revue agent seulement, distribution inégale |
| Validation/correction des références | VALIDÉ | API offsets et interface ; statut explicitement déclaré |
| Questions multipassages/ambiguës/sans réponse | PARTIEL | deux questions multipassages sourcées et deux défis non validés ; défis exclus des métriques positives |
| Precision/Recall/MRR/nDCG/Hit Rate | VALIDÉ | tests cas chiffrés ; version 3 source-coverage, précision non redondante séparée |
| Latences/temps/index/tokens | VALIDÉ | valeurs réellement persistées dans index et benchmarks |
| Graphiques latences/distribution/volume | VALIDÉ | browser-rag-check.json : 9 contrôles, trois graphiques et tableau des six index |
| Coût de stockage par configuration | PARTIEL | volumes logiques JSON/vecteurs mesurés dans provenance-audit-30-pages.json ; occupation disque Qdrant non mesurée |
| Expériences A/B/C reproductibles | VALIDÉ | 12 questions × 6 configurations = 72 mesures réelles ; versions figées |
| Expérience D | VALIDÉ | 72 mesures réelles ; delta de couverture moyen 0 ; généralisation non établie |
| Benchmark complet 1268 pages | PARTIEL | attend six collections complètes, contrôleur préparé |
| Évaluation générative distincte | PARTIEL | grille déclarative testée, mais aucune réponse Gemini réelle évaluée |
| Grille de jugement avec sources et auteur | VALIDÉ | browser-history-check.json : enregistrement PostgreSQL réel et snapshot de sources réelles ; réponse/notes synthétiques supprimées après test |
| Synthèse/intervalles bootstrap/limites | VALIDÉ | 2000 tirages appariés, graine 42 ; résultat global non concluant |
| Exports JSON/CSV/HTML imprimable | VALIDÉ | exports réels et rapport ouvert dans le navigateur |
| PDF de rapport généré serveur | VALIDÉ | rapport réel de 23 pages, 72 mesures ; téléchargement Chromium vérifié dans browser-rag-check.json (10 contrôles) |
| OpenAPI/validation/limites payload | VALIDÉ | tests backend ; limite 256 Kio et erreurs françaises |
| Secrets/injection documentaire/ports locaux | VALIDÉ | secret serveur ignoré, tests prompt, écoute loopback ; aucune exposition publique |
| Authentification publique | NON COMMENCÉ | mode mono-utilisateur local explicite, aucun déploiement public autorisé |
| Transactions et contrôle traitements coûteux | VALIDÉ | transactions SQL, garde indexation et verrou Redis par conversation pendant le streaming ; tests API et intégration réelle à génération simulée |
| Tests backend | VALIDÉ | 70 tests réussis en 9,76 s : métriques, verrous, tokenizer, sélections de benchmark et rapports ; pytest.log |
| Tests frontend/E2E/intégration | VALIDÉ | navigateur Chromium réel ; neuf scripts réussis le 8 novembre 13:38–13:40 UTC, dont dix contrôles RAG et sept erreurs injectées ; périmètre précis dans JSON |
| Build/TypeScript strict/Ruff | VALIDÉ | builds Docker après ajouts, TypeScript strict, Ruff et formatage Python vérifiés |
| Documentation complète et actualisée | PARTIEL | audit en cours, limites explicites |
| Second audit indépendant et dernier parcours | PARTIEL | contrôles répétés après corrections ; validation globale non acquise |

## Historique du précédent audit — 7 novembre vers 21:17 UTC

Les états de ce tableau sont historiques ; le tableau principal et le complément courant ci-dessous prévalent.

| Priorité | État | Preuve actuelle |
|---|---|---|
| Six index complets | PARTIEL | quatre audités, sémantique complet en calcul |
| Quatre index complets fixes/récursifs | VALIDÉ | provenance-audit-full-four.json : 18400 chunks, zéro caractère alphanumérique extrait omis |
| Dataset lié au document | VALIDÉ | dataset-audit.json : 65 questions, 67 références ; onze parties couvertes ; 0 paire avec similarité textuelle ≥0,85 ; ancien record non lié exclu |
| Annotation humaine indépendante | BLOQUÉ | aucune revue humaine disponible ; statut agent-review conservé |
| Défis sans réponse/ambigus | PARTIEL | deux exemples non validés, exclus du benchmark positif |
| Gemini gratuit réel | BLOQUÉ | clé acceptée/modèle disponible ; plan gratuit/quota du projet non vérifiable avec les accès actuels ; aucune génération facturable tentée |
| Métriques de couverture et D | VALIDÉ | 55 tests réussis ; nouveaux champs de temps/tokens pour prochains benchmarks ; anciennes expériences conservées |
| Analyse des passages communs/exclusifs | PARTIEL | test unitaire réussi, déploiement frontend/browser en cours |
| Verrou de conversation | PARTIEL | test unitaire réussi, intégration réelle Redis/PostgreSQL avec génération simulée en cours |
| Dernière régression globale | PARTIEL | huit scripts préparés ; à relancer après builds courants |

| Historique explicite des benchmarks | VALIDÉ | browser-benchmark-history-check.json : 72 mesures de l’archive choisie et identifiant d’export correct |
| Parité du tokenizer léger | VALIDÉ | tokenizer-parity.log : mêmes IDs/offsets que AutoTokenizer de la révision figée sur quatre passages ; aucune modification de corpus |
| Retest du microscope après timeout | VALIDÉ | browser-microscope-cold-retest.log ; régression globale finale encore en cours |

## Contrôle courant du 8 novembre 2026

| Point | État | Preuve |
|---|---|---|
| Reprise après interruption réelle | VALIDÉ | hôte redémarré, conteneurs absents, volumes conservés ; job failed sans worker ni file active ; même ID repris, resume_count 6, aucun doublon |
| Six services sains après restauration | VALIDÉ | compose ps, readiness et integration-recovery-20261108.log : 10 contrôles réels |
| Choix méthodes/modes de benchmark | VALIDÉ | browser-benchmark-history-check.json : method_and_mode_choices_verified=true ; refus des choix vides et snapshot testé |
| Suivi conversationnel et isolation | VALIDÉ | chat-integration-mocked-generation.json : quatre messages, anciennes réponses exclues de la requête, assistant incompatible refusé ; génération simulée |
| Rapports par type et scores observés | VALIDÉ | reporting-final-test.log : égalités, séparation des modes, latence minimale, absence de mesures historiques non inventées ; pas de vainqueur général automatique |
| Six index complets et A/B/C/D complets | PARTIEL | quatre index complets préservés ; calcul sémantique repris ; aucune nouvelle expérience complète revendiquée |
| Gemini réel et annotation indépendante | BLOQUÉ | gratuité/quota non prouvés par les accès disponibles ; aucune revue humaine disponible |

| Audit des parents/contexte et vecteurs complets | VALIDÉ | provenance-audit-recovery.json : 18400 chunks et configuration Qdrant réelle ; tests de rejets parents/articles/contexte invalides |
| Toutes métriques lisibles en PDF | VALIDÉ | pdf-export-current-verification.json : 18 pages, aucun intitulé de métrique coupé ; tests PDF et téléchargement navigateur réels |
| Livraison automatique des conclusions complètes | IMPLÉMENTÉ NON TESTÉ | code et fixtures temporaires testés ; génération sur les données complètes attend la fin du job |

| Sémantique original complet | VALIDÉ | semantic-baseline-audit.json : 4853 chunks, audit exhaustif métadonnées/provenance et recherche réelle ; article attendu au rang 2 |
