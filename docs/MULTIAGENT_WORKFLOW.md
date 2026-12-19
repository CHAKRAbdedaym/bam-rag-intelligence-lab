# Boucle et conditions de validation

1. Une demande est persistée `QUEUED`, avec une deadline absolue. L’attente dans RQ compte dans les 900 secondes.
2. Le retrieval sélectionne les passages des index existants (`RETRIEVING`). Leur provenance est contrôlée.
3. Le principal retourne un draft JSON (`DRAFTING`, version `DRAFT_UNVERIFIED`) avec sous-questions, faits, hypothèses, affirmations/preuves, options, risques et limites.
4. Les quatre contrôleurs travaillent en parallèle (`VALIDATING`). L’exhaustivité effectue une recherche complémentaire et peut demander des recherches filtrées supplémentaires.
5. L’orchestrateur agrège les remarques, déduplique au sein d’un rôle et conserve les divergences. Une référence inventée, une citation non littérale, une mauvaise page/article/loi ou une option sans affirmation support ne peuvent être masquées par un PASS.
6. Toute affirmation doit avoir une appréciation sémantique `SUPPORTED`, des sources effectivement reçues et une justification. Les revues de synthèse et d’exhaustivité doivent couvrir les indices des sous-questions. Un champ « OK » ne suffit pas.
7. Les anomalies CRITIQUE/MAJEURE imposent une révision (`REVISING`). Le principal reçoit le draft précédent, les remarques non résolues et les nouvelles preuves. Chaque nouvelle version repasse les quatre contrôleurs. Seul le contrôleur auteur peut déclarer sa remarque précédente résolue ; une anomalie actuelle reste bloquante même s’il a résolu une ancienne remarque.
8. `VALIDATED` nécessite les quatre rapports PASS, l’absence de blocage actuel ou ancien non résolu et les vérifications finales. Cela signifie que les contrôles logiciels sont satisfaits, pas qu’un juriste a validé la décision.
9. `FINALIZING` rend déterministement la dernière version examinée ; aucun nouvel appel rédacteur ne peut introduire une affirmation non contrôlée. La matrice reprend exclusivement les options/conditions/risques/preuves du draft.

Arrêts contrôlés : `PARTIALLY_VALIDATED` au nombre maximal de cycles, budget consommé ou absence de progression ; `BLOCKED` si une dépendance manque ; `TIMEOUT` après la deadline ; `CANCELLED` à la demande ; `FAILED` pour une erreur inattendue. La dernière version et les remarques sont conservées. Une baseline mono-agent reste partiellement validée puisqu’elle n’exécute pas les quatre contrôles.

La reprise ne prolonge jamais la deadline. Elle relit les recherches et appels déjà terminés ; elle ne rejoue pas un appel réussi. Un appel interrompu peut avoir été consommé chez le fournisseur : son compteur de tentative n’est pas remis à zéro. Les sorties JSON invalides ont au plus une tentative supplémentaire. Les erreurs quota/réseau ne déclenchent pas une boucle coûteuse de retries.
