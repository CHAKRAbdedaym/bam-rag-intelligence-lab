# Pipeline RAG
PyMuPDF extrait le texte trié et les blocs par page. La représentation brute est conservée ; aucun nettoyage destructif n'est appliqué. Les offsets `[start,end)` référencent exactement ce texte extrait, pas les octets PDF.
La hiérarchie est heuristique et annonce une confiance de 0,7, non calibrée. Aucune validation du corpus complet n'est présumée. Les chunks peuvent traverser les pages. Leur texte est reconstruit exactement par concaténation des intervalles source, sans caractère ajouté.
L'indexation construit six collections isolées, versionnées par empreinte du document, limite de pages, méthode, mode et modèle. Upsert avec identifiants stables ; une relance identique ne duplique pas les points.
E5 reçoit les préfixes `query:` et `passage:` et des vecteurs normalisés. Recherche cosinus. Les entrées longues sont vectorisées par fenêtres bornées au modèle puis moyenne normalisée. Le cache est lié au modèle, à sa révision et au texte. Le budget génératif est commun et exprimé explicitement dans le tokenizer d’embeddings ; les passages sont sélectionnés entiers.
Le retrieval hiérarchique dispose d'une route séparée ajoutant parents et voisins aux résultats vectoriels, sans remplacer leur classement.
Gemini reçoit un prompt système français, la question et des sources numérotées. Les citations hors plage sont signalées, mais le support sémantique des affirmations n'est pas encore vérifié.

## Publication cohérente et reprise

Une collection en cours de construction ne remplace pas silencieusement une collection active. L’application publie une cohorte de six collections prêtes partageant document, pages, modèle/révision, dimension, politiques et paramètres. Les recherches expérimentales fixent explicitement la collection. Les index anciens restent disponibles comme archives et ne sont pas mélangés au nouveau périmètre.

La reprise conserve un index déclaré prêt seulement après contrôle du compte exact de points dans Qdrant. Les embeddings persistants sont validés (forme, type, valeurs finies, norme) ; une entrée corrompue est mise à l’écart et recalculée avec le modèle réel. L’écriture synchronise le fichier avant renommage atomique. Une reprise réutilisant ce cache ne mesure pas une construction à froid.

La vérification finale parcourt tous les passages de la cohorte, reconstruit leur texte et calcule l’union des plages source. Les octets logiques mesurés et les pages sans chunks sont conservés dans les audits ; ils ne remplacent pas un contrôle humain de l’interprétation juridique des métadonnées.

## Vue de lecture avec provenance

`preprocessing.reading_view` produit un texte de lecture distinct du texte brut et une plage source pour chaque caractère produit. Les espaces insécables, espaces fines et tabulations deviennent des espaces ; les répétitions d’espaces sont réduites ; CRLF devient LF ; les tirets discrétionnaires sont retirés et leur position enregistrée. Les césures contenant un vrai tiret restent intactes car leur correction pourrait changer une référence juridique. Les marges répétées sont détectées par fréquence sur les lignes initiales/finales et seulement signalées. Cette heuristique peut signaler une ligne juridique répétée : elle ne déclenche donc aucune suppression automatique.

La vue est consultable dans l’explorateur et via `/api/v1/documents/reading-view/{page}`. Les index actuels continuent d’utiliser les passages originaux traçables, ce choix étant consigné dans l’interface. Une expérience sur le texte normalisé nécessiterait des index et un protocole versionnés distincts ; aucun effet sur la qualité du retrieval n’est revendiqué sans cette expérience.

## Quatrième stratégie de retrieval

Hybrid interroge les trois segmentations du même mode, fusionne les rangs (RRF k=60), regroupe les passages source substantiellement équivalents, sélectionne Top-K sous 4000 tokens et conserve toute la provenance. Les textes originaux et les index ne changent pas. Ce n’est pas un nouveau chunker. Les recherches originales restent distinctes. Voir HYBRID_RAG.md.

## Contexte génératif version 2

`grounding.py` construit les blocs structurés `bam-fr-grounded-v2`, sépare métadonnées et texte original, mesure leur budget et fige source_map/generation_hits. Les contrôles utilisent ce seul sous-ensemble, pas tous les hits retrouvés. Les références d’évaluation ne sont jamais injectées au modèle. Les erreurs conservent le retrieval ; la qualité générative reste une estimation distincte du score de recherche. Détails : COMPARISON_AND_GROUNDING.md.
