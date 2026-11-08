"""Passages relus dans l'extraction du PDF fourni. Validation par revue agent, jamais humaine revendiquée."""

import json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import db, rag
from app.services import pdf, DATA

pages = json.loads((DATA / "processed" / "pages.json").read_text())
# Chaque ancre est un passage effectivement inspecté, pas une référence proposée par retrieval.
items = [
    (1, "À quelle date le recueil est-il mis à jour ?", "Mis à jour à fin 2023"),
    (
        21,
        "Dans le statut de Bank Al-Maghrib, où se trouve le siège de la Banque ?",
        "Le siège de la Banque est à Rabat.",
    ),
    (
        21,
        "Selon le statut, où la Banque peut-elle établir des succursales et agences ?",
        "La Banque établit des succursales et agences où elle le juge nécessaire.",
    ),
    (
        21,
        "Quel privilège la Banque exerce-t-elle sur les billets et pièces ayant cours légal ?",
        "La Banque exerce le privilège",
        "territoire du Royaume.",
    ),
    (
        21,
        "Quel est l’objectif principal de Bank Al-Maghrib dans le statut ?",
        "L’objectif principal de la Banque est de maintenir la stabilité des prix.",
    ),
    (
        21,
        "Selon l’article 7 du statut, quel est le rôle de la Banque sur le marché monétaire ?",
        "La Banque intervient sur le marché monétaire",
        "assure son contrôle.",
    ),
    (
        21,
        "Quelle mission de surveillance bancaire est décrite à l’article 8 du statut ?",
        "La Banque s’assure du bon fonctionnement du système bancaire",
        "assimilés.",
    ),
    (
        21,
        "Selon l’article 9 du statut, quelles propriétés des systèmes de paiement la Banque doit-elle surveiller ?",
        "La Banque prend toutes mesures",
        "normes qui leur sont applicables.",
    ),
    (
        25,
        "Quel organe fixe le taux d’intérêt des opérations de la Banque sur le marché monétaire ?",
        "Section première. - Organe d’administration : le conseil",
        "sur le marché monétaire ;",
    ),
    (
        25,
        "Le conseil intervient-il dans la fixation du ratio et de la rémunération des réserves obligatoires ?",
        "arrête le ratio, l’assiette de calcul et la rémunération des réserves",
        "présente loi ;",
    ),
    (
        25,
        "Quel avis est prévu pour les instruments adaptés aux banques participatives dans les missions du conseil ?",
        "fixe, après avis conforme du Conseil supérieur des Ouléma",
        "assimilés ;",
    ),
    (
        25,
        "Le conseil approuve-t-il le rapport annuel destiné à Sa Majesté le Roi ?",
        "approuve le rapport annuel",
        "MAJESTE LE ROI.",
    ),
    (
        60,
        "Que fait Bank Al-Maghrib si une demande d’agrément risque de violer les règles de concentration économique ?",
        "Lorsque Bank Al-Maghrib",
        "la loi régissant la concurrence.",
    ),
    (
        60,
        "Quel délai maximum est prévu pour l’avis motivé du conseil de la concurrence ?",
        "Le conseil de la concurrence transmet son avis motivé",
        "de réception de l’avis précité.",
    ),
    (
        60,
        "Qui prononce le retrait de l’agrément d’un établissement de crédit ?",
        "Le retrait de l’agrément",
        "de Bank Al-Maghrib :",
    ),
    (
        60,
        "Quels délais d’inactivité peuvent motiver un retrait d’agrément selon l’article 52 ?",
        "n’a pas fait usage de son agrément",
        "depuis au moins six mois ;",
    ),
    (
        60,
        "Où la décision de retrait d’agrément est-elle publiée selon l’article 53 ?",
        "La décision de retrait d’agrément est notifiée",
        "la liste visée à l’article 48 ci-dessus.",
    ),
    (
        101,
        "Quelles informations relatives aux bénéficiaires effectifs sont demandées dans le dossier d’agrément ?",
        "Information sur l’actionnariat",
        "effectifs).",
    ),
    (
        101,
        "Quel horizon stratégique est mentionné dans la présentation du projet d’agrément ?",
        "Objectifs stratégiques des 5 prochaines années",
        "développement du réseau ...) ;",
    ),
    (
        101,
        "Le dossier d’agrément doit-il décrire la protection des données personnelles ?",
        "Protection des données personnelles",
        "dispositif de protection des données personnelles.",
    ),
    (
        101,
        "Quels moyens de contrôle interne sont mentionnés dans le dossier d’agrément ?",
        "• Contrôle interne",
        "humains, techniques et informatiques).",
    ),
    (
        201,
        "Quel facteur de soutien est prévu pour les exigences en fonds propres couvrant les créances sur TPE ?",
        "Les exigences en fonds propres au titre du risque de crédit en couverture des",
        "de soutien de 0.7222.",
    ),
    (
        201,
        "Quelle périodicité de transmission des états du coefficient de solvabilité est prévue à l’article 28 de ce passage ?",
        "Les établissements communiquent chaque semestre",
        "coefficient minimum de solvabilité.",
    ),
    (
        201,
        "Bank Al-Maghrib peut-elle exiger une transmission plus fréquente des états de solvabilité ?",
        "Bank Al-Maghrib peut exiger",
        "lorsqu’elle le juge nécessaire.",
    ),
    (
        801,
        "Quels titres de créances un FPCT peut-il émettre dans le passage relatif à la titrisation ?",
        "Les titres de créances qui peuvent être émis par un FPCT sont :",
        "tous autres titres de créances.",
    ),
    (
        801,
        "Quel droit les certificats de sukuk représentent-ils dans le recueil ?",
        "Les certificats de sukuk sont des titres représentant",
        "titres.",
    ),
    (
        801,
        "Quel avis est exigé pour une émission de sukuk destinée aux investisseurs résidents ?",
        "Toute émission de certificats de sukuk",
        "deuxième alinéa ci-dessus.",
    ),
    (
        901,
        "Les certificats de dépôt peuvent-ils être remboursés par anticipation ?",
        "Les certificats de dépôt ne peuvent pas être remboursés",
        "après accord des parties.",
    ),
    (
        901,
        "Quelle limite de rachat des titres est prévue pour les banques émettrices de certificats de dépôt ?",
        "Les banques émettrices ne peuvent racheter leurs titres",
        "20% de l’encours des titres émis.",
    ),
    (
        901,
        "Quel jour et avant quelle heure les banques doivent-elles transmettre les états sur les certificats de dépôt ?",
        "Les banques émettrices doivent fournir",
        "semaine précédente.",
    ),
    (
        901,
        "Quelle sanction d’émission Bank Al-Maghrib peut-elle appliquer à un émetteur de certificats de dépôt non conforme ?",
        "Bank Al-Maghrib peut interdire ou suspendre d’émission",
        "sociétés de bourse.",
    ),
    (
        1001,
        "Le mandat de représentation du consommateur prévu dans ce passage est-il gratuit ?",
        "Le mandat s’exerce à titre gratuit.",
    ),
    (
        1001,
        "Un consommateur peut-il retirer à tout moment le mandat visé à l’article 158 ?",
        "Tout consommateur peut retirer le mandat",
        "à tout moment.",
    ),
    (
        1001,
        "Le retrait de mandats arrête-t-il nécessairement l’action menée pour les consommateurs ?",
        "Toutefois, l’action formée",
        "elle est intentée.",
    ),
    (
        1001,
        "Qui supporte les frais de publication du jugement dans le passage sur la protection du consommateur ?",
        "La publication a lieu aux frais du condamné ou de la partie déboutée.",
    ),
    (
        1101,
        "Quelles formes individuelles ou collectives peut prendre un compte à vue selon ce passage ?",
        "Le client peut ouvrir un compte à vue",
        "deux ou plusieurs personnes.",
    ),
    (
        1101,
        "Comment les intéressés demandent-ils le fonctionnement d’un compte collectif sous signatures séparées ou conjointes ?",
        "Le compte collectif fonctionne à la demande écrite",
        "signatures séparées ou conjointes.",
    ),
    (
        1101,
        "Sous quelles signatures le compte collectif fonctionne-t-il en l’absence de mandat ?",
        "Le compte collectif fonctionne sous la signature",
        "d’entre eux ou à un tiers.",
    ),
    (
        1101,
        "Quel est l’effet de l’annulation d’un mandat réciproque dans un compte collectif ?",
        "En cas de mandat réciproque",
        "des autres mandats.",
    ),
    (
        1101,
        "Quelle responsabilité des co-titulaires est prévue pour le solde débiteur d’un compte collectif ?",
        "Si le compte collectif vient à être débiteur",
        "même après la clôture du compte.",
    ),
    (
        1101,
        "Quels événements peuvent entraîner la clôture d’un compte collectif dans le passage étudié ?",
        "La clôture du compte collectif a lieu soit :",
        "à la suite du décès de l’un des co-titulaires.",
    ),
    (
        1101,
        "Comment sont répartis les avoirs à la clôture du compte collectif sauf accord écrit contraire ?",
        "Lors de la clôture du compte",
        "parts égales entre eux.",
    ),
    (
        1101,
        "Que peut faire la banque en cas de désaccord entre les co-titulaires sur le fonctionnement du compte ?",
        "En cas de désaccord",
        "d’une notification d’une décision judiciaire.",
    ),
]
items.extend(
    [
        (
            101,
            "Dans le dossier d’agrément, faut-il présenter les activités externalisées ?",
            "Activités externalisées (le cas échéant) ;",
        ),
        (
            101,
            "Quelles informations sont attendues sur les administrateurs indépendants dans le dossier d’agrément ?",
            "Identité et le nombre d’administrateurs indépendants ;",
        ),
        (
            101,
            "Quel processus relatif aux conflits d’intérêt doit figurer dans la gouvernance du projet ?",
            "Processus d’identification et de gestion des conflits d’intérêt ;",
        ),
        (
            101,
            "Le projet d’agrément doit-il préciser son organigramme ?",
            "Organigramme de l’établissement (fonctions et responsabilités);",
        ),
        (
            101,
            "Le dossier d’agrément prévoit-il des scénarios et des plans de sortie de crise ?",
            "Scénarios de crise",
            "les plans de sortie de crise.",
        ),
        (
            101,
            "Quel dispositif de lutte contre le blanchiment et le financement du terrorisme doit être décrit dans le dossier d’agrément ?",
            "Note retraçant le dispositif pour la lutte contre le blanchiment de capitaux",
            "et le financement du terrorisme.",
        ),
        (
            101,
            "Quels moyens de réalisation du projet sont cités dans le dossier d’agrément ?",
            "Moyens humains, techniques et informatiques pour réaliser le projet ;",
        ),
    ]
)


def locate(text, anchor, start=0):
    pattern = r"\s+".join(re.escape(x) for x in anchor.split())
    m = re.search(pattern, text[start:])
    if not m:
        raise ValueError("Ancre introuvable : " + anchor)
    return start + m.start(), start + m.end()


records = []
document_id = rag.stable(pdf().read_bytes().hex())
for item in items:
    number, question, begin, *tail = item
    text = pages[number - 1]["text"]
    a, b = locate(text, begin)
    if tail:
        _, b = locate(text, tail[0], a)
    records.append(
        dict(
            id=rag.stable("reviewed-v1:" + question),
            question=question,
            references=[dict(page=number, start=a, end=b, document_id=document_id)],
            validated=True,
            validation_method="Revue des passages extraits du PDF fourni par l’agent ; pas une annotation humaine",
            dataset="source-review-v1",
            passage=text[a:b],
        )
    )
# Valider toutes les ancres avant mutation pour éviter une importation partielle.
for r in records:
    db.save(r["id"], "question", {k: v for k, v in r.items() if k != "id"})
Path("experiments/reviewed-questions.json").write_text(
    json.dumps(records, ensure_ascii=False, indent=2)
)
print(
    len(records),
    "questions relues ; aucune prétention à un échantillon représentatif exhaustif",
)
