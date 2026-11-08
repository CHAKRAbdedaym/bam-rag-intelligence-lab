# Plan d'implémentation
1. Examiner PDF et ressources ; installer les dépendances isolées.
2. Extraction traçable, hiérarchie, trois chunkers, contextualisation déterministe.
3. PostgreSQL, Qdrant, Redis/RQ ; index versionnés et API.
4. Interface française Next.js : recherche, assistants, comparaison, explorateur, évaluation.
5. Tests scientifiques, intégrations, build et audit des limites.
Chaque validation doit citer une commande ou un artefact réel. Aucun résultat simulé.

## Ordre de finalisation après les trois phases implémentées

1. Finir les six collections complètes sans perturber le worker ; vérifier compte, provenance et périmètre exact avant le benchmark complet.
2. Vérifier les nouveaux parcours d’historique, les graphiques et la grille de jugement avec fixtures explicitement identifiées ; supprimer ces données après les tests.
3. Renforcer les points encore partiels listés dans ACCEPTANCE_CHECKLIST : nettoyage traçable, diversité des références, persistance Redis, concurrence, sélections supplémentaires du microscope.
4. Séparer les preuves locales, les tests simulés et les dépendances externes non vérifiées (génération Gemini).
5. Exécuter un second audit puis le parcours utilisateur complet, et publier uniquement l’état mesuré dans FINAL_VERIFICATION et PROGRESS.
