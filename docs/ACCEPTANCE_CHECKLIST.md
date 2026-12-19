# Audit d’acceptation final — 8 novembre 2026

**APPLICATION FONCTIONNELLE AVEC LIMITATIONS.** VALIDÉ signifie uniquement le périmètre vérifié ci-dessous. Les états historiques sont conservés dans ACCEPTANCE_CHECKLIST_HISTORY.md. Aucun état ne certifie la justesse juridique de toutes les interprétations ou une annotation humaine indépendante.

| Exigence | État | Preuve dans experiments/ ou périmètre |
|---|---|---|
| PDF original, 1268 pages, édition fin 2023 | VALIDÉ | fichier conservé ; extraction-audit.json |
| Extraction complète texte/blocs/pages | VALIDÉ | pages.json, 18 pages sans texte, correspondance source |
| Nettoyage conservateur et mapping de lecture | VALIDÉ | browser-reading-view-check.json ; texte brut conservé, césures ambiguës/tableaux non réécrits |
| Hiérarchie détectée et persistée | VALIDÉ | onze parties, 3871 articles ; module heuristique et confiance déclarée |
| Parents, articles et références cohérents | VALIDÉ | provenance-audit-1268-pages.json, 28106 chunks ; chaînes persistées sans cycle |
| Métadonnées inconnues nulles | VALIDÉ | tests de hiérarchie et contexte ; aucun niveau manquant inventé |
| Passages et articles multipages | VALIDÉ | tests de reconstruction et microscope article multipage |
| ContextEnricher local et original préservé | VALIDÉ | contexte déterministe exact vérifié dans les six index |
| Fixed-size réel | VALIDÉ | 4565 chunks complets par mode, tokens/overlap/configuration |
| Recursive réel | VALIDÉ | 4635 chunks complets par mode, séparateurs hiérarchisés |
| Semantic réel | VALIDÉ | 4853 chunks complets par mode, embeddings de phrases et ruptures |
| Six configurations complètes | VALIDÉ | verification-1268-pages.json ; aucune collection partielle publiée comme complète |
| Provenance exhaustive et couverture | VALIDÉ | 28106 chunks, zéro caractère alphanumérique extrait omis par collection |
| Embeddings E5 et vecteurs compatibles | VALIDÉ | modèle/révision figés, 768 dimensions, Cosine, politiques versionnées |
| Cache persistant/idempotence/reprise | VALIDÉ | même job terminé, reprise 6, caches réutilisés ; corruption et doublons testés |
| Six index queryables/cohorte compatible | VALIDÉ | verification-1268-pages.json et parcours navigateur complets |
| Retrieval vectoriel/filtres/Top-K | VALIDÉ | intégration réelle Qdrant et trois assistants |
| Parents/voisins distincts, budget commun | VALIDÉ | D réel, 390 lignes, budgets revérifiés indépendamment |
| Dashboard et statistiques réelles | VALIDÉ | browser-check.json et browser-rag-check.json |
| Interface française et navigation | VALIDÉ | onze scripts contrôlés, aucune erreur JavaScript non gérée |
| Responsive 768/390, clair/sombre, clavier | VALIDÉ | browser-check, microscope et synthèse ; périmètre de base, pas de certification WCAG |
| Trois assistants et collections distinctes | VALIDÉ | trois recherches réelles sur cohorte complète |
| Conversations CRUD et isolation | VALIDÉ | PostgreSQL, navigateur, suppression/renommage/réouverture |
| Historique, rôles, sources et citations réouvertes | VALIDÉ | browser-history-check.json ; génération synthétique explicitement identifiée |
| Suivi conversationnel | VALIDÉ | quatre messages persistés, dernières questions utilisateur reprises, réponses antérieures exclues des sources |
| Reformulation linguistique avancée | PARTIEL | le contexte est une concaténation des questions précédentes ; aucune capacité avancée revendiquée |
| SDK Gemini, streaming, erreurs, retries | VALIDÉ | 20 tests supplémentaires, flux réel Chromium, erreurs injectées et EOF tronqué contrôlé ; retries 5xx limités |
| Authentification/modèle Gemini | VALIDÉ | gemini-generation-verification.json : génération réelle gemini-3.6-flash ; ancien modèle 2.5 renvoyait 404 malgré models.list |
| Génération Gemini réelle gratuite | VALIDÉ | projet Free confirmé par utilisateur ; Bonjour réel puis RAG réel, aucune facturation activée |
| Réponses françaises et fidélité Gemini réelle | VALIDÉ | une question : stabilité des prix, citation [S3] = loi 40-17/article 6/page 21 ; aucune certification générale revendiquée |
| Citations et alertes de support | VALIDÉ | identifiants effectivement fournis, liens PDF, alertes lexicales ; absence de certification sémantique générale |
| Comparaison trois pipelines | VALIDÉ | même question/configuration, 15 sources, temps et contexte ; mode sans génération opérationnel |
| Sources communes/exclusives par offsets | VALIDÉ | test et navigateur ; ne confond pas page commune et passage commun |
| Réponses Gemini côte à côte réelles | IMPLÉMENTÉ NON TESTÉ | générateur commun réel validé ; trois appels distants de comparaison non exécutés pour limiter le quota gratuit |
| PDF.js, pages, recherche et texte | VALIDÉ | browser-pdf-check.json, PDF original et page 21 |
| Microscope page/plage/section/article | VALIDÉ | offsets exacts, multipage, recalcul explicitement indiqué |
| Dataset diversifié et source-grounded | VALIDÉ | dataset-audit.json : 65 questions, 67 références, onze parties, zéro paire proche au seuil 0,85 |
| Annotation humaine indépendante | BLOQUÉ | aucune revue indépendante disponible ; revue agent clairement déclarée |
| Défis négatifs/ambigus certifiés | PARTIEL | deux exemples non validés ; exclus des métriques positives |
| Correction/validation des références | VALIDÉ | API offsets, interface et import portable avec contrôles |
| Precision/Recall/MRR/nDCG/Hit Rate | VALIDÉ | tests chiffrés et recalcul indépendant des 780 lignes |
| Couverture des passages et caractères | VALIDÉ | intervalles source communs ; pas de pertinence calculée uniquement par IDs de chunks |
| Latences, durée, distributions et volume logique | VALIDÉ | mesures persistées, graphiques et audit ; coût disque physique non revendiqué |
| Expérience A | VALIDÉ | trois méthodes originales, 65 questions, collections complètes |
| Expérience B | VALIDÉ | trois méthodes enrichies, mêmes questions et configurations |
| Expérience C | VALIDÉ | comparaisons appariées des deux modes ; A/B/C partagent 390 mesures |
| Expérience D | VALIDÉ | 390 mesures, couverture/temps/tokens sous budget 2500 |
| Conclusion fondée sur mesures/limites | VALIDÉ | SCIENTIFIC_RESULTS.md ; classements descriptifs, résultat global non concluant |
| Laboratoire, choix, historique, graphiques | VALIDÉ | browser-benchmark-history-check et browser-scientific-summary-check |
| Lancement UI → API → Redis/RQ → SQL → graphiques | VALIDÉ | browser-benchmark-job-check.json : vrai worker, mesure réelle sur index complet, fixture temporaire supprimée |
| Exports CSV/JSON/HTML/PDF | VALIDÉ | rapports complets, téléchargement navigateur et CSV comparé à PostgreSQL |
| Grille d’évaluation générative déclarative | VALIDÉ | cinq notes et snapshot enregistrés ; aucune note humaine certifiée inventée |
| Évaluation réelle de réponses Gemini | PARTIEL | contrôle source manuel de la question réelle réussi ; évaluation indépendante généralisée non réalisée |
| Six services et connexions | VALIDÉ | tous healthy ; dix contrôles d’intégration réels |
| Docker Compose, volumes, Redis AOF | VALIDÉ | restauration réelle sans perte ; redis-migration.json |
| Alembic | VALIDÉ | 001 (head), migrations au démarrage |
| Code réellement déployé | VALIDÉ | deployed-code-final.json, SHA-256 backend et worker identiques aux sources |
| Extraction d’une installation vierge | VALIDÉ | vrais PDF temporaires, cache maître complet et réutilisation ; aucune version indexée existante changée |
| Import du dataset dans Docker | VALIDÉ | dataset-docker-import.log : 67 questions, statuts conservés |
| Installation physique sur un autre PC | IMPLÉMENTÉ NON TESTÉ | guide fourni ; image/profil local et import Docker testés, autre machine indisponible |
| Contrôle de concurrence | VALIDÉ | garde d’indexation, worker séquentiel, verrou de conversation pendant le flux |
| Validation, erreurs, payloads, secrets | VALIDÉ | tests API, erreurs françaises, 256 Kio, scan des sources/bundles et staging |
| Authentification publique | NON COMMENCÉ | hors périmètre local autorisé ; aucune application exposée publiquement |
| Tests backend | VALIDÉ | pytest-gemini-fix.log : 96 réussis, zéro échec final |
| Tests navigateur | VALIDÉ | dix scripts en suite complète + parcours supplémentaire de lancement réel de benchmark ; onze scripts au total |
| Build/TypeScript strict/Ruff/formatage | VALIDÉ | builds Docker, TypeScript strict, cinq tests NDJSON et 22 fichiers Python conformes |
| Second audit indépendant | VALIDÉ | scientific-independent-audit.json : 780 lignes et exports revérifiés, puis dernier parcours worker/UI |
| Documentation française et partage | VALIDÉ | guides, architecture, algorithmes, métadonnées, rapport final et installation ami |
| Push GitHub privé | VALIDÉ | commit source bf28935 identique au SHA distant ; dépôt privé, auteur unique CHAKRAbdedaym ; github-delivery.json |

Complément Gemini : browser-gemini-real-check.json (réel), browser-gemini-stream-check.json (six erreurs injectées, aucun appel fournisseur), frontend-gemini-stream-tests.log (cinq tests). Six index inchangés : gemini-fix-preservation-check.json.

## Mission Hybrid / comparaison / historique — audit ciblé du 8 novembre

| Critère de la mission | État | Preuve |
|---|---|---|
| Trois assistants originaux préservés | VALIDÉ | browser-rag-check.json : recherches réelles, sources PDF et comparaison |
| Quatrième assistant visible | VALIDÉ | browser-hybrid-check.json : navigation Assistant hybride |
| Trois collections interrogées, même mode | VALIDÉ | tests paramétrés des deux modes ; 130 nouvelles lignes réelles |
| RRF réel et configurable dans le service | VALIDÉ | tests rangs/poids, audit indépendant des scores de fusion |
| Doublons documentaires regroupés | VALIDÉ | intersection/max longueur ≥70 %, tests articles/documents ; audit des sorties réelles |
| Références, hiérarchie, contexte et provenance | VALIDÉ | représentants originaux préservés, IDs/rangs/cosinus des contributeurs, lien PDF navigateur |
| Hybrid Baseline | VALIDÉ | 65 questions réelles et navigation navigateur |
| Hybrid Contextualized | VALIDÉ | 65 questions réelles et navigation navigateur |
| Réponse Gemini Hybrid | VALIDÉ | browser-gemini-hybrid-real-check.json : véritable appel, français, citation loi 40-17/article 6/page 21 |
| Retrieval-only indépendant de Gemini | VALIDÉ | benchmark et comparaison sans génération ; aucune dépendance à la clé pour chercher |
| Quatre méthodes dans Comparison Lab | VALIDÉ | réponse API quatre stratégies et interface Chromium |
| Note conventionnelle /100 | VALIDÉ | tests chiffrés connus, formule explicite et poids du service |
| Scores issus de métriques réelles | VALIDÉ | historique compatible + 130 recherches Hybrid ; recalcul indépendant |
| Absence de score individuel sans références | VALIDÉ | question libre API/UI testée, note absente, référence historique séparée |
| Deux benchmarks Hybrid exécutés | VALIDÉ | benchmark c9d51e5c-23e7-4c44-be5e-11e4ff71a0f2 : 130 lignes |
| Graphiques et classement à quatre | VALIDÉ | huit configurations, valeurs UI comparées à l’API ; graphiques d’évaluation Hybrid corrigés |
| Bug d’historique reproduit et corrigé | VALIDÉ | history-bug-reproduced.json ; ancienne question conservée/absence de création constatées avant correction |
| Quatre historiques indépendants | VALIDÉ | hybrid-history-check.json : quatre méthodes et refus des méthodes incompatibles |
| Persistance et ordre des messages | VALIDÉ | deux échanges, rôles et modes contrôlés dans PostgreSQL réel |
| Réouverture, sources et citations | VALIDÉ | rechargement navigateur pour les quatre méthodes + véritable échange Hybrid Gemini |
| Renommage, nouvelle conversation, suppression isolée | VALIDÉ | scénario Chromium par méthode, conversation B conservée après suppression A |
| Échec de génération sans faux échange terminé | VALIDÉ | générateur en erreur, messages SQL inchangés ; politique atomique documentée |
| Tests ciblés | VALIDÉ | 108 tests backend, trois scripts de QA et un parcours Gemini réel ; aucune erreur JavaScript finale |
| Typecheck/build frontend | VALIDÉ | hybrid-frontend-build-final.log ; TypeScript strict, lint et build Next.js réussis |
| Index et expériences préservés | VALIDÉ | listes Qdrant et hashes des deux benchmarks historiques identiques avant/après ; aucune ingestion |
| Documentation mise à jour | VALIDÉ | README, architecture, pipeline, évaluation, suivi, vérifications, HYBRID_RAG.md |

Portée : aucune certification juridique générale ni validation humaine indépendante. Les meilleures notes observées et IC bootstrap sont descriptifs. Un seul nouvel appel Gemini réel Hybrid ; les tests d’historique utilisent un générateur simulé clairement identifié. Aucune publication publique ni push GitHub dans cette mission.

## Mission comparaison pédagogique et RAG sourcé — 8 novembre 2026

| Critère | État | Preuve / portée |
|---|---|---|
| Quatre retrievals, deux modes | VALIDÉ | grounded-contexts-verification.json : huit recherches réelles, SDK simulé inspecté |
| Uniquement les chunks sélectionnés dans le contexte | VALIDÉ | IDs SDK = generation_hits ; métadonnées structurées et texte intégral ; budget testé |
| Français et source juridique du cas réel | VALIDÉ | un appel 3.6 Flash, réponse sur stabilité des prix [S2], loi 40-17/article 6/page 21 |
| Citations liées aux chunks transmis | VALIDÉ | source_map persistant, IDs hors sous-ensemble signalés ; groupes de citations reconnus |
| Sources insuffisantes / voisines / contradictoires | VALIDÉ | fixtures déterministes, prudence demandée dans le prompt ; comportement universel du fournisseur non certifié |
| Streaming et erreurs, retrieval conservé | VALIDÉ | sources avant erreurs, absence de faux échange terminé, clé manquante et quota testés |
| Quatre méthodes dans la comparaison | VALIDÉ | Chromium et API réels |
| Référence attendue, sélection et validation explicite des variantes | VALIDÉ | cache source exact, loi/article/page, annotation déclarée ; refus si confirmation absente |
| Premier rang, Precision/Recall/MRR/nDCG à K variable | VALIDÉ | cas rang 1/2/absent, références multiples, doublons et calcul indépendant 69,582541375 |
| Note individuelle et absence de note inventée | VALIDÉ | question connue/libre ; aucune conversion des cosinus/RRF en qualité |
| Meilleure méthode par question / égalités | VALIDÉ | maximum de note, égalités conservées, aucun gagnant si zéro hit ou sans référence |
| Historique global séparé même si K diffère | VALIDÉ | K=2 et K=5 actuels, historique K=5 toujours présent, versions et annotations affichées |
| Limites statistiques visibles | VALIDÉ | meilleur score global observé, pas de supériorité générale ; annotations agent |
| Qualité générative séparée de la note de retrieval | VALIDÉ | contrôles formels, alertes et éléments non certifiés ; aucune note générative inventée |
| Exports JSON/CSV/HTML/PDF | VALIDÉ | scores/rangs/métriques comparés à l’API et l’interface, téléchargement PDF navigateur |
| Tests, typecheck et build | VALIDÉ | 135 tests backend réussis ; une construction finale des images modifiées |
| Chromium, responsive et erreurs | VALIDÉ | douze contrôles, viewports 390/768/1440, aucune exception JavaScript finale |
| Historiques et anciennes fonctionnalités | VALIDÉ | quatre scénarios historiques SQL/sources réels, génération simulée, rôles/citations/modes/reload/CRUD et échecs |
| Index et benchmarks préservés | VALIDÉ | hashes des trois benchmarks et collections comparés, aucune réindexation ni benchmark relancé |

Limite particulière : la conversation de l’unique appel réel a été supprimée par une requête DELETE via l’interface pendant le contrôle. Génération, streaming, lien PDF et lecture SQL avant suppression sont vérifiés ; pas de seconde génération ni restauration de cette suppression. La réouverture a été vérifiée séparément avec les quatre historiques synthétiques. Détails : COMPARISON_AND_GROUNDING.md. Pas de push GitHub.

## Phase 2 — cinq agents

Voir [MULTIAGENT_ACCEPTANCE.md](MULTIAGENT_ACCEPTANCE.md) : statuts et preuves propres à cette phase. Logiciel vérifié ; génération et vingt expériences complètes bloquées par Google 503, sans résultat de qualité inventé. Les validations historiques du retrieval restent indépendantes.

### UX simplifiée et correction Gemini — 24/11/2026

| Élément | État | Preuve |
|---|---|---|
| Question simple, paramètres et historique repliés | VALIDÉ | simple-browser-check.json |
| Évaluation compacte, un scénario par défaut, aucun faux graphique | VALIDÉ | simple-browser-check.json ; evaluation-browser-check.json |
| Refus Google 400 lié au schéma corrigé | VALIDÉ | schema-fixed-rag-real.json ; tests provider_schema |
| Draft et deux rapports Gemini réels | VALIDÉ | run 16e620f9-cc5a-4f16-81fa-fb21bfc9bb66 |
| Quatre contrôleurs et réponse réelle totalement vérifiée | BLOQUÉ | deux délais Google 504 ; trois citations non littérales détectées |
| Conservation des remarques après erreur d’un contrôleur | VALIDÉ | tests backend ; 191 passed |
| Timeout configurable 120 s sur nouveaux essais | VALIDÉ (logiciel) | tests backend ; pas de nouveau test fournisseur |
| Comparaison réelle sur vingt scénarios | BLOQUÉ | aucune paire évaluée, historiques conservés |
| Responsive, sombre, rechargement, exports | VALIDÉ | deux rapports Chromium, captures |
| Préservation index et benchmarks | VALIDÉ | delivery-preservation.json |
