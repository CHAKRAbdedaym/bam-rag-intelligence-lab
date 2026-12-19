# Acceptation phase 2 — 23 novembre 2026

Statut global : **FONCTIONNEL AVEC LIMITATIONS**. Les statuts VALIDÉ portant sur la génération/orchestration désignent la validation logicielle avec fournisseur simulé explicitement identifié ; les sorties juridiques réelles demeurent bloquées.

| Exigence | Statut | Preuve et portée |
|---|---|---|
| Réutilisation du RAG et préservation des six index / benchmarks | VALIDÉ | delivery-preservation.json ; six collections / 28 106 vecteurs et hashes historiques identiques |
| Cinq rôles logiques et contrats Pydantic | VALIDÉ | test_multiagent.py ; agents.py et schemas.py ; 47 nouveaux tests |
| Draft principal, quatre contrôleurs parallèles, remarques, révisions et réexamen | VALIDÉ | browser-check.json ; deux versions, huit rapports, fournisseur SIMULÉ explicite et services réels |
| Génération et vérification sémantique par Gemini réel sur cette phase | BLOQUÉ | provider-probe.json : 504 ; results.json : 503 UNAVAILABLE ; aucune réponse réelle générée |
| Recherche complémentaire, filtres et consultation de hiérarchie par exhaustivité | VALIDÉ | tests nouveaux ; outils réels de retrieval utilisés en QA ; journal hierarchy_consulted |
| Recherches demandées par le principal | VALIDÉ | test_main_agent_requests_documentary_research_and_keeps_search_budget |
| Conditions d’arrêt, 900 s, budgets, non-progression, annulation | VALIDÉ | tests deadline/cancellation/budgets ; annulation réelle RQ et navigateur |
| Référence, citation, quote, article/page/loi et options | VALIDÉ | tests déterministes + analyses sémantiques structurées simulées ; aucune garantie juridique absolue |
| Checkpoint, idempotence et reprise sans rejouer un succès | VALIDÉ | recovery-check.json : PostgreSQL/Redis/RQ/Qdrant réels, trois appels réutilisés, deadline inchangée |
| Logs JSONL complets, persistants et corrélés à SQL | VALIDÉ | software-test-log.jsonl ; evaluation-browser-check.json après redémarrage Docker |
| Historique, versions, remarques, citations et suppression ciblée | VALIDÉ | browser-check.json ; suppression des seules données QA vérifiée |
| Synthèse finale sans nouvel ajout non contrôlé | VALIDÉ | rendu déterministe du dernier draft et vérifications finales ; test et journal de fixture |
| Matrice de décision structurée accessible et preuves PDF | VALIDÉ | decision-matrix.png ; contrôles navigateur sur résultat SIMULÉ, preuves RAG réelles |
| Vingt scénarios complexes et références PDF | VALIDÉ | complex_questions.json ; 62 passages PDF vérifiés, statut agent-reviewed explicitement limité |
| Grille 30/25/20/15/10 et exclusion des options sans preuve | VALIDÉ | tests de score connus, erreur critique => 0 ; critères et justifications structurés ; notes estimées |
| Baseline mono-agent et protocole apparié | VALIDÉ | schémas/routes/test baseline ; 40 configurations prévues et indépendance du benchmark de retrieval |
| Vingt paires d’expériences Gemini réelles | BLOQUÉ | 1 configuration réellement tentée, 39 NOT_RUN ; arrêt automatique après Google 503 |
| Scores de qualité réels, gains et comparaison concluante | BLOQUÉ | 0 score disponible, 0 paire complète ; aucun gagnant et aucune amélioration annoncés |
| Durées, appels, tokens connus/inconnus et corrections sauvegardés | VALIDÉ | events/calls/timing ; mesure réelle en échec 29,9 s ; timings anciens reconstitués depuis les traces et identifiés |
| Dashboard scientifique et visualisations de données disponibles | VALIDÉ | evaluation-browser-check.json ; données réelles partielles, graphiques de qualité absents si aucune note |
| Rapports JSON/CSV/HTML/PDF et téléchargement JSONL | VALIDÉ | exports contrôlés via API/navigateur ; final_report.pdf est un rapport PARTIEL réel |
| Tests backend et frontend, typecheck/lint/build | VALIDÉ | 188 tests backend, 5 frontend, logs de build ; aucun échec final |
| Chromium, responsive 390/768/1440 et sombre | VALIDÉ | 8 contrôles logiciels et 4 contrôles de résultats réels ; zéro exception JavaScript |
| Anciennes fonctions RAG et lecteur PDF | VALIDÉ | rag-regression-browser.log : quatre méthodes/modes et notes API/UI ; pdf-regression.log page 21 |
| Sécurité des secrets, pas de push ni déploiement public | VALIDÉ | scan des sources/rapports et bundles réellement servis ; routes loopback ; changements locaux conservés |
