"""Rapport de clôture depuis les seules preuves enregistrées, jamais une note inventée."""

import json
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
folder = ROOT / "experiments/multiagent"
read = lambda name: json.loads((folder / name).read_text())
ui = read("browser-check.json")
evaluation_ui = read("evaluation-browser-check.json")
recovery = read("recovery-check.json")
preserved = read("delivery-preservation.json")
results = read("results.json")
dataset = read("dataset_verification.json")
assert not ui["page_errors"] and not evaluation_ui["page_errors"]
assert len(ui["checks"]) == 8 and len(evaluation_ui["checks"]) == 4
assert (
    preserved["historical_benchmarks_unchanged"] and preserved["total_vectors"] == 28106
)
assert recovery["duplicate_completed_calls"] is False
assert "188 passed" in (folder / "backend-full-tests.log").read_text()
assert "# pass 5" in (folder / "frontend-tests.log").read_text()
assert "No ESLint warnings or errors" in (folder / "frontend-lint.log").read_text()
assert "error TS" not in (folder / "typecheck.log").read_text()
rows = results["rows"]
attempted = [r for r in rows if r.get("run_id")]
scored = [r for r in rows if r.get("quality")]
notrun = [r for r in rows if r["status"] == "NOT_RUN"]
assert len(rows) == 40 and len(attempted) == 1 and not scored and len(notrun) == 39
assert attempted[0]["provider_error"]["provider_http_status"] == 503
software_events = [
    json.loads(line)
    for line in (folder / "software-test-log.jsonl").read_text().splitlines()
]
last = software_events[-1]["result"]
software_duration = last["total_duration_ms"] / 1000
report = {
    "verified_at": datetime.now(UTC).isoformat(),
    "status": "FONCTIONNEL AVEC LIMITATIONS",
    "backend_tests": {
        "passed": 188,
        "failed": 0,
        "new_multiagent_tests": 47,
        "provider": "mocked for deterministic software tests",
    },
    "frontend_unit_tests": {"passed": 5, "failed": 0},
    "typecheck": "passed",
    "lint": "passed",
    "frontend_build": "passed",
    "browser_software_checks": ui,
    "browser_real_experiment_checks": evaluation_ui,
    "recovery": recovery,
    "dataset": dataset,
    "preservation": preserved,
    "scientific_execution": {
        "questions_prepared": 20,
        "configurations_planned": 40,
        "configurations_attempted": len(attempted),
        "responses_generated": 0,
        "configurations_not_run": 39,
        "complete_pairs": 0,
        "quality_scores_available": 0,
        "provider_error": attempted[0]["provider_error"],
        "duration_ms": attempted[0]["duration_ms"],
        "llm_attempts": results["llm_attempts"],
        "evaluation_id": results["id"],
    },
    "software_scenario": {
        "provider": "mocked_software_test",
        "drafts": last["iterations"],
        "reports": 8,
        "calls": last["model_usage"]["attempts"],
        "resolved_findings": len(last["resolved_problems"]),
        "duration_seconds": software_duration,
        "not_a_scientific_result": True,
    },
    "limitations": [
        "Google 503 UNAVAILABLE sur la génération RAG réelle ; test minimal séparé 504.",
        "Aucune réponse générative réelle validée pour cette phase ; aucune comparaison de qualité scientifique possible.",
        "Annotations relues par agent, sans validation juridique humaine indépendante.",
        "QA Chromium ciblée, pas de certification WCAG ni de couverture exhaustive de tous navigateurs.",
    ],
    "no_push": True,
    "no_reindex": True,
    "no_paid_billing_enabled": True,
}
(folder / "final-verification.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2)
)
checklist = [
    (
        "Réutilisation du RAG et préservation des six index / benchmarks",
        "VALIDÉ",
        "delivery-preservation.json ; six collections / 28 106 vecteurs et hashes historiques identiques",
    ),
    (
        "Cinq rôles logiques et contrats Pydantic",
        "VALIDÉ",
        "test_multiagent.py ; agents.py et schemas.py ; 47 nouveaux tests",
    ),
    (
        "Draft principal, quatre contrôleurs parallèles, remarques, révisions et réexamen",
        "VALIDÉ",
        "browser-check.json ; deux versions, huit rapports, fournisseur SIMULÉ explicite et services réels",
    ),
    (
        "Génération et vérification sémantique par Gemini réel sur cette phase",
        "BLOQUÉ",
        "provider-probe.json : 504 ; results.json : 503 UNAVAILABLE ; aucune réponse réelle générée",
    ),
    (
        "Recherche complémentaire, filtres et consultation de hiérarchie par exhaustivité",
        "VALIDÉ",
        "tests nouveaux ; outils réels de retrieval utilisés en QA ; journal hierarchy_consulted",
    ),
    (
        "Recherches demandées par le principal",
        "VALIDÉ",
        "test_main_agent_requests_documentary_research_and_keeps_search_budget",
    ),
    (
        "Conditions d’arrêt, 900 s, budgets, non-progression, annulation",
        "VALIDÉ",
        "tests deadline/cancellation/budgets ; annulation réelle RQ et navigateur",
    ),
    (
        "Référence, citation, quote, article/page/loi et options",
        "VALIDÉ",
        "tests déterministes + analyses sémantiques structurées simulées ; aucune garantie juridique absolue",
    ),
    (
        "Checkpoint, idempotence et reprise sans rejouer un succès",
        "VALIDÉ",
        "recovery-check.json : PostgreSQL/Redis/RQ/Qdrant réels, trois appels réutilisés, deadline inchangée",
    ),
    (
        "Logs JSONL complets, persistants et corrélés à SQL",
        "VALIDÉ",
        "software-test-log.jsonl ; evaluation-browser-check.json après redémarrage Docker",
    ),
    (
        "Historique, versions, remarques, citations et suppression ciblée",
        "VALIDÉ",
        "browser-check.json ; suppression des seules données QA vérifiée",
    ),
    (
        "Synthèse finale sans nouvel ajout non contrôlé",
        "VALIDÉ",
        "rendu déterministe du dernier draft et vérifications finales ; test et journal de fixture",
    ),
    (
        "Matrice de décision structurée accessible et preuves PDF",
        "VALIDÉ",
        "decision-matrix.png ; contrôles navigateur sur résultat SIMULÉ, preuves RAG réelles",
    ),
    (
        "Vingt scénarios complexes et références PDF",
        "VALIDÉ",
        "complex_questions.json ; 62 passages PDF vérifiés, statut agent-reviewed explicitement limité",
    ),
    (
        "Grille 30/25/20/15/10 et exclusion des options sans preuve",
        "VALIDÉ",
        "tests de score connus, erreur critique => 0 ; critères et justifications structurés ; notes estimées",
    ),
    (
        "Baseline mono-agent et protocole apparié",
        "VALIDÉ",
        "schémas/routes/test baseline ; 40 configurations prévues et indépendance du benchmark de retrieval",
    ),
    (
        "Vingt paires d’expériences Gemini réelles",
        "BLOQUÉ",
        "1 configuration réellement tentée, 39 NOT_RUN ; arrêt automatique après Google 503",
    ),
    (
        "Scores de qualité réels, gains et comparaison concluante",
        "BLOQUÉ",
        "0 score disponible, 0 paire complète ; aucun gagnant et aucune amélioration annoncés",
    ),
    (
        "Durées, appels, tokens connus/inconnus et corrections sauvegardés",
        "VALIDÉ",
        "events/calls/timing ; mesure réelle en échec 29,9 s ; timings anciens reconstitués depuis les traces et identifiés",
    ),
    (
        "Dashboard scientifique et visualisations de données disponibles",
        "VALIDÉ",
        "evaluation-browser-check.json ; données réelles partielles, graphiques de qualité absents si aucune note",
    ),
    (
        "Rapports JSON/CSV/HTML/PDF et téléchargement JSONL",
        "VALIDÉ",
        "exports contrôlés via API/navigateur ; final_report.pdf est un rapport PARTIEL réel",
    ),
    (
        "Tests backend et frontend, typecheck/lint/build",
        "VALIDÉ",
        "188 tests backend, 5 frontend, logs de build ; aucun échec final",
    ),
    (
        "Chromium, responsive 390/768/1440 et sombre",
        "VALIDÉ",
        "8 contrôles logiciels et 4 contrôles de résultats réels ; zéro exception JavaScript",
    ),
    (
        "Anciennes fonctions RAG et lecteur PDF",
        "VALIDÉ",
        "rag-regression-browser.log : quatre méthodes/modes et notes API/UI ; pdf-regression.log page 21",
    ),
    (
        "Sécurité des secrets, pas de push ni déploiement public",
        "VALIDÉ",
        "scan des sources/rapports et bundles réellement servis ; routes loopback ; changements locaux conservés",
    ),
]
text = "# Acceptation phase 2 — 23 novembre 2026\n\nStatut global : **FONCTIONNEL AVEC LIMITATIONS**. Les statuts VALIDÉ portant sur la génération/orchestration désignent la validation logicielle avec fournisseur simulé explicitement identifié ; les sorties juridiques réelles demeurent bloquées.\n\n| Exigence | Statut | Preuve et portée |\n|---|---|---|\n"
text += (
    "\n".join("| " + a + " | " + b + " | " + c + " |" for a, b, c in checklist) + "\n"
)
(ROOT / "docs/MULTIAGENT_ACCEPTANCE.md").write_text(text)
final = f"""# Phase 2 — rapport final

**FONCTIONNEL AVEC LIMITATIONS** — implémentation et contrôles logiciels livrés ; génération réelle et expérience scientifique bloquées par Google.

## Architecture et fonctionnement

Machine à états Python/asyncio sur RQ ; un principal et quatre rôles de contrôle. PostgreSQL conserve demandes, preuves, appels, versions, rapports, remarques et résultats. Redis fournit file, verrous et garde d’idempotence. Le backend existant fournit le retrieval Hybrid/Contextualized configurable, sans nouvel index ni embeddings de corpus. Les quatre contrôleurs démarrent en parallèle. Pydantic valide les sorties JSON ; les contrôles déterministes rejettent preuves absentes, offsets incorrects, citation non littérale, mauvaise page/article/loi et options non traçables. L’analyse sémantique est automatisée et ne constitue pas une certification.

La boucle a été exercée avec services réels et fournisseur explicitement SIMULÉ : premier draft sans preuve, trois remarques, correction et second cycle, huit rapports et dix appels simulés. Le dernier parcours logiciel mesuré a duré {software_duration:.2f} s. Cette durée ne mesure pas la latence Gemini et n’est pas intégrée aux résultats scientifiques. Le rendu final et sa matrice sont dérivés de la dernière version contrôlée, sans nouveau rédacteur susceptible d’ajouter une affirmation.

## Traçabilité et optimisation

`data/agent_logs/<run_id>.jsonl` est persistant dans le volume data et contient question/configuration, sorties structurées, drafts, remarques, résolutions, preuves et finalisation. Exemple de test exporté : `experiments/multiagent/software-test-log.jsonl`, clairement simulé. Le journal réel de l’essai fournisseur est `data/agent_logs/{attempted[0]["run_id"]}.jsonl`. Exports JSON, JSONL, HTML et PDF disponibles dans l’application. Les logs privés et contextes métier ne sont pas suivis dans Git.

Trois cycles, seize appels, quatre recherches et 900 s sont les limites initiales, configurables et bornées. L’attente en file compte dans la deadline. Les clients async sont annulés et fermés à l’expiration ; une recherche documentaire de lecture déjà reçue par le backend peut y finir sans produire de validation. Les étapes terminées sont réutilisées. La reprise réelle SQL/RQ a conservé trois appels déjà réussis, sans doublon ni prolongation de délai. Les coûts inconnus restent inconnus ; aucune facturation n’a été activée.

## Évaluation réellement effectuée

20 scénarios, 62 passages vérifiés dans le PDF, annotations relues par agent et non par un juriste indépendant. La grille configurable valorise couverture (30), options (25), fondement (20), cohérence (15), synthèse (10), avec score nul en présence d’une erreur juridique critique détectée. Le juge automatisé et les vérifications de preuves restent des estimations ; une réponse longue ne rapporte pas de points par sa seule longueur.

Expérience réelle `{results["id"]}` : 40 configurations planifiées ; 1 baseline du scénario MA01 effectivement tentée. Le retrieval réel a fourni les preuves, puis Gemini `{attempted[0]["model"]}` a renvoyé **503 UNAVAILABLE**. Durée totale : {attempted[0]["duration_ms"] / 1000:.2f} s ; 1 tentative LLM ; aucune réponse générée ; aucun score de qualité ; 39 configurations non exécutées ; 0 paire complète. Un appel minimal séparé avait renvoyé 504 DEADLINE_EXCEEDED. Arrêt au premier blocage, sans cascade d’appels. Le projet Free a été confirmé par l’utilisateur.

Fichiers : `experiments/multiagent/results.csv`, `results.json`, `analysis.md` et `final_report.pdf`. Ce PDF est un **rapport partiel** : aucun tableau de qualité fabriqué. Il n’existe aucune preuve de supériorité multi-agents, aucun gain scientifique mesuré ni IC exploitable sur zéro paire. Le score historique 57,22/100 du retrieval n’est pas réutilisé comme note de cette phase. Les durées par étape du premier essai ont été reconstituées depuis les transitions persistées (`reconstructed-timing.json`), sans modifier la durée totale ni le résultat fournisseur.

## Vérification

- 188 tests backend réussis, dont 47 nouveaux tests multi-agents ; 0 échec final.
- 5 tests frontend NDJSON réussis ; typecheck et lint sans erreur ; build Next.js réussi.
- Chromium : 8 groupes de parcours logiciels, 4 contrôles sur les vrais résultats partiels, responsive 390/768/1440 et sombre ; aucune exception JavaScript.
- Création, idempotence, correction, nouveau contrôle, matrice, PDF, journal, historique après recharge, annulation et échec fournisseur vérifiés sur services réels avec génération simulée.
- Reprise réelle RQ après erreur simulée, appels réussis réutilisés et deadline inchangée.
- Comparaison historique quatre méthodes et PDF.js page 21 régressés sans nouvel appel Gemini.
- Six index / 28 106 vecteurs et hashes des benchmarks historiques inchangés ; hashes des modules backend/worker/frontend déployés identiques aux sources ; bundles réellement servis inspectés sans clé.

Preuves consolidées : `experiments/multiagent/final-verification.json` ; checklist détaillée : `docs/MULTIAGENT_ACCEPTANCE.md`. Des délais de test pendant la compilation saturant les I/O et un sélecteur ARIA de test incorrect ont été diagnostiqués puis corrigés. Une véritable erreur de classification d’une panne du retrieval comme panne Gemini a été corrigée et testée. Le contrôle du manque de clé a également un code explicite.

## Accès, limites et reprise

Application : http://127.0.0.1:3000/multiagent ; évaluation : http://127.0.0.1:3000/multiagent/evaluation ; API : http://127.0.0.1:8000/docs. Démarrage : `docker compose up -d` depuis la racine. Les six services sont conservés et opérationnels. Pas de push, pas de déploiement public.

Quand Google redevient disponible, l’interface peut reprendre uniquement les configurations non exécutées avec le budget restant ; les échecs observés ne sont pas effacés. Pour retester une configuration en échec, créer une nouvelle expérience en conservant la précédente. Ne pas annoncer les vingt évaluations terminées avant d’avoir des résultats réels. Il reste à vérifier la génération réelle structurée, les décisions juridiques produites et les vingt paires dans les limites du fournisseur, puis faire relire les annotations et les analyses importantes par un humain qualifié. L’audit Chromium n’est pas une certification WCAG ni une couverture Safari/Firefox.
"""
(ROOT / "docs/MULTIAGENT_FINAL_REPORT.md").write_text(final)
for name in ["PROGRESS.md", "FINAL_VERIFICATION.md"]:
    p = ROOT / "docs" / name
    p.write_text(
        p.read_text()
        + """\n## Clôture phase 2 — 23 novembre 2026\n\nFONCTIONNEL AVEC LIMITATIONS : 188 tests backend (47 nouveaux), 5 frontend, typecheck/lint/build réussis ; Chromium logiciel 8 groupes et évaluation réelle partielle 4 groupes, zéro exception JavaScript. Reprise PostgreSQL/RQ après échec simulé : trois appels réussis réutilisés, deux versions, huit contrôles, deadline non prolongée. Régression des quatre méthodes et PDF réussie. Les derniers diagnostics distinguent clé absente, retrieval indisponible et Google 503.\n\n20 scénarios et 62 passages PDF préparés ; expérience réelle cee28ef7-77e3-45ae-ac4e-daa1a97fd7f5 bloquée au premier essai par Google 503 : 1 configuration tentée, 0 réponse, 0 note, 39 NOT_RUN, aucune paire complète. Aucun retry ni gain scientifique inventé. Résultats et PDF partiels dans experiments/multiagent/. Projet Free confirmé ; aucune facturation activée.\n\nSix collections (28 106 vecteurs), anciens benchmarks et sources déployées contrôlés : inchangés/conformes. Logs et analyses persistants après redémarrage ; données QA synthétiques nettoyées. Rapport complet docs/MULTIAGENT_FINAL_REPORT.md, checklist docs/MULTIAGENT_ACCEPTANCE.md, manifeste experiments/multiagent/final-verification.json.\n\nReprise précise : aucune fonctionnalité logicielle prioritaire en attente. Débloquer le fournisseur, vérifier une première réponse structurée réelle puis reprendre les configurations NOT_RUN via l’interface ; ne pas rejouer les résultats réussis. Les essais en échec restent conservés et nécessitent une nouvelle expérience si on veut les retester. Ne pas réindexer, recalculer les embeddings ou relancer les benchmarks historiques. Aucun push autorisé/effectué.\n"""
    )
p = ROOT / "docs/ACCEPTANCE_CHECKLIST.md"
p.write_text(
    p.read_text()
    + "\n## Phase 2 — cinq agents\n\nVoir [MULTIAGENT_ACCEPTANCE.md](MULTIAGENT_ACCEPTANCE.md) : statuts et preuves propres à cette phase. Logiciel vérifié ; génération et vingt expériences complètes bloquées par Google 503, sans résultat de qualité inventé. Les validations historiques du retrieval restent indépendantes.\n"
)
print(
    "Rapport final, checklist et preuves consolidées écrits depuis les vérifications réelles."
)
