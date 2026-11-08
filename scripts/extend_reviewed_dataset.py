"""Extension relue sur les extraits source ; aucune annotation indépendante revendiquée."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app import db, rag, services

items = [
 (640, 'Pour une ouverture de compte depuis l’étranger, d’où doit provenir la première opération au crédit ?', 'exiger que la première opération', 'normes du Groupe d’Action Financière ;'),
 (640, 'Quelles mesures de vigilance restent applicables au compte ouvert depuis l’étranger avant la présentation du client ?', 'appliquer des mesures de vigilance renforcées', 'client ne s’est pas présenté auprès de l’agence concernée.'),
 (695, 'Une contrepartie peut-elle présenter ses propres certificats de dépôt en garantie du refinancement ?', 'Une contrepartie ne peut pas présenter', 'appartenant au même groupe.'),
 (695, 'Qui supporte les frais des dépositaires centraux pour les titres remis en garantie à Bank Al-Maghrib ?', 'Les frais facturés par les dépositaires centraux', 'charge des contreparties.'),
 (752, 'À quelles catégories de dépôts la circulaire 2/G/11 réserve-t-elle les intérêts créditeurs ?', 'Les banques ne peuvent servir des intérêts créditeurs que sur', 'Les dépôts à terme et les bons à échéance fixe.'),
 (1155, 'Dans le service de centralisation des risques, que désignent les informations positives ?', 'Informations positives :', 'remboursement des crédits par la clientèle ;'),
 (1155, 'Quelle distinction la circulaire 2/G/10 fait-elle entre les informations positives et négatives de crédit ?', 'Informations positives :', 'et les difficultés financières constatées dans le remboursement du crédit ;'),
 (1173, 'À quelle fréquence minimale le reporting sur la dimension genre est-il soumis à l’organe d’administration ?', 'Un reporting retraçant', 'l’organe d’administration.'),
 (1173, 'À quelle périodicité les établissements publient-ils leurs réalisations en matière d’équité entre les genres ?', 'Les établissements procèdent, annuellement', 'de l’inclusion financière et de l’autonomisation économique des femmes.'),
 (1184, 'Qui tient la liste des entreprises bénéficiant du statut CFC et où est-elle publiée ?', 'CFCA établit et tient à jour', 'sa diligence, CFCA publie ladite liste sur son site internet.'),
 (1184, 'Quel système permet aux entreprises CFC de démontrer le respect des conditions d’octroi du statut ?', 'Les entreprises bénéficiant du statut CFC doivent disposer', 'respect des conditions au vu desquelles le statut CFC leur a été octroyé.'),
 (1220, 'Le dossier de déclaration d’un réseau d’investisseurs providentiels peut-il être déposé électroniquement ?', 'Le dossier de la demande de déclaration', 'Ce dossier peut être déposé également par voie électronique.'),
 (1221, 'Quel délai est accordé à la Commission pour l’avis sur un dossier complet de réseau d’investisseurs providentiels ?', 'La commission rend son avis', 'déclaration prévu à l’article 3 ci-dessus.'),
]
pages = json.loads((services.DATA / 'processed/pages.json').read_text())
document = rag.stable(services.pdf().read_bytes().hex())
records = []
for number, question, begin, finish in items:
    text = pages[number-1]['text']
    def locate(anchor, start=0):
        match=re.search(r'\s+'.join(re.escape(w) for w in anchor.split()), text[start:])
        if not match: raise ValueError(f'Ancre absente page {number}: {anchor}')
        return start+match.start(),start+match.end()
    a,_=locate(begin);_,b=locate(finish,a)
    records.append(dict(id=rag.stable('diversity-v2:'+question),question=question,
        references=[dict(page=number,start=a,end=b,document_id=document)],passage=text[a:b],
        validated=True,dataset='source-review-diversity-v2',question_type='contextual' if 'distinction' in question else 'factual',
        validation_method='Passage du PDF relu par l’agent ; aucune annotation humaine indépendante'))
for record in records:
    db.save(record['id'],'question',{k:v for k,v in record.items() if k!='id'})
Path('experiments/reviewed-diversity-v2.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
print(len(records),'questions ajoutées après vérification de toutes les ancres source.')
