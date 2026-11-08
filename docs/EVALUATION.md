# Évaluation scientifique

Le jeu initial source-review-v1 contient 50 questions. Le jeu courant ajoute des références diversifiées et multipassages : 65 questions positives distinctes, 67 références, onze parties couvertes, avec une répartition inégale. Les ancres et offsets ont été relus dans l’extraction du PDF fourni par l’agent et revérifiés par audit. Il ne s’agit pas d’annotations humaines ou expertes. Les références proposées automatiquement ne deviennent pas des vérités terrain. L’interface permet de sélectionner et corriger un passage, puis d’attester explicitement sa validation.

## Métriques source-coverage-v3

Un chunk retrouve un passage si une de ses plages sur la même page couvre au moins 50 % de l’intervalle de référence. Les signatures de plages exactement dupliquées ne reçoivent aucun gain. Les questions sans référence positive sont exclues du benchmark courant.

- Precision@K : nombre de chunks distincts pertinents parmi les K premiers, divisé par K. Deux chunks différents retrouvant le même passage peuvent tous deux être pertinents.
- novelty_precision_at_k : nombre de rangs apportant au moins une référence nouvelle, divisé par K ; cette mesure complémentaire pénalise la redondance.
- Recall@K : nombre de références distinctes retrouvées, divisé par leur nombre attendu.
- MRR : inverse du premier rang retrouvant une référence ; zéro en l’absence de résultat pertinent.
- nDCG@K : somme des gains binaires non redondants par rang, divisés par log2(rang+1), normalisée par un idéal de min(K, nombre de références) gains. Un rang retrouve au maximum un gain, même s’il couvre plusieurs références. C’est une variante par nouveauté de passages, pas un jugement gradué de pertinence juridique.
- Hit Rate@K : existence d’au moins une référence retrouvée.

Les archives version 2 appelaient « précision » la mesure de nouveauté. `metrics-v3-recalculation.json` identifie les résultats recalculés à partir des hits réellement enregistrés : **aucun nouveau retrieval n’a été exécuté pour ce recalcul**. Ne pas comparer directement les deux colonnes de versions différentes.

## Conditions expérimentales

Chaque benchmark fige les questions, passages, six collections, pages, configuration des chunkers, modèle/révision d’embeddings, Top-K et type de retrieval. Une requête est encodée une fois avant les six configurations. Les latences enregistrées incluent l’accès au cache des embeddings et la recherche vectorielle ; query_embedding_ms et vector_search_ms sont conservés séparément. Les temps d’indexation dépendent du cache partagé et de l’ordre d’exécution : ils ne constituent pas un benchmark à froid.

A compare les trois méthodes sans enrichissement ; B les compare avec enrichissement ; C compare les deux modes à méthode fixe. D compare le retrieval vectoriel avec l’expansion parents/voisins sous budget identique, sans modifier les rangs vectoriels initiaux.

## Expériences réellement effectuées

Sur 30 pages : 12 questions couvertes × six configurations = 72 mesures pour A/B/C, puis 72 pour D. Les autres questions sont explicitement exclues du périmètre. D donne une différence moyenne de couverture de 0 sur cet échantillon. Les artefacts et IDs exacts figurent dans FINAL_VERIFICATION.md. Le benchmark des 1268 pages attend la fin de l’indexation complète.

Les intervalles bootstrap appariés du MRR utilisent 2000 tirages, graine 42. Les comparaisons multiples ne sont pas corrigées. Aucun gagnant général n’est établi : l’échantillon est petit, non représentatif et sans annotation indépendante. Les chunks longs peuvent bénéficier d’une couverture plus large ; une analyse de sensibilité du seuil et de la taille reste nécessaire.

## Visualisation et exports

Les résultats sont persistés avec leurs hits et références. CSV, JSON et HTML imprimable proviennent de ces données. Le rapport comprend configuration, dataset, résultats, MRR, bootstrap et limites. Les graphiques de tailles décrivent les index actuellement actifs, qui peuvent différer des versions figées d’un ancien benchmark. Les contrôles de citations et les alertes numériques ne remplacent pas une évaluation humaine de fidélité des réponses. L’évaluation générative complète reste à réaliser.

## Grille de réponse déclarée

Le laboratoire propose une grille distincte pour les réponses enregistrées : pertinence, fidélité, couverture, exactitude des citations et absence d’affirmations non supportées. Chaque dimension exige une note explicite de 0 à 4, avec auteur et justification libre. Une valeur absente ne devient pas automatiquement zéro. L’application conserve l’instantané de la réponse et de ses passages. L’auteur est déclaré, sans identité certifiée dans ce mode mono-utilisateur. Cette grille facilite une future annotation humaine ; les données synthétiques des tests sont supprimées après vérification et ne deviennent pas des résultats scientifiques.

## Mesures complémentaires et diversité

`source_character_coverage` mesure l’union des caractères des références couverts par les passages récupérés, divisée par la longueur totale des références. Les recouvrements entre chunks ne sont pas additionnés deux fois. Les références d’un autre document ne peuvent pas devenir pertinentes sur la seule égalité des pages/offsets. Ce contrôle complète les métriques binaires à seuil, sans transformer les références en annotations indépendantes.

Les prochains benchmarks hiérarchiques enregistrent `expansion_ms`, `retrieval_with_expansion_ms`, `seed_context_tokens` et `expanded_context_tokens`, en plus du budget et des couvertures. Les archives antérieures ne sont pas présentées comme ayant mesuré ces nouveaux champs.

Le jeu source-review-diversity-v2 ajoute treize questions sourcées dans des parties auparavant absentes ou peu représentées. Les passages ont été relus par l’agent et les ancres vérifiées ; aucun statut expert indépendant n’est revendiqué. Les résultats historiques continuent de référencer leur propre dataset figé.

## Rapports complets et classement descriptif

Le rapport calcule les meilleurs scores observés dans chaque mode, conserve toutes les égalités et minimise la latence. Un meilleur score descriptif ne signifie pas une supériorité statistiquement démontrée. Les résultats sont aussi regroupés par question_type ; une catégorie absente reste non renseignée, sans classification inventée. L’effet hiérarchique compare les couvertures avant et après expansion dans le budget commun, avec temps et tailles de contexte quand ces champs ont réellement été enregistrés.

À l’issue du contrôleur complet, scripts/write_scientific_results.py produit docs/SCIENTIFIC_RESULTS.md et les rapports JSON/HTML/PDF dans experiments/. Il refuse un corpus partiel et exige les six collections ainsi que leur audit. Ces fichiers ne constituent une preuve qu’après leur génération sur les benchmarks réels. Les tests utilisent uniquement des fixtures explicites dans un dossier temporaire. Les archives scientifiques précédentes sont conservées.

## Extension Hybrid et note /100

Deux configurations supplémentaires réellement évaluées, 65 questions chacune, mêmes références source et index : benchmark c9d51e5c-23e7-4c44-be5e-11e4ff71a0f2. Les six configurations vectorielles historiques sont réutilisées ; D historique reste intact. Note = 100 × (0,35 nDCG@5 + 0,30 Recall@5 + 0,20 Precision@5 + 0,15 MRR), convention explicite. Sans vérité terrain correspondante, pas de note individuelle ; référence historique distincte. Hybrid obtient 54,52 / 57,22 par mode ; intervalles des différences contenant zéro, annotations agent uniquement. Résultats et protocole complets : HYBRID_RAG.md.

## Comparaison individuelle à K variable

Le protocole `source-novelty-question-v1` calcule les métriques par question aux K demandés et évite de compter plusieurs fois une référence retrouvée par des chunks chevauchants. Le classement historique `source-coverage-v3` reste affiché séparément à K=5 et demeure inchangé. La référence d’une variante requiert une confirmation explicite ; aucun gagnant ni score sans annotation correspondante. Voir COMPARISON_AND_GROUNDING.md pour la formule, les limites et le cas réel à K=2.
