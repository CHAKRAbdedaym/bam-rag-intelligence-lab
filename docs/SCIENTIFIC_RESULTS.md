# Résultats scientifiques — corpus complet BAM

Calcul réel du 2026-11-08T14:19:05.250565+00:00. Édition fin 2023, 1268 pages ; aucun appel Gemini dans ces expériences.

Jeu figé : 65 questions positives, Top-K 5, embeddings identiques et collections versionnées. Les références sont relues par un agent et vérifiées par offsets ; aucune annotation humaine indépendante n’est revendiquée. Les défis sans réponse ne figurent pas dans ces métriques positives.

A/B/C : `a4fb4e73-26a3-4c76-ab77-664933344ee7`. D : `880a6130-e19b-4840-a46e-e46e0f11f042`. A et B comparent les méthodes au sein de chaque mode ; C compare les deux modes à méthode constante. Ces analyses partagent les mêmes mesures vectorielles ; ce ne sont pas trois jeux de résultats indépendants.

## Mesures A/B/C

| Méthode | Mode | Précision@K | Rappel@K | MRR | nDCG@K | Hit Rate | Couverture caractères | Latence ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Fixe | Original | 0.1385 | 0.6769 | 0.5910 | 0.6140 | 0.6769 | 0.6731 | 31.2701 |
| Fixe | Enrichi | 0.1477 | 0.7231 | 0.5633 | 0.6027 | 0.7231 | 0.7193 | 22.4687 |
| Récursif | Original | 0.1415 | 0.6923 | 0.6013 | 0.6257 | 0.6923 | 0.6881 | 15.6996 |
| Récursif | Enrichi | 0.1508 | 0.7385 | 0.5767 | 0.6176 | 0.7385 | 0.7343 | 16.6859 |
| Sémantique | Original | 0.1415 | 0.6923 | 0.5844 | 0.6125 | 0.6923 | 0.6885 | 15.7677 |
| Sémantique | Enrichi | 0.1508 | 0.7385 | 0.6082 | 0.6402 | 0.7385 | 0.7346 | 17.4096 |

## Meilleurs scores observés et limites

- Original — Précision@K : Récursif, Sémantique, 0.1415. Classement descriptif.
- Original — Rappel@K : Récursif, Sémantique, 0.6923. Classement descriptif.
- Original — MRR : Récursif, 0.6013. Classement descriptif.
- Original — nDCG@K : Récursif, 0.6257. Classement descriptif.
- Original — Taux de succès : Récursif, Sémantique, 0.6923. Classement descriptif.
- Original — Couverture des caractères source : Sémantique, 0.6885. Classement descriptif.
- Original — Latence (ms) : Récursif, 15.6996. Classement descriptif.
- Enrichi — Précision@K : Récursif, Sémantique, 0.1508. Classement descriptif.
- Enrichi — Rappel@K : Récursif, Sémantique, 0.7385. Classement descriptif.
- Enrichi — MRR : Sémantique, 0.6082. Classement descriptif.
- Enrichi — nDCG@K : Sémantique, 0.6402. Classement descriptif.
- Enrichi — Taux de succès : Récursif, Sémantique, 0.7385. Classement descriptif.
- Enrichi — Couverture des caractères source : Sémantique, 0.7346. Classement descriptif.
- Enrichi — Latence (ms) : Récursif, 16.6859. Classement descriptif.

## Effet de la contextualisation

- Fixe : différence MRR Original moins Enrichi = 0.0277, intervalle bootstrap descriptif à 95 % [-0.0831, 0.1277].
- Récursif : différence MRR Original moins Enrichi = 0.0246, intervalle bootstrap descriptif à 95 % [-0.0792, 0.1249].
- Sémantique : différence MRR Original moins Enrichi = -0.0238, intervalle bootstrap descriptif à 95 % [-0.1136, 0.0656].

## Expérience D — parents et voisins

Budget commun : 2500 tokens. Les graines sont tronquées au budget avant comparaison ; le rang vectoriel reste inchangé. La couverture étendue est comparée à celle des graines, sans assimiler les nouveaux passages à de nouveaux rangs vectoriels.
- Fixe / Original : variation de couverture 0.0308, expansion 1107.46 ms, contexte initial 1581.8 tokens, étendu 2282.9 tokens.
- Fixe / Enrichi : variation de couverture 0.0000, expansion 1148.86 ms, contexte initial 1548.8 tokens, étendu 2254.9 tokens.
- Récursif / Original : variation de couverture 0.0154, expansion 1103.93 ms, contexte initial 1448.3 tokens, étendu 2287.3 tokens.
- Récursif / Enrichi : variation de couverture 0.0154, expansion 1049.98 ms, contexte initial 1477.2 tokens, étendu 2282.2 tokens.
- Sémantique / Original : variation de couverture 0.0154, expansion 1083.69 ms, contexte initial 1529.6 tokens, étendu 2288.6 tokens.
- Sémantique / Enrichi : variation de couverture 0.0000, expansion 1105.68 ms, contexte initial 1513.6 tokens, étendu 2272.8 tokens.

## Coût d’indexation et provenance

| Méthode | Mode | Chunks | Indexation mesurée (s) | Découpage mesuré (s) | Vecteurs float32 logiques (octets) | Payload JSON logique (octets) |
|---|---|---:|---:|---:|---:|---:|
| Fixe | Original | 4565 | 72.31 | 34.33 | 14023680 | 18186826 |
| Fixe | Enrichi | 4565 | 1209.19 | 35.21 | 14023680 | 18186826 |
| Récursif | Original | 4635 | 112.42 | 35.06 | 14238720 | 18386700 |
| Récursif | Enrichi | 4635 | 1080.59 | 31.66 | 14238720 | 18386700 |
| Sémantique | Original | 4853 | 750.01 | 234.65 | 14908416 | 18532403 |
| Sémantique | Enrichi | 4853 | 826.57 | 234.65 | 14908416 | 18532403 |

Les durées reflètent le cache partagé et les reprises ; elles ne constituent pas un benchmark à froid. Le stockage logique exclut HNSW, WAL, compression et allocation disque. Les tailles détaillées et statistiques par type de question figurent dans les exports JSON/HTML/PDF.

## Conclusion académique

Résultat non concluant pour une supériorité générale : échantillon non représentatif et comparaisons multiples non corrigées.

Les tableaux indiquent quelle méthode obtient le meilleur score sur le jeu disponible, selon la métrique et le mode. Ils ne suffisent pas à établir un gagnant universel pour le droit bancaire : références sans revue humaine indépendante, répartition inégale entre parties, absence de test négatif validé et intervalles sans correction des comparaisons multiples. La fidélité des réponses générées est une question distincte, non évaluée par ces seuls scores de retrieval.
