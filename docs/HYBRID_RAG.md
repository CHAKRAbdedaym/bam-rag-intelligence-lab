# Hybrid RAG, scores et historique

Hybrid est un **ensemble de retrieval**, pas un quatrième algorithme de découpage. Les trois chunkers et leurs six index restent inchangés. Il utilise les collections actives fixe/récursive/sémantique du même mode, après contrôle du corpus, modèle/révision, dimension et versions. Une collection manquante produit une erreur explicite, sans repli silencieux. Aucun nouvel index physique.

Une seule embedding de question est calculée et réutilisée pour trois recherches Top-K. Les listes sont fusionnées par **RRF = Σ poids_m / (60 + rang_m)**. Le service `hybrid.search` expose `rrf_k` et `weights` ; les valeurs initiales sont 60 et trois poids de 1. La politique figée `rrf-source-v1` est enregistrée dans les expériences. Les rangs commencent à 1 ; plusieurs chunks équivalents d’une même méthode ne donnent qu’un vote, celui du meilleur rang.

Deux passages sont regroupés si leur document est identique, leurs identifiants juridiques/articles connus ne se contredisent pas, et leur intersection d’offsets couvre au moins **70 % de la longueur du plus long passage**. Les intervalles sont réunis par page. Les groupes sont ancrés sur un représentant déterministe, sans fermeture transitive qui fusionnerait progressivement tout un article. Ordre des représentants : liste fixe, récursive, sémantique, puis rang. Tri final : RRF décroissant puis ID stable. Le texte, les offsets et la hiérarchie du représentant sont conservés, sans concaténation juridique artificielle. La provenance conserve tous les IDs, méthodes, rangs, scores cosinus et offsets des contributeurs.

La sélection finale retire les passages substantiellement redondants et conserve au plus Top-K résultats, dans un budget de 4000 tokens du modèle d’embeddings (16 tokens de préfixe par passage). Des passages complémentaires d’un même article restent possibles. La génération réutilise le pipeline Gemini existant et son budget commun. Le score RRF n’est ni une probabilité ni une note /100.

## Score expérimental

`100 × (0,35 × nDCG@5 + 0,30 × Recall@5 + 0,20 × Precision@5 + 0,15 × MRR)`.

Convention explicite, poids paramétrables dans le service de calcul ; pas une norme universelle. Les métriques sont les mêmes mesures par passages source que les expériences historiques, jamais des pourcentages issus des cosinus. Le score individuel exige une correspondance exacte de la question avec une entrée validée et documentée du dataset, le bon document et Top-K 5. Sinon il est absent, avec une explication française. La référence historique est présentée séparément. Les annotations sont **relues par agent, sans validation humaine indépendante**.

Le classement historique n’associe que des benchmarks vectoriels Top-K 5, métriques source-coverage-v3, mêmes questions/références et collections actives. Il privilégie le dataset compatible le plus complet. L’API `/api/v1/scientific-scores` expose les huit configurations lorsqu’elles sont disponibles. L’expansion hiérarchique des trois méthodes reste distincte ; une demande d’expérience Hybrid + expansion est refusée explicitement.

## Mesures réelles

65 questions, mêmes références et embeddings E5 768. Benchmark ajouté : `c9d51e5c-23e7-4c44-be5e-11e4ff71a0f2`, job `69da459a-d4b0-48c9-a6f4-27a7ddeea30f`. **130 nouvelles recherches évaluées**, 65 par mode ; les 780 mesures historiques ne sont pas relancées ni modifiées. La fusion effectue trois recherches par question/configuration, à partir des index existants.

| Méthode | Baseline /100 | Contextualisé /100 |
|---|---:|---:|
| Fixe | 53,43 | 54,19 |
| Récursif | 54,52 | 55,44 |
| Sémantique | 53,80 | 56,70 |
| Hybride | 54,52 | 57,22 |

Hybrid Baseline : MRR 0,6013 ; rappel 0,6923 ; précision 0,1415 ; nDCG 0,6257 ; latence moyenne 69,69 ms. Hybrid enrichi : MRR 0,6205 ; rappel 0,7385 ; précision 0,1508 ; nDCG 0,6497 ; latence moyenne 57,88 ms. Les latences historiques des trois autres méthodes proviennent d’une autre exécution et ne constituent pas un benchmark matériel simultané.

Meilleure note observée enrichie : Hybrid, +0,515 point sur le sémantique. Baseline : égalité moyenne Hybrid/récursif. Bootstrap apparié de 2000 rééchantillonnages, seed 2026 : différences de note IC95 % [-1,256 ; 1,256] en baseline ; [-1,910 ; 2,922] en enrichi. Les intervalles contiennent zéro : **aucune supériorité générale établie**. Ces intervalles restent exploratoires, sans correction de comparaisons multiples.

Preuves : hybrid-benchmark-verification.json (hashes historiques inchangés, mêmes collections/dataset), hybrid-score-ranking.json/CSV, hybrid-independent-audit.json (six métriques et RRF recalculés sur les 130 nouvelles lignes).

## Historique corrigé

Bug reproduit avant correction dans Chromium : « Nouvelle conversation » ne créait aucune ligne PostgreSQL et conservait le brouillon précédent. Le mode n’était pas persisté comme métadonnée conversation/message ; les listes reposaient sur l’ordre de création, et la navigation restait possible pendant une réponse asynchrone.

Correction ciblée, sans nouvelle base : création immédiate, remise à zéro de la question/réponse/sources/erreur/sélection ; mode par conversation et message ; restauration du mode et des citations ; updated_at et tri par dernière activité ; mise à jour immédiate de la liste, y compris si la première génération échoue ; navigation et actions de conversation désactivées pendant le traitement. Les anciennes conversations restent lisibles, avec déduction du mode depuis leur dernière source lorsque disponible.

Politique d’échec : la conversation vide existe, le brouillon reste visible ; le couple utilisateur/assistant n’est enregistré qu’après réussite complète. Aucun message partiel n’est présenté comme terminé en base. Un échec n’efface pas les échanges précédents. Les réponses assistant ne deviennent pas des sources de recherche.

Tests : 108 tests backend, typecheck/build Next.js, scripts Chromium `check_hybrid_history.py` (quatre méthodes, vrais PostgreSQL/Redis/Qdrant, génération simulée), `browser_hybrid_check.py` (deux modes, quatre stratégies, scores connus/inconnus, responsive), régression `browser_rag_check.py`. Toutes les conversations synthétiques sont supprimées. Un unique appel RAG Hybrid réel a ensuite été effectué sur le projet Free confirmé : gemini-3.6-flash, réponse française en 7,797 s, citation [S2] vers la loi 40-17/article 6/page PDF 21, cinq événements NDJSON, persistance et réouverture vérifiées. Preuve séparée : browser-gemini-hybrid-real-check.json. Les tests de persistance restent explicitement simulés et les benchmarks n’appellent jamais Gemini.
