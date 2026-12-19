# Protocole de qualité ma-quality-v1

Cette expérience est indépendante du score de retrieval (dont le meilleur score historique observé était 57,22/100). Ni ce chiffre, ni le cosinus, ni RRF ne sont une note du système multi-agents.

`experiments/multiagent/complex_questions.json` contient vingt scénarios d’entreprise et 62 passages vérifiés dans le PDF source, avec offsets et document_id. `dataset_verification.json` documente le contrôle et l’empreinte. Les scénarios couvrent agrément, gouvernance, conformité, concentration, prudentiel, comptes, titres, consommateurs, équité, CFC et deux questions délibérément insuffisamment documentées (cloud/droit postérieur et incident en 2026). Les annotations et options conditionnelles sont préparées par agent et ne sont pas expertisées par un juriste indépendant. Les réponses du système testé n’ont pas servi à fabriquer les annotations.

Deux configurations sur les mêmes scénarios : RAG + principal seul, puis RAG + principal + quatre contrôleurs et révisions. Même modèle et paramètres RAG. Les index et configurations sont enregistrés dans les preuves. Les rapports annotent chaque configuration non exécutée `NOT_RUN` ; aucune simulation n’est intégrée aux mesures fournisseur réelles.

## Grille configurable /100

- Couverture des problématiques réellement résolues : 30 points.
- Options pertinentes justifiées : 25.
- Fondement juridique : 20.
- Cohérence : 15.
- Qualité de synthèse : 10.

Le rôle de revue de synthèse applique un jugement JSON distinct à chaque réponse et aux critères annotés. Les appréciations sont des **estimations automatisées**, non une validation humaine. Chaque problématique comptée doit référencer une affirmation existante et des preuves recouvrant au moins la moitié d’un passage attendu dans le même document/page. Les options créditées doivent être existantes, justifiées par des affirmations et compatibles avec les problématiques requises. Une erreur juridique critique détectée impose une note nulle, même si les autres dimensions sont élevées. Les critères incomplets/inconnus/dupliqués sont rejetés. Les contrôles automatisés ne prouvent pas à eux seuls la résolution juridique ou l’absence d’hallucination.

Les durées (incluant orchestration et persistance), appels, tokens connus/inconnus, cycles, remarques résolues, statuts et respect du délai sont séparés de la qualité. Les coûts financiers ne sont pas estimés à partir de prix supposés. Le taux de validation logicielle n’est pas un taux d’exactitude juridique. Les temps des contrôleurs parallèles ne sont pas additionnés pour prétendre mesurer la durée totale.

Le tableau de bord ne calcule des moyennes de qualité que sur les réponses effectivement notées. Une comparaison appariée n’utilise que les questions dont les deux configurations ont une note. Un intervalle bootstrap descriptif (2 000 tirages, graine 42) est disponible à partir de deux paires ; aucune supériorité n’est annoncée automatiquement. Le nombre de paires et les limitations d’annotation restent visibles.

## Exécution et reprise

L’endpoint de lancement exige la confirmation d’un projet Free sans facturation. Budget total initial : 180 appels ; le plafond peut être ajusté, sans contourner les quotas Google. La première erreur fournisseur interrompt le banc, sauvegarde les essais accessibles et laisse les autres lignes non exécutées. Les analyses sont persistées indépendamment et restent consultables avec leurs logs. Aucun score n’est généré si le juge n’a pas pu s’exécuter.

Les exports CSV/JSON/HTML/PDF sont produits depuis les résultats persistés. Les tests logiciel utilisent un worker RQ et une API QA isolés, avec fournisseur explicitement simulé : ils ne constituent pas les vingt évaluations scientifiques réelles.

La reprise explicite d’une expérience bloquée ou partielle ne rejoue pas les lignes déjà mesurées : elle traite uniquement les configurations `NOT_RUN`, avec le budget global restant. Les essais échoués restent des observations échouées. Pour retester aussi une configuration en échec, créer une nouvelle expérience sur les mêmes scénarios ; conserver l’expérience précédente et ses limites. La réécriture d’un rapport n’écrase pas un checkpoint SQL d’exécution plus récent.
