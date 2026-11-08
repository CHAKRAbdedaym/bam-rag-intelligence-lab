# Les trois algorithmes de découpage

## Entrée commune et provenance

Les méthodes reçoivent le même texte brut extrait par PyMuPDF, le même ordre de pages et les mêmes frontières juridiques détectées. Les pages sont concaténées sans ajout de caractères. Les frontières d’articles et de textes juridiques divisent cette entrée en unités communes avant l’application du chunker. Les petits articles peuvent donc produire exactement le même chunk dans plusieurs méthodes : ce résultat n’indique pas que les algorithmes seraient identiques.

Le tokenizer rapide du modèle E5, à la révision figée de l’expérience, fournit les offsets des tokens. Une taille en tokens ne correspond pas à une taille en mots. Les offsets des chunks sont convertis en listes de plages page/start/end ; la concaténation de ces plages reconstitue exactement source_text. Le graphe tokenizer.json est chargé sans charger les poids du modèle pour les découpages fixe et récursif. Sa parité avec AutoTokenizer a été contrôlée sur des passages français.

## Découpage fixe

Paramètres initiaux : taille 500 tokens, chevauchement 100. Une fenêtre avance de taille moins chevauchement, soit 400 tokens. La dernière fenêtre s’arrête au dernier token disponible, sans créer une fenêtre supplémentaire lorsque le texte est déjà entièrement couvert.

```text
pour i = 0, 400, 800, ... :
    fin = min(i + 500, nombre de tokens)
    produire le texte entre le début du token i et la fin du token fin-1
    arrêter si fin atteint le dernier token
```

Avantages : déterminisme, coût de découpage faible, contrôle direct de la taille et du recouvrement. Limites : une phrase ou une obligation peut être coupée à l’intérieur d’une unité juridique ; le chevauchement augmente le stockage et peut créer des résultats redondants. Une nouvelle tokenisation du fragment isolé peut différer légèrement de celle du texte complet : la valeur cible n’est pas une garantie de longueur Unicode ni de nombre de mots.

## Découpage récursif à séparateurs hiérarchisés

La même fenêtre maximale est utilisée. Avant de la fermer, le chunker cherche une frontière dans sa seconde moitié, par ordre : double retour à la ligne, retour simple, point suivi d’espace, point-virgule suivi d’espace, espace. Il sélectionne la dernière occurrence du premier séparateur admissible et convertit cette position en frontière de tokens. Sans séparateur approprié, il conserve la limite fixe. Le début suivant recule du chevauchement configuré, avec une garde assurant une progression d’au moins un token.

Cette implémentation explicite applique une priorité de séparateurs ; elle n’est pas une chaîne LangChain opaque. Les frontières juridiques détectées agissent en amont. Les titres non détectés et la mise en page imparfaite d’un PDF peuvent dégrader le bénéfice des séparateurs. Cette méthode préserve mieux certaines phrases, avec des tailles plus variables et sans garantie de cohérence sémantique.

## Découpage sémantique

Le texte de chaque unité juridique est segmenté par une expression régulière de phrases : unités terminées par point, point d’exclamation ou d’interrogation. Ces unités sont encodées réellement avec le modèle local. Pour une fenêtre de contexte supérieure à un, la moyenne des vecteurs de phrases suivantes est renormalisée avant comparaison. Deux vecteurs normalisés sont comparés par leur produit scalaire, équivalent à la similarité cosinus.

Le chunk est fermé si la taille cible est atteinte, si une rupture est détectée après la taille minimale, ou à la fin de l’unité. Une rupture correspond à une similarité entre unités voisines inférieure au seuil. Un segment trop long est ensuite borné par les fenêtres du découpage fixe, avec le chevauchement configuré. Entre deux segments sémantiques déjà séparés, aucun chevauchement supplémentaire n’est imposé.

| Paramètre | Valeur initiale | Effet |
|---|---:|---|
| Taille cible/maximale de fenêtre | 500 tokens | Borne le contexte de chaque chunk |
| Taille minimale avant rupture | 100 tokens | Évite certaines coupures trop courtes |
| Seuil de similarité | 0,72 | Une valeur plus élevée peut provoquer davantage de coupures |
| Fenêtre de phrases | 1 | Aucun lissage entre plusieurs phrases au réglage initial |
| Chevauchement de repli | 100 tokens | Concerne le redécoupage des segments trop longs |

Les reliquats courts sont conservés : aucune obligation n’est supprimée pour satisfaire une taille minimale. Le découpage peut être coûteux car toutes les phrases doivent être vectorisées ; le cache persistant évite de recalculer les embeddings identiques lors d’une reprise.

La segmentation par ponctuation peut mal interpréter des abréviations, numéros ou tableaux. La similarité de phrases n’est pas une compréhension du droit ; les articles voisins peuvent être lexicalement proches et juridiquement distincts. Le seuil initial n’a pas été optimisé sur un jeu de validation indépendant. Le découpage sémantique ne reçoit donc aucune présomption de supériorité.

## Ce qui varie dans les expériences

A compare les frontières produites par les trois méthodes sur le texte original. B compare les mêmes méthodes avec un préfixe contextuel vérifié. C mesure l’effet de ce préfixe à méthode constante. L’enrichissement ne redécoupe pas les passages et ne modifie pas source_text. D étudie séparément l’ajout de parents et de voisins après recherche vectorielle, dans un budget de contexte commun.

Les versions de corpus, de hiérarchie, de découpage, de modèle et les paramètres sont enregistrés avec chaque collection. Toute modification du texte indexé ou de la politique d’embeddings nécessite une nouvelle version ; les anciens benchmarks conservent leurs références. Les métriques et leurs limites sont décrites dans EVALUATION.md.
