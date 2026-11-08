# Présenter et interpréter le laboratoire BAM

Le corpus est le recueil fourni, édition fin 2023. Les pages affichées sont celles du fichier PDF. Une réponse ne permet pas d’affirmer que le droit est resté inchangé depuis cette édition.

## Trois découpages sur une même source

Le découpage fixe suit des fenêtres de tokens, avec une zone de chevauchement. Un token est une unité du tokenizer du modèle, pas nécessairement un mot. Il offre un contrôle simple de la taille, mais peut séparer une explication de l’obligation qu’elle précise.

Le découpage récursif cherche une frontière de paragraphe ou de phrase avant de recourir aux espaces puis aux limites de tokens. Il conserve davantage d’unités de lecture, au prix de tailles moins uniformes. Les frontières juridiques détectées sont utilisées pour les trois méthodes : leur apport ne doit donc pas être attribué uniquement au récursif.

Le découpage sémantique vectorise les phrases et compare la similarité de phrases voisines. Une baisse suffisante peut déclencher une frontière, sous contraintes de tailles minimale et maximale. Le seuil est un paramètre expérimental : un seuil différent peut changer le résultat. Les phrases juridiques et leurs abréviations restent difficiles à segmenter automatiquement. L’usage d’embeddings ne démontre pas une supériorité du découpage sémantique.

## Hiérarchie et contexte

La hiérarchie décrit l’appartenance d’un passage : document, partie, section, texte légal, article. Un article 6 de la loi 40-17 n’est pas l’article 6 d’une autre loi. Les identifiants et parents servent à éviter cette confusion. La détection reste heuristique, avec champs inconnus nuls et confiance non calibrée ; elle ne remplace pas une revue juridique.

L’enrichissement contextuel ajoute au texte d’embedding un préfixe court provenant des titres et références détectés. Il ne modifie pas le passage original. Il peut améliorer la compréhension d’un passage isolé ; sur un passage court, son poids peut aussi devenir excessif. Le mode baseline vectorise le passage original ; le mode contextualized vectorise sa version enrichie. Les frontières restent les mêmes à méthode identique.

Le découpage sémantique décide **où couper**. L’enrichissement contextuel décide **quel contexte vérifié ajouter à la représentation**. La recherche hiérarchique ajoute des parents ou voisins **après la recherche vectorielle**, sous un budget explicite. Ces trois opérations doivent être évaluées séparément.

## Embeddings et Qdrant

Le modèle local E5 multilingue produit des vecteurs de dimension 768. Requêtes et passages reçoivent les préfixes prévus par le modèle. Les entrées longues sont traitées en fenêtres, puis leurs vecteurs sont moyennés et normalisés selon la politique versionnée du projet. Qdrant recherche les vecteurs proches selon la similarité cosinus, dans une collection compatible et avec les filtres demandés.

Une similarité élevée mesure une proximité vectorielle. Elle ne garantit ni la pertinence juridique ni l’exactitude d’une réponse. Les six collections et leur modèle/révision sont figés dans chaque expérience. Les sources sont traçables par pages et offsets ; leur reconstruction est vérifiée indépendamment du score.

## Réponse Gemini et contrôle des sources

Gemini reçoit la question, les passages retenus et leurs identifiants S1, S2, etc. Le prompt exige une réponse française fondée sur ce contexte et le signalement des informations absentes. Le texte documentaire est fourni comme donnée, sans pouvoir remplacer les instructions système. Les réponses précédentes de l’assistant ne deviennent pas des sources juridiques ; les dernières questions utilisateur contribuent au contexte de recherche.

Une citation doit désigner une source effectivement fournie au modèle. Le système contrôle les identifiants et signale certains nombres non retrouvés dans les passages cités. Ce contrôle ne prouve pas que chaque affirmation est soutenue : une lecture humaine reste nécessaire, et la grille déclarative d’évaluation des réponses permet de noter séparément fidélité, pertinence, couverture, citations et affirmations non supportées.

La disponibilité d’un modèle et l’acceptation d’une clé ne prouvent pas qu’un appel génératif est gratuit ni qu’une génération a réussi. Les preuves de test réel et les tests simulés sont indiqués distinctement dans FINAL_VERIFICATION.md.

## Comparaison équitable

A compare les trois découpages baseline. B fait la même comparaison avec enrichissement. C compare les deux modes pour un même découpage. D étudie les parents/voisins avec un budget commun. Le document, les questions, le modèle, le Top-K, les critères de pertinence et les versions des index doivent rester constants.

Les références sont des intervalles de texte source communs aux méthodes, pas des identifiants de chunks. La précision compte les chunks distincts pertinents ; le rappel compte les références distinctes retrouvées. La précision non redondante et la couverture de caractères mesurent d’autres propriétés. MRR privilégie le premier résultat pertinent ; nDCG examine la répartition des gains non redondants dans le classement. Les définitions exactes sont dans EVALUATION.md.

Les temps de recherche, d’expansion et la taille du contexte doivent être considérés ensemble. Les durées de construction utilisent un cache partagé et ne sont pas des mesures à froid. Les octets logiques des payloads et vecteurs ne correspondent pas à l’occupation disque totale.

## Déterminer la meilleure méthode

Comparer d’abord les métriques enregistrées sur les mêmes questions, puis les échecs et les compromis de taille, vitesse et couverture. Examiner les différences appariées et leur incertitude. Les intervalles bootstrap du projet sont descriptifs ; les comparaisons multiples ne sont pas corrigées. Une différence sur un petit jeu déséquilibré ne justifie pas une conclusion générale sur tout le recueil.

Les références relues par l’agent ne sont pas des annotations expertes indépendantes. Les questions hors périmètre ou ambiguës ne deviennent pas des négatifs certifiés par simple absence de référence. Tant que les six index complets et leurs benchmarks ne sont pas validés, la réponse générale à « quelle méthode est la meilleure ? » reste **non concluante**. Les résultats locaux peuvent être décrits avec leur périmètre exact, sans inventer de gagnant global.
