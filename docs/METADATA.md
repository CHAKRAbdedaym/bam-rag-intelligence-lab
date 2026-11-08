# Métadonnées hiérarchiques et contextuelles

## Structure persistée

Les nœuds documentaires sont conservés dans PostgreSQL, dans les enregistrements de type node : identifiant, document, type, titre, référence juridique lorsqu’elle est détectée, parent_id, niveau, page_start/page_end, offset/offset_end, chemin et confiance. Les niveaux expriment l’ordre hiérarchique ; des niveaux manquants ne sont pas inventés. Une section située dans une loi peut être descendante de ce texte, au lieu d’être placée au-dessus de toutes les lois.

Les parties principales sont repérées par les titres récurrents du recueil. Les en-têtes légaux exigent une référence numérique pour réduire les faux positifs dans le corps. Les articles utilisent également les libellés typographiques extraits du PDF pour distinguer numéro d’article et note en exposant. Lorsqu’un dahir indique explicitement promulguer une loi, un nœud de loi enfant peut être créé à partir de cette mention effectivement présente.

Les IDs d’articles incluent le document, la page et la position de détection : deux « Article 6 » de textes différents ne fusionnent pas. Les parties ont une identité stable liée au document et à leur numéro. Cette structure est heuristique ; les valeurs de confiance indiquent une règle de détection, sans probabilité calibrée ni certification juridique. La cohérence des liens peut être vérifiée automatiquement ; la justesse de toutes les interprétations exige une revue humaine.

## Métadonnées des chunks

| Ensemble | Champs principaux | Origine |
|---|---|---|
| Document | document_id, corpus_version | Empreinte du PDF fourni et édition fin 2023 |
| Partie | part_id, part_title | Ancêtre de type partie |
| Section | section_id, section_title | Ancêtre de type section |
| Sous-section | subsection_id, subsection_title | Ancêtre de type sous-section |
| Texte juridique | legal_text_id, legal_text_type, legal_text_title, legal_text_reference | Ancêtre légal le plus proche |
| Article | article_number | Ancêtre de type article |
| Relations | parent_id, hierarchy_path | Dernier nœud détecté applicable et chaîne de parents |
| Provenance | pdf_page_start, pdf_page_end, source_offsets | Plages exactes du texte brut extrait |
| Découpage | method, chunk_position, tokens | Algorithme et position dans son index |

Les champs non détectés sont nuls ; une référence manquante n’est pas reconstruite par Gemini. Les champs de partie/section/texte/article sont effectivement dénormalisés dans les payloads Qdrant afin de permettre filtrage et inspection. La continuité multipage utilise plusieurs plages source, sans ajout artificiel de saut de ligne entre pages.

## ContextEnricher

Chaque chunk conserve séparément source_text, context_description, preceding_context, following_context, contextualized_text et metadata_confidence. Le préfixe contextuel est le chemin des titres détectés, borné à 600 caractères. Les extraits voisins sont conservés séparément, sur 200 caractères de chaque côté ; ils ne sont pas tous ajoutés à l’embedding par défaut.

```text
context_description = chemin hiérarchique détecté et borné
contextualized_text = context_description + saut de ligne + source_text
```

Le texte d’origine n’est pas réécrit. Baseline encode source_text ; Contextualized encode contextualized_text. Les deux collections d’une méthode partagent les mêmes passages source et leurs frontières. L’enrichissement est local, déterministe et indépendant de Gemini. Un titre détecté à tort peut introduire un contexte inadapté : l’audit de cohérence ne remplace pas la revue de la détection elle-même.

## Exploitation

La recherche de référence est vectorielle, avec filtres explicites par les champs disponibles. La récupération hiérarchique constitue une route distincte : elle ajoute des passages parents ou des voisins de chunk_position sous budget de tokens, en conservant le classement des graines. Les passages parents viennent de la structure PostgreSQL et du texte extrait ; les voisins sont lus dans la collection de la méthode choisie. Une expansion ne devient pas un nouveau résultat vectoriel classé.

Le chatbot et le microscope affichent les textes, pages, références et chemins. Les coordonnées de blocs sont extraites mais aucun surlignage PDF précis n’est simulé. Les offsets référencent les caractères du texte PyMuPDF, et non les octets du fichier PDF ni des rectangles de rendu. La vue de lecture normalisée possède son propre mapping ; elle ne change pas silencieusement les textes des index existants.

## Audit exhaustif

scripts/audit_real_provenance.py parcourt tous les points de la cohorte sélectionnée, par lots. Il vérifie identité, document, méthode, édition, bornes des plages, pages de début/fin, reconstruction exacte, chaîne de parents persistée sans cycle, références légales et numéro d’article cohérents avec les ancêtres, contexte déterministe exact, dimension et similarité cosinus Qdrant. Il vérifie aussi l’union des plages pour détecter les caractères alphanumériques source oubliés par tous les chunks ; un tel oubli fait échouer l’audit.

Sur les six collections de 30 pages, l’audit initial couvre 472 chunks sans omission alphanumérique. Le contrôle renforcé des quatre collections fixes/récursives complètes couvre 18400 chunks ; preuves dans provenance-audit-recovery.json. Le corpus complet à six configurations doit disposer de son propre artefact avant validation globale.

Les volumes UTF-8 des textes avec chevauchement et des payloads JSON sont réellement additionnés. Le volume logique des vecteurs float32 vaut nombre de points × dimension × 4 octets. Ces mesures excluent HNSW, WAL, compression et allocation disque ; elles ne sont ni un coût facturé ni une mesure d’espace disque réel.
