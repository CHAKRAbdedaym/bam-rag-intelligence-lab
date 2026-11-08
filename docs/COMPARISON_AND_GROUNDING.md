# Comparaison par question et génération fondée sur les sources

## Génération RAG

Le contexte `bam-fr-grounded-v2` contient uniquement le préfixe des résultats de la stratégie et du mode choisis qui tient dans 4000 tokens du tokenizer E5. Le budget tient compte des blocs structurés et ne tronque pas le texte juridique. Chaque bloc [S1], [S2]… sépare le texte original des métadonnées : IDs du document/chunk, plages de pages, référence juridique, article, partie/section et chemin hiérarchique lorsqu’ils existent. Les champs inconnus ne sont pas inventés. Les métadonnées longues sont plafonnées ; le texte original reste intégral.

Les quatre stratégies gardent leurs résultats propres. Hybrid fournit les passages sélectionnés après RRF, pas une collection autonome. La référence attendue utilisée pour l’évaluation n’est jamais ajoutée au contexte Gemini pour améliorer artificiellement la réponse. La question de suivi peut contenir les anciennes questions utilisateur, jamais les réponses assistant considérées comme sources.

Les instructions demandent une synthèse française, exclusivement fondée sur les passages, avec citations, abstention si les informations sont insuffisantes ou contradictoires, et rappel de l’édition fin 2023. Le contenu documentaire est une donnée, pas une instruction système. Il s’agit de règles et de contrôles, pas d’une garantie absolue contre toutes les hallucinations d’un fournisseur.

`source_map` et `generation_hits` figent les identifiants effectivement sélectionnés pour une réponse. Les contrôles de citations utilisent exclusivement ce sous-ensemble, même si le retrieval retourne davantage de passages. Les anciennes conversations restent lisibles. Les groupes [S1, S2] sont reconnus ; les IDs hors contexte sont signalés et ne deviennent pas des liens valides. La vérification automatique recherche aussi les valeurs numériques absentes des sources citées. Elle ne certifie pas la fidélité sémantique, la couverture de toutes les obligations ou l’absence générale d’affirmations non supportées. Aucune note générative inventée.

En cas de clé absente ou d’erreur Gemini, les sources restent disponibles. Aucune fausse réponse terminée n’est enregistrée. Une erreur commune de quota/authentification/modèle/réseau n’entraîne pas trois autres tentatives de génération en comparaison. La persistance question/réponse demeure atomique après succès.

## Comparaison intelligible

Le laboratoire présente la question et sa configuration figée, une référence attendue lorsqu’elle existe, les métriques par méthode, une conclusion par question, puis les réponses et les détails techniques repliables. La sélection d’une question du dataset remplit son texte. Une variante ne réutilise une référence sélectionnée qu’après confirmation explicite ; les références peuvent être corrigées et validées dans le laboratoire d’évaluation existant. Une association par agent ou une validation déclarée ne deviennent pas une expertise humaine indépendante.

La pertinence repose sur les offsets : un hit couvre au moins 50 % d’un passage de référence du même document. Le premier rang pertinent donne MRR=1/rang. Le rappel compte les références couvertes distinctes. Pour la **question courante**, Precision@K compte les rangs apportant au moins une nouvelle référence ; une répétition par chevauchement n’ajoute pas de gain. Les rangs des doublons ne sont pas effacés. Les références exactement dupliquées sont regroupées.

Note = `100 × (0,35 nDCG@K + 0,30 Recall@K + 0,20 Precision@K + 0,15 MRR)` : pondération conventionnelle, pas probabilité d’exactitude. Le protocole individuel `source-novelty-question-v1` est explicite. Il ne réécrit pas les métriques historiques `source-coverage-v3`, qui distinguent déjà précision par chunk et précision de nouveauté. La comparaison historique reste affichée à K=5, avec ses versions et sa taille de dataset, même si la question utilise K=2. Les deux résultats ne sont pas interchangeables.

Le maximum de la note détermine les meilleures méthodes pour cette question ; toutes les égalités numériques sont conservées. La latence est une information secondaire parmi les ex æquo, jamais un moyen de transformer une égalité de pertinence en victoire scientifique. Si aucun passage attendu n’est retrouvé, aucun gagnant pertinent. Sans référence, aucune note individuelle ni meilleur choix objectif. Le classement global repose exclusivement sur les benchmarks déjà enregistrés ; les meilleures valeurs observées n’établissent pas une supériorité statistique.

## Cas réellement reproduit

Question : « Quel est l’objectif principal de Bank Al-Maghrib ? ». Variante associée explicitement à la référence déjà relue : loi 40-17, article 6, page PDF 21, offsets [1043, 1116[. Les passages bruts et la hiérarchie sont lus dans le cache existant, sans réextraction du PDF.

| Configuration | Fixe | Récursif | Sémantique | Hybride |
|---|---:|---:|---:|---:|
| Baseline K=2 — premier rang pertinent | absent | absent | 2 | 2 |
| Baseline K=2 — note /100 | 0 | 0 | 69,58 | 69,58 |
| Baseline K=5 — premier rang pertinent | 3 | 4 | 2 | 2 |
| Contextualisé K=2 — premier rang pertinent | 1 | 1 | 1 | 1 |
| Contextualisé K=5 — premier rang pertinent | 1 | 1 | 1 | 1 |

Ces valeurs proviennent de nouvelles recherches ciblées, pas de constantes dans l’application. En K=2, une référence unique au rang 2 donne P=0,5 ; R=1 ; MRR=0,5 ; nDCG=1/log2(3) ; note=69,582541375. Calcul indépendant vérifié dans les tests. Les 910 lignes de benchmarks antérieures ne sont pas recalculées ou modifiées. Preuve : `comparison-question-verification.json`.

## Vérification et limites

- 135 tests backend réussis : contextes séparés par méthode/mode, mappage SDK, budget, références absentes/voisines/contradictoires et lois distinctes, suivi, citations, quota, métriques, égalités, variantes et exports. Les réponses simulées sont explicitement identifiées.
- `grounded-contexts-verification.json` : huit combinaisons réellement interrogées dans Qdrant, PostgreSQL/Redis réels, SDK simulé inspecté, mapping sauvegardé puis relu ; nettoyage des seules conversations synthétiques.
- Chromium : comparaison libre/dataset/variante, Baseline et Contextualized à K=2/5, références et conclusion, historique distinct, exports JSON/CSV/HTML/PDF, quatre réponses simulées et indisponibilité, responsive 1440/768/390. Douze contrôles, aucune exception JavaScript. Les quatre historiques ont été rejoués avec SQL et sources réels, génération simulée.
- Typecheck, lint et build réussis, une construction des images modifiées ; aucune réindexation, réinstallation ou reconstruction d’embeddings du corpus.
- Un seul appel Gemini réel supplémentaire, modèle 3.6 Flash sur le projet Free confirmé : « L’objectif principal de Bank Al-Maghrib est de maintenir la stabilité des prix [S2]. » S2 correspond au chunk transmis, loi 40-17/article 6/page 21. Streaming, citation PDF et lecture SQL après sauvegarde vérifiés. Les assertions de réouverture ont ensuite rencontré deux titres identiques ; le sélecteur QA a été corrigé. Avant le recontrôle, une requête DELETE via le frontend a supprimé la conversation. Aucune restauration de suppression ni nouvel appel fournisseur ; réouverture validée séparément sur les quatre historiques avec données synthétiques. Durée et nombre de fragments non conservés : non inventés.

Preuves : `browser-comparison-grounding.json`, `browser-grounded-gemini-real-check.json`, `hybrid-history-check.json`, rapports et captures associés. Les annotations restent relues par agent ; la prudence sur les cas insuffisants est testée par fixtures, pas certifiée sur toutes les sorties futures du modèle. Aucun push GitHub.
