# Publication GitHub et installation

La publication demandée le 19 décembre 2026 concerne le code de `CHAKRAbdedaym/bam-rag-intelligence-lab`. Le dépôt est destiné à être public ; l’application reste un produit local, sans hébergement public automatique.

## Contenu

La version comprend le RAG existant, la phase à cinq agents, l’interface simplifiée, les tests, les jeux de référence et les preuves historiques identifiant explicitement les essais simulés et les appels réels. Le rapport de reprise est [rep/final.md](../rep/final.md).

Le clone ne contient aucune clé Gemini, aucun volume PostgreSQL/Qdrant/Redis, aucun modèle téléchargé, aucun journal privé `data/agent_logs` ni expérience privée du volume `data`. Chaque installation utilise sa propre configuration. Le PDF et les résultats historiques fournis ne recréent pas automatiquement les index locaux.

## Vérification avant publication

Gitleaks a examiné huit commits historiques sans alerte. Un contrôle complémentaire a recherché les formats de clés Google/GitHub et la clé locale dans 385 blobs historiques, sans correspondance. Les fichiers préparés ont également été contrôlés. Cinq alertes génériques ont été examinées : quatre sont des empreintes SHA-256 effectivement recalculées du fichier backend `api.py`, la dernière est un UUID d’idempotence dans un journal de fournisseur simulé. Aucune de ces valeurs n’est une clé d’authentification. Aucun rapport contenant une valeur secrète n’est ajouté.

Le typecheck frontend, le lint ciblé et les cinquante tests multi-agents ont été réexécutés. Deux tests unitaires de comparaison consultaient implicitement PostgreSQL pour les scores, malgré la simulation de la recherche et de l’écriture SQL. Leurs lectures sont maintenant simulées elles aussi pour conserver leur objectif hors services. Après correction, la suite complète passe : **191 tests réussis, zéro échec, en 9,07 secondes**. Aucun test n’a été supprimé et aucune assertion n’a été affaiblie. Les services de l’application restent arrêtés à la demande précédente de l’utilisateur. Aucun appel Gemini ni benchmark coûteux n’a été effectué pour publier le code.

L’artefact [publication-20261219-check.json](../experiments/publication-20261219-check.json) conserve le contrôle de préparation. Les expériences réelles de novembre restent datées : le chat RAG a été vérifié, mais les analyses multi-agents complètes et les vingt paires scientifiques restent limitées par les réponses fournisseur et les contrôles documentaires non terminés. Rendre le code public ne change pas leur statut scientifique.

## Récupérer le projet

```bash
git clone https://github.com/CHAKRAbdedaym/bam-rag-intelligence-lab.git
cd bam-rag-intelligence-lab
```

Suivre [INSTALLATION_AMI.md](INSTALLATION_AMI.md) pour le démarrage sur un nouvel ordinateur. Ne pas copier la clé personnelle de l’auteur ni supprimer les volumes existants.
