# Phase 2 — rapport final

**FONCTIONNEL AVEC LIMITATIONS — mise à jour du 24 novembre 2026.** Interface simplifiée déployée ; erreur Gemini 400 de schéma corrigée. Une première analyse et deux contrôles réels sont désormais disponibles ; les deux contrôles restants ont expiré. La réponse reste provisoire, sans validation juridique globale.

Preuves récentes : `experiments/multiagent/schema-fixed-rag-real.json`, `simple-real-source-check.json`, `simple-browser-check.json`. L’audit du draft retrouve trois citations non littérales : elles ne sont pas présentées comme des preuves validées. 191 tests backend réussis, typecheck/lint/build réussis ; les résultats et limites exacts figurent dans la section du 24 novembre de `docs/FINAL_VERIFICATION.md`. Le contenu ci-dessous conserve le bilan historique du 23 novembre ; les vingt paires d’évaluation restent non mesurées.

## Architecture et fonctionnement

Machine à états Python/asyncio sur RQ ; un principal et quatre rôles de contrôle. PostgreSQL conserve demandes, preuves, appels, versions, rapports, remarques et résultats. Redis fournit file, verrous et garde d’idempotence. Le backend existant fournit le retrieval Hybrid/Contextualized configurable, sans nouvel index ni embeddings de corpus. Les quatre contrôleurs démarrent en parallèle. Pydantic valide les sorties JSON ; les contrôles déterministes rejettent preuves absentes, offsets incorrects, citation non littérale, mauvaise page/article/loi et options non traçables. L’analyse sémantique est automatisée et ne constitue pas une certification.

La boucle a été exercée avec services réels et fournisseur explicitement SIMULÉ : premier draft sans preuve, trois remarques, correction et second cycle, huit rapports et dix appels simulés. Le dernier parcours logiciel mesuré a duré 86.63 s. Cette durée ne mesure pas la latence Gemini et n’est pas intégrée aux résultats scientifiques. Le rendu final et sa matrice sont dérivés de la dernière version contrôlée, sans nouveau rédacteur susceptible d’ajouter une affirmation.

## Traçabilité et optimisation

`data/agent_logs/<run_id>.jsonl` est persistant dans le volume data et contient question/configuration, sorties structurées, drafts, remarques, résolutions, preuves et finalisation. Exemple de test exporté : `experiments/multiagent/software-test-log.jsonl`, clairement simulé. Le journal réel de l’essai fournisseur est `data/agent_logs/d3ac32ac-ff4e-44f7-9e5b-a24e89735b87.jsonl`. Exports JSON, JSONL, HTML et PDF disponibles dans l’application. Les logs privés et contextes métier ne sont pas suivis dans Git.

Trois cycles, seize appels, quatre recherches et 900 s sont les limites initiales, configurables et bornées. L’attente en file compte dans la deadline. Les clients async sont annulés et fermés à l’expiration ; une recherche documentaire de lecture déjà reçue par le backend peut y finir sans produire de validation. Les étapes terminées sont réutilisées. La reprise réelle SQL/RQ a conservé trois appels déjà réussis, sans doublon ni prolongation de délai. Les coûts inconnus restent inconnus ; aucune facturation n’a été activée.

## Évaluation réellement effectuée

20 scénarios, 62 passages vérifiés dans le PDF, annotations relues par agent et non par un juriste indépendant. La grille configurable valorise couverture (30), options (25), fondement (20), cohérence (15), synthèse (10), avec score nul en présence d’une erreur juridique critique détectée. Le juge automatisé et les vérifications de preuves restent des estimations ; une réponse longue ne rapporte pas de points par sa seule longueur.

Expérience réelle `cee28ef7-77e3-45ae-ac4e-daa1a97fd7f5` : 40 configurations planifiées ; 1 baseline du scénario MA01 effectivement tentée. Le retrieval réel a fourni les preuves, puis Gemini `gemini-3.6-flash` a renvoyé **503 UNAVAILABLE**. Durée totale : 29.90 s ; 1 tentative LLM ; aucune réponse générée ; aucun score de qualité ; 39 configurations non exécutées ; 0 paire complète. Un appel minimal séparé avait renvoyé 504 DEADLINE_EXCEEDED. Arrêt au premier blocage, sans cascade d’appels. Le projet Free a été confirmé par l’utilisateur.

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
