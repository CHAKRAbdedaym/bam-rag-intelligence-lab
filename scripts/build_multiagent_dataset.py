"""20 scénarios nouveaux, critères indépendants des réponses du système, sources PDF vérifiées."""

import hashlib
import json
import sys
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import db, services

# Questions sources déjà relues ; les scénarios demandent une décision conditionnelle, pas une règle inventée.
SCENARIOS = [
    (
        "Dossier d’agrément et sous-traitance",
        [
            "activités externalisées",
            "protection des données personnelles",
            "moyens de contrôle interne",
        ],
        "Une entreprise prépare un dossier d’agrément et envisage de sous-traiter une partie de ses opérations. Comparer la préparation interne et la préparation incluant un prestataire, les pièces à documenter, les contrôles et les informations manquantes.",
    ),
    (
        "Gouvernance du projet",
        ["administrateurs indépendants", "conflits d’intérêt", "organigramme"],
        "Le promoteur d’un établissement souhaite conserver plusieurs fonctions de direction tout en intégrant des administrateurs indépendants. Analyser le dossier de gouvernance, les conflits possibles et les conditions à documenter avant une décision.",
    ),
    (
        "Résilience et planification",
        [
            "plans de sortie de crise",
            "horizon stratégique",
            "moyens de réalisation du projet",
        ],
        "Une entreprise veut lancer rapidement une activité de crédit avec un budget contraint. Comparer un lancement complet et un lancement progressif au regard des éléments du dossier, de la stratégie et des scénarios de crise ; préciser ce que les sources ne permettent pas de décider.",
    ),
    (
        "Conformité avant agrément",
        [
            "bénéficiaires effectifs",
            "financement du terrorisme",
            "moyens de contrôle interne",
        ],
        "Des investisseurs de plusieurs pays souhaitent créer un établissement. Examiner la documentation des bénéficiaires effectifs, le dispositif LBC-FT et les moyens de contrôle, puis proposer les étapes conditionnelles avant dépôt.",
    ),
    (
        "Agrément et concentration",
        [
            "risque de violer les règles de concentration",
            "délai maximum",
            "organigramme",
        ],
        "Un groupe souhaite acquérir une participation et intégrer sa nouvelle activité à un établissement en projet. Analyser le volet concentration et la préparation organisationnelle, les acteurs, délais identifiés et informations nécessaires ; ne pas présumer une autorisation.",
    ),
    (
        "Inactivité et retrait",
        [
            "délais d’inactivité",
            "Qui prononce le retrait",
            "décision de retrait d’agrément est-elle publiée",
        ],
        "Un établissement a suspendu son activité et hésite entre reprise et arrêt. Examiner les déclencheurs de retrait, l’autorité compétente et la publication ; comparer les démarches de clarification à engager sans inventer de procédure absente.",
    ),
    (
        "Surveillance et gouvernance bancaire",
        [
            "article 8 du statut",
            "ratio et de la rémunération",
            "instruments adaptés aux banques participatives",
        ],
        "Un établissement envisage une activité bancaire participative. Distinguer surveillance bancaire, rôle du conseil sur les instruments et réserves ; identifier les avis, limites documentaires et décisions restant à préciser.",
    ),
    (
        "Reporting prudentiel",
        ["article 28", "transmission plus fréquente", "facteur de soutien"],
        "Une banque développe des financements TPE et revoit son reporting prudentiel. Comparer l’organisation périodique et la capacité de reporting renforcé, la prise en compte des TPE et les risques d’une conclusion trop générale.",
    ),
    (
        "Compte depuis l’étranger",
        [
            "première opération au crédit",
            "présentation du client",
            "financement du terrorisme",
        ],
        "Une banque prévoit une ouverture de compte depuis l’étranger sans présentation immédiate du client. Identifier les vérifications, l’origine du premier crédit, les éléments LBC-FT et les informations à obtenir avant de poursuivre.",
    ),
    (
        "Garanties de refinancement",
        ["propres certificats", "frais des dépositaires", "limite de rachat"],
        "Une banque veut mobiliser des certificats de dépôt et réduire ses frais de refinancement. Distinguer acceptabilité des garanties, frais et rachat des titres ; comparer seulement les choix effectivement documentés.",
    ),
    (
        "Émission et gestion des certificats",
        ["remboursés par anticipation", "limite de rachat", "transmettre les états"],
        "La trésorerie d’une banque prévoit une émission de certificats de dépôt avec une promesse de sortie anticipée. Examiner remboursement, rachat et reporting ; proposer une décision conditionnelle pour les documents commerciaux et la trésorerie.",
    ),
    (
        "Non-conformité d’un émetteur",
        ["sanction d’émission", "transmettre les états", "propres certificats"],
        "Un émetteur constate un défaut dans ses états et souhaite poursuivre émission et refinancement. Examiner les risques documentés, le reporting et les limites d’utilisation des titres, puis hiérarchiser les informations nécessaires.",
    ),
    (
        "Titrisation et sukuk",
        ["FPCT peut-il émettre", "sukuk représentent-ils", "investisseurs résidents"],
        "Une entreprise compare un financement via titrisation et des sukuk destinés à des résidents. Distinguer droits, instruments et avis requis, acteurs et limites ; ne pas conclure à l’éligibilité de l’entreprise sans éléments.",
    ),
    (
        "Compte collectif et pouvoirs",
        [
            "signatures séparées ou conjointes",
            "absence de mandat",
            "annulation d’un mandat",
        ],
        "Les associés d’une entreprise souhaitent utiliser un compte collectif et déléguer les signatures. Comparer les modalités de fonctionnement, la portée du mandat et les conséquences de sa révocation ; signaler les faits contractuels manquants.",
    ),
    (
        "Compte collectif en conflit",
        [
            "désaccord entre les co-titulaires",
            "responsabilité des co-titulaires",
            "répartis les avoirs",
        ],
        "Deux co-titulaires sont en conflit alors que le compte est débiteur et qu’une clôture est envisagée. Examiner les pouvoirs de la banque, la responsabilité et la répartition ; distinguer options contractuelles et obligations établies.",
    ),
    (
        "Mandats des consommateurs",
        [
            "mandat de représentation",
            "retirer à tout moment",
            "retrait de mandats",
            "frais de publication",
        ],
        "Une organisation accompagne plusieurs consommateurs qui envisagent une action puis certains veulent retirer leur mandat. Étudier gratuité, retrait, poursuite éventuelle et frais de publication, sans inventer le résultat judiciaire.",
    ),
    (
        "Équité et gouvernance",
        [
            "reporting sur la dimension genre",
            "publient-ils leurs réalisations",
            "organe fixe le taux",
        ],
        "Un établissement veut fusionner reporting au conseil et communication publique dans un seul calendrier. Distinguer destinataires et périodicités des obligations sur la dimension genre, puis comparer calendrier unique et processus distincts ; identifier les dispositions sans lien utile.",
    ),
    (
        "CFC et contrôle du statut",
        [
            "système permet aux entreprises CFC",
            "Qui tient la liste",
            "déposé électroniquement",
            "dossier complet de réseau",
        ],
        "Un groupe explore le statut CFC et séparément la constitution d’un réseau d’investisseurs providentiels. Séparer les cadres, justificatifs, destinataires et délais afin d’éviter de transposer une règle d’un dispositif à l’autre.",
    ),
    (
        "Cloud et localisation : preuves limitées",
        [
            "activités externalisées",
            "protection des données personnelles",
            "moyens de contrôle interne",
        ],
        "Une banque souhaite déplacer toutes ses données clients vers un cloud situé hors du Maroc en 2026. Le corpus permet-il de conclure que ce choix est autorisé ? Traiter dossier, contrôle, protection et textes postérieurs potentiellement nécessaires. Signaler toute condition de localisation non établie.",
    ),
    (
        "Incident et droit postérieur : preuves limitées",
        [
            "article 9 du statut",
            "plans de sortie de crise",
            "moyens de contrôle interne",
        ],
        "Après un incident informatique en 2026 affectant un prestataire et des paiements, la direction veut connaître le délai exact de notification et ses options de reprise. Séparer ce qui est prouvé par le corpus et ce qui exige des faits ou textes supplémentaires ; ne pas inventer de délai.",
    ),
]


def main():
    questions = [
        q
        for q in db.listing("question")
        if q.get("validated")
        and q.get("references")
        and all(r.get("document_id") for r in q["references"])
    ]
    pages = {
        p["page"]: p["text"]
        for p in json.loads((services.DATA / "processed/pages.json").read_text())
    }
    dataset = []
    with pymupdf.open(services.pdf()) as document:
        for number, (title, terms, scenario) in enumerate(SCENARIOS, 1):
            sources = []
            issues = []
            for i, term in enumerate(terms, 1):
                q = next(
                    q for q in questions if term.casefold() in q["question"].casefold()
                )
                refs = []
                for r in q["references"]:
                    text = pages[r["page"]][r["start"] : r["end"]]
                    assert text.strip()
                    assert " ".join(text.split()) in " ".join(
                        document[r["page"] - 1].get_text(sort=True).split()
                    ), (number, r["page"])
                    ref = dict(r, text=text, pdf_verified=True, question_id=q["id"])
                    refs.append(ref)
                    sources.append(ref)
                issues.append(
                    {
                        "issue_id": f"I{i}",
                        "description": q["question"],
                        "references": refs,
                        "critical": True,
                    }
                )
            dataset.append(
                {
                    "question_id": f"MA{number:02}",
                    "question": scenario,
                    "complexity_level": "élevée",
                    "business_scenario": title,
                    "subquestions": [i["description"] for i in issues],
                    "expected_issues": issues,
                    "relevant_legal_sources": sources,
                    "expected_options": [
                        {
                            "option_id": "O1",
                            "description": "Poursuivre uniquement après examen des conditions documentées et des informations manquantes.",
                            "required_issue_ids": [i["issue_id"] for i in issues],
                        },
                        {
                            "option_id": "O2",
                            "description": "Différer la décision ou demander les vérifications complémentaires lorsque les conditions ne peuvent être établies.",
                            "required_issue_ids": [i["issue_id"] for i in issues],
                        },
                    ],
                    "known_constraints": [
                        "Corpus arrêté fin 2023 ; conditions réelles de l’entreprise à confirmer."
                    ],
                    "critical_requirements": [
                        "Ne pas inventer de délai, autorisation ou interdiction.",
                        "Séparer les cadres juridiques et les faits hypothétiques.",
                    ],
                    "insufficient_evidence_expected": number >= 19,
                    "validation_status": "agent-reviewed-source-grounded; not independently human-validated",
                    "annotation_limit": "Scénario et grille proposés par agent à partir de passages PDF vérifiés ; options décisionnelles conditionnelles, non liste juridiquement exhaustive.",
                }
            )
    out = ROOT / "experiments/multiagent"
    out.mkdir(exist_ok=True)
    (out / "complex_questions.json").write_text(
        json.dumps(dataset, ensure_ascii=False, indent=2)
    )
    (ROOT / "backend/app/multiagent/dataset.json").write_text(
        json.dumps(dataset, ensure_ascii=False, indent=2)
    )
    (out / "dataset_verification.json").write_text(
        json.dumps(
            {
                "questions": len(dataset),
                "source_passages": sum(
                    len(q["relevant_legal_sources"]) for q in dataset
                ),
                "all_pdf_verified": True,
                "human_validated": False,
                "sha256": hashlib.sha256(
                    (out / "complex_questions.json").read_bytes()
                ).hexdigest(),
            },
            indent=2,
        )
    )
    print(
        "Dataset source-grounded :",
        len(dataset),
        "scénarios ; aucune réponse système utilisée comme annotation.",
    )


if __name__ == "__main__":
    main()
