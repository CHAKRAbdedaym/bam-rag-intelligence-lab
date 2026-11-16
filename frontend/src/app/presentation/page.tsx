'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { ArrowLeft, ArrowRight, Maximize, Minimize, Moon, Sun } from 'lucide-react';
import { Button } from '../../components/ui/button';
import { api } from '../../lib/api';
import {
  STRATEGIES,
  type ResearchStatus,
  type ResearchScores,
} from '../../features/dashboard/research-overview';
import type { ComparisonScores } from '../../features/comparison/scientific-scoreboard';
const TITLES = [
  'Problématique',
  'Architecture',
  'Trois segmentations',
  'Métadonnées',
  'Fusion hybride',
  'Génération sourcée',
  'Une question réelle',
  'Résultats scientifiques',
  'Conclusion',
];
type Example = {
  id: string;
  question: string;
  configuration: { mode: string; top_k: number };
  scientific_scores?: ComparisonScores;
};
export default function PresentationPage() {
  const [step, setStep] = useState(0),
    [status, setStatus] = useState<ResearchStatus>(),
    [scores, setScores] = useState<ResearchScores>(),
    [error, setError] = useState(''),
    [dark, setDark] = useState(false),
    [ready, setReady] = useState(false),
    [full, setFull] = useState(false),
    [mode, setMode] = useState('contextualized'),
    [exampleMode, setExampleMode] = useState('baseline'),
    [examples, setExamples] = useState<Example[]>([]),
    [exampleRequested, setExampleRequested] = useState(false),
    [exampleError, setExampleError] = useState('');
  useEffect(() => {
    setDark(localStorage.getItem('bam-theme') === 'dark');
    setReady(true);
    const requestedStep = new URLSearchParams(window.location.search).get('step');
    const value = requestedStep === null ? null : Number(requestedStep);
    if (value !== null && value >= 1 && value <= 9) setStep(value - 1);
    Promise.all([api<ResearchStatus>('status'), api<ResearchScores>('scientific-scores')])
      .then(([s, r]) => {
        setStatus(s);
        setScores(r);
      })
      .catch(() =>
        setError(
          'Les données enregistrées ne sont pas disponibles. Vérifiez la connexion au serveur.',
        ),
      );
    const onFull = () => setFull(!!document.fullscreenElement);
    document.addEventListener('fullscreenchange', onFull);
    return () => document.removeEventListener('fullscreenchange', onFull);
  }, []);
  useEffect(() => {
    if (ready) {
      document.documentElement.dataset.theme = dark ? 'dark' : 'light';
      localStorage.setItem('bam-theme', dark ? 'dark' : 'light');
    }
  }, [dark, ready]);
  useEffect(() => {
    const keyboard = (event: KeyboardEvent) => {
      if (/INPUT|SELECT|TEXTAREA/.test((event.target as HTMLElement).tagName)) return;
      if (['ArrowRight', 'PageDown'].includes(event.key)) {
        event.preventDefault();
        setStep((s) => Math.min(8, s + 1));
      }
      if (['ArrowLeft', 'PageUp'].includes(event.key)) {
        event.preventDefault();
        setStep((s) => Math.max(0, s - 1));
      }
      if (event.key === 'Home') {
        event.preventDefault();
        setStep(0);
      }
      if (event.key === 'End') {
        event.preventDefault();
        setStep(8);
      }
    };
    window.addEventListener('keydown', keyboard);
    return () => window.removeEventListener('keydown', keyboard);
  }, []);
  useEffect(() => {
    if (step !== 6 || exampleRequested) return;
    setExampleRequested(true);
    api<Example[]>('comparisons')
      .then((rows) =>
        setExamples(
          rows.filter(
            (r) =>
              r.question.toLocaleLowerCase('fr').includes('objectif principal') &&
              r.configuration?.top_k === 2 &&
              r.scientific_scores?.references?.some(
                (ref) => ref.page === 21 && ref.article_number === '6',
              ) &&
              Object.values(r.scientific_scores.question).every((v) => v.score !== null),
          ),
        ),
      )
      .catch(() => setExampleError('Impossible de charger les comparaisons enregistrées.'));
  }, [step, exampleRequested]);
  const rows = scores?.rows.filter((r) => r.mode === mode) || [];
  const best = rows.length ? Math.max(...rows.map((r) => r.score)) : null;
  const leaders = rows.filter((r) => r.score === best);
  const label = (method: string) => STRATEGIES.find((s) => s.key === method)?.short || method;
  const example = examples.find((e) => e.configuration.mode === exampleMode);
  const jump = (next: number) => {
    setStep(next);
    window.scrollTo({ top: 0, behavior: 'instant' });
  };
  const fullScreen = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch {
      setError('Le plein écran n’est pas disponible dans ce navigateur.');
    }
  };
  return (
    <div className={dark ? 'presentation-app dark' : 'presentation-app'}>
      <header className="presentation-header">
        <Link href="/" className="presentation-brand">
          BAM <span>RAG INTELLIGENCE LAB</span>
        </Link>
        <span className="kicker">Note de recherche / Soutenance</span>
        <div className="header-actions">
          <Button aria-label="Changer le thème" onClick={() => setDark(!dark)}>
            {dark ? <Sun size={16} /> : <Moon size={16} />}
          </Button>
          <Button
            aria-label={full ? 'Quitter le plein écran' : 'Passer en plein écran'}
            onClick={fullScreen}
          >
            {full ? <Minimize size={16} /> : <Maximize size={16} />}
          </Button>
          <Link className="text-link" href="/">
            Retour à l’application
          </Link>
        </div>
      </header>
      <div className="presentation-layout">
        <nav className="presentation-steps" aria-label="Étapes de la présentation">
          {TITLES.map((title, i) => (
            <button
              key={title}
              disabled={!ready}
              className={i === step ? 'active' : ''}
              aria-current={i === step ? 'step' : undefined}
              aria-label={`Écran ${i + 1} — ${title}`}
              onClick={() => jump(i)}
            >
              <span>{String(i + 1).padStart(2, '0')}</span>
              <b>{title}</b>
            </button>
          ))}
        </nav>
        <main className="presentation-main">
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <div
            className="presentation-progress"
            aria-label={`Progression ${step + 1} sur ${TITLES.length}`}
          >
            <div style={{ width: `${(100 * (step + 1)) / TITLES.length}%` }} />
          </div>
          <section
            className="presentation-slide"
            aria-label={`Écran ${step + 1} : ${TITLES[step]}`}
          >
            <span className="kicker">
              BAM / {String(step + 1).padStart(2, '0')} — {TITLES[step]}
            </span>
            {step === 0 && (
              <>
                <h1>
                  Retrouver un passage.
                  <br />
                  Pouvoir le justifier.
                </h1>
                <p className="slide-lead">
                  Un recueil réglementaire de{' '}
                  {status?.documents[0]?.pages.toLocaleString('fr-FR') || '—'} pages. Des articles
                  qui se ressemblent, des références à préserver et une question : quelle stratégie
                  retrouve le bon contexte ?
                </p>
                <div className="presentation-columns">
                  <article>
                    <h2>Le problème</h2>
                    <p>
                      La recherche doit distinguer les textes juridiques et retrouver les bons
                      passages, au-delà des mots communs.
                    </p>
                  </article>
                  <article>
                    <h2>L’approche</h2>
                    <p>
                      Comparer trois segmentations et une fusion de recherche, sur un corpus commun
                      et des références traçables.
                    </p>
                  </article>
                </div>
                <p className="presentation-footnote">
                  Corpus fourni, édition fin 2023. Les pages et métriques affichées proviennent de
                  l’application.
                </p>
              </>
            )}
            {step === 1 && (
              <>
                <h1>
                  Une chaîne explicite,
                  <br />
                  de la page à la réponse.
                </h1>
                <div
                  className="pipeline-diagram"
                  role="img"
                  aria-label="PDF, extraction, métadonnées, découpage, embeddings, Qdrant, recherche, Gemini et réponse citée"
                >
                  {[
                    'PDF',
                    'Extraction',
                    'Métadonnées',
                    'Découpage',
                    'Embeddings',
                    'Qdrant',
                    'Recherche',
                    'Gemini',
                    'Réponse citée',
                  ].map((item, i) => (
                    <div key={item}>
                      <span>{String(i + 1).padStart(2, '0')}</span>
                      <strong>{item}</strong>
                      {i < 8 && <ArrowRight size={15} />}
                    </div>
                  ))}
                </div>
                <div className="presentation-columns">
                  <article>
                    <h2>PostgreSQL</h2>
                    <p>Documents, structure, conversations, sources et expériences persistées.</p>
                  </article>
                  <article>
                    <h2>Redis et worker RQ</h2>
                    <p>
                      Traitements longs, progression et reprise des jobs. Aucun traitement n’est
                      lancé par cette présentation.
                    </p>
                  </article>
                </div>
              </>
            )}
            {step === 2 && (
              <>
                <h1>
                  Trois frontières différentes.
                  <br />
                  Le même texte de départ.
                </h1>
                <div className="chunk-explanations">
                  {STRATEGIES.slice(0, 3).map((s, i) => (
                    <article key={s.key}>
                      <div>
                        <span className="kicker">0{i + 1}</span>
                        <h2>{s.name}</h2>
                        <p>{s.description}</p>
                      </div>
                      <div
                        className={'segmentation-demo segmentation-' + i}
                        role="img"
                        aria-label={'Schéma pédagogique du ' + s.name}
                      >
                        {['A', 'B', 'C', 'D', 'E', 'F'].map((x, j) => (
                          <span
                            key={x}
                            className={'segment-' + Math.floor(j / (i === 0 ? 2 : i === 1 ? 3 : 4))}
                          >
                            {x}
                          </span>
                        ))}
                      </div>
                    </article>
                  ))}
                </div>
                <p className="presentation-footnote">
                  Schémas pédagogiques : A–F sont des unités fictives, pas les frontières des index.
                  Le microscope montre le découpage du véritable texte sélectionné.
                </p>
                <Link className="text-link" href="/?view=documents">
                  Ouvrir le microscope documentaire <ArrowRight size={15} />
                </Link>
              </>
            )}
            {step === 3 && (
              <>
                <h1>
                  Un passage prend sens
                  <br />
                  dans son document.
                </h1>
                <div className="hierarchy-diagram">
                  {['Document', 'Partie', 'Texte juridique', 'Article', 'Passage'].map((x, i) => (
                    <div key={x} style={{ marginLeft: i * 16 }}>
                      <span>{String(i + 1).padStart(2, '0')}</span>
                      {x}
                    </div>
                  ))}
                </div>
                <div className="presentation-columns">
                  <article>
                    <h2>Hiérarchie</h2>
                    <p>
                      Parents, références et pages situent chaque chunk. Un niveau inconnu reste non
                      identifié.
                    </p>
                  </article>
                  <article>
                    <h2>Contexte</h2>
                    <p>
                      Un préfixe documentaire déterministe peut enrichir l’embedding. Le texte
                      juridique original et ses offsets restent conservés.
                    </p>
                  </article>
                </div>
                <p className="presentation-footnote">
                  Enrichissement contextuel et découpage sémantique sont deux opérations distinctes.
                </p>
              </>
            )}
            {step === 4 && (
              <>
                <h1>
                  Hybrid : réunir les classements,
                  <br />
                  pas créer un nouveau chunker.
                </h1>
                <div className="fusion-diagram">
                  <div>
                    {STRATEGIES.slice(0, 3).map((s) => (
                      <p key={s.key}>
                        {s.short}
                        <span>Classement propre</span>
                      </p>
                    ))}
                  </div>
                  <ArrowRight />
                  <div className="fusion-core">
                    <span className="kicker">Reciprocal Rank Fusion</span>
                    <strong>Σ 1 / (60 + rang)</strong>
                    <small>Puis regroupement par passages source</small>
                  </div>
                  <ArrowRight />
                  <div className="fusion-output">
                    Top-K
                    <br />
                    <small>Provenance conservée</small>
                  </div>
                </div>
                <p className="slide-lead">
                  Le même embedding de question interroge les trois collections d’un mode. Les
                  passages équivalents sont regroupés avant la sélection finale.
                </p>
                <p className="presentation-footnote">
                  Le score RRF est un score de classement, ni une probabilité ni une note
                  scientifique. Aucun septième index autonome.
                </p>
              </>
            )}
            {step === 5 && (
              <>
                <h1>
                  Gemini rédige à partir
                  <br />
                  des passages transmis.
                </h1>
                <div className="pipeline-diagram compact">
                  {[
                    'Question',
                    'Chunks retrouvés',
                    'Contexte structuré',
                    'Gemini',
                    'Réponse + citations',
                  ].map((x, i) => (
                    <div key={x}>
                      <span>0{i + 1}</span>
                      <strong>{x}</strong>
                      {i < 4 && <ArrowRight size={15} />}
                    </div>
                  ))}
                </div>
                <div className="presentation-columns">
                  <article>
                    <h2>Contrainte</h2>
                    <p>
                      Répondre en français, utiliser les sources fournies et signaler une
                      information absente ou contradictoire.
                    </p>
                  </article>
                  <article>
                    <h2>Traçabilité</h2>
                    <p>
                      Chaque citation correspond à un chunk transmis et à sa page PDF. L’historique
                      conserve ce mapping.
                    </p>
                  </article>
                </div>
                <p className="presentation-footnote">
                  Des identifiants valides ne certifient pas toutes les affirmations. Les contrôles
                  automatiques restent des aides à la vérification.
                </p>
                <Link className="text-link" href="/?view=hybrid">
                  Ouvrir l’assistant hybride <ArrowRight size={15} />
                </Link>
              </>
            )}
            {step === 6 && (
              <>
                <h1>
                  Une question.
                  <br />
                  Quatre résultats observés.
                </h1>
                <label>
                  Mode de l’exemple
                  <select value={exampleMode} onChange={(e) => setExampleMode(e.target.value)}>
                    <option value="baseline">Original</option>
                    <option value="contextualized">Contextualisé</option>
                  </select>
                </label>
                {example?.scientific_scores ? (
                  <>
                    <p className="slide-lead">{example.question}</p>
                    <p className="reference-status">
                      Comparaison enregistrée · K={example.configuration.top_k} ·{' '}
                      {example.scientific_scores.annotation_status}
                    </p>
                    <div className="table-scroll">
                      <table aria-label="Exemple réel enregistré">
                        <thead>
                          <tr>
                            <th>Méthode</th>
                            <th>Référence retrouvée</th>
                            <th>Premier rang</th>
                            <th>Score /100</th>
                          </tr>
                        </thead>
                        <tbody>
                          {Object.entries(example.scientific_scores.question).map(([m, v]) => (
                            <tr key={m}>
                              <th>{label(m)}</th>
                              <td>{v.passage_correct ? 'Oui' : 'Non'}</td>
                              <td>{v.first_relevant_rank ?? '—'}</td>
                              <td>{v.score?.toFixed(2) ?? 'Indisponible'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                    <p className="presentation-verdict">{example.scientific_scores.conclusion}</p>
                    <small>
                      Référence :{' '}
                      {example.scientific_scores.references
                        .map(
                          (r) =>
                            `${r.legal_text_reference || 'Texte non identifié'}, article ${r.article_number || 'non identifié'}, page PDF ${r.page}`,
                        )
                        .join(' · ')}
                      . Version : {example.id}.
                    </small>
                  </>
                ) : (
                  <p>
                    {exampleError ||
                      (!examples.length
                        ? 'Lecture des comparaisons enregistrées ou aucune comparaison vérifiée disponible.'
                        : 'Aucun exemple enregistré pour ce mode.')}
                  </p>
                )}
                <Link className="text-link" href="/?view=comparison">
                  Accéder au laboratoire de comparaison <ArrowRight size={15} />
                </Link>
              </>
            )}
            {step === 7 && (
              <>
                <h1>
                  Mesurer la récupération.
                  <br />
                  Distinguer les conditions.
                </h1>
                <label>
                  Mode expérimental
                  <select value={mode} onChange={(e) => setMode(e.target.value)}>
                    <option value="baseline">Original</option>
                    <option value="contextualized">Contextualisé</option>
                  </select>
                </label>
                {rows.length ? (
                  <>
                    <div className="score-bars" aria-label="Scores enregistrés sur le dataset">
                      {rows.map((r) => (
                        <div key={r.method}>
                          <span>{label(r.method)}</span>
                          <div>
                            <i style={{ width: `${r.score}%` }} />
                          </div>
                          <strong>
                            {r.score.toFixed(2)}
                            <small>/100</small>
                          </strong>
                        </div>
                      ))}
                    </div>
                    <div className="table-scroll">
                      <table aria-label="Métriques scientifiques enregistrées">
                        <thead>
                          <tr>
                            <th>Méthode</th>
                            <th>Précision@5</th>
                            <th>Rappel@5</th>
                            <th>MRR</th>
                            <th>nDCG@5</th>
                            <th>Questions</th>
                          </tr>
                        </thead>
                        <tbody>
                          {rows.map((r) => (
                            <tr key={r.method}>
                              <th>{label(r.method)}</th>
                              <td>{r.precision_at_k.toFixed(3)}</td>
                              <td>{r.recall_at_k.toFixed(3)}</td>
                              <td>{r.mrr.toFixed(3)}</td>
                              <td>{r.ndcg.toFixed(3)}</td>
                              <td>{r.questions}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </>
                ) : (
                  <p>Aucun résultat enregistré disponible.</p>
                )}
                <p className="presentation-footnote">
                  Note conventionnelle : 100 × (0,35 nDCG + 0,30 Rappel + 0,20 Précision + 0,15
                  MRR). Ce n’est pas une probabilité d’exactitude. Référence historique à K=5.
                </p>
              </>
            )}
            {step === 8 && (
              <>
                <h1>
                  Une performance observée.
                  <br />
                  Une conclusion prudente.
                </h1>
                {best !== null && (
                  <div className="presentation-verdict">
                    <span className="kicker">
                      Mode {mode === 'baseline' ? 'original' : 'contextualisé'}
                    </span>
                    <p>
                      {leaders.map((r) => label(r.method)).join(' · ')} — {best.toFixed(2)}/100
                    </p>
                    <small>
                      Meilleure note observée sur {leaders[0]?.questions} questions ; aucun gagnant
                      universel démontré.
                    </small>
                  </div>
                )}
                <div className="presentation-columns">
                  <article>
                    <h2>Ce que l’expérience montre</h2>
                    <p>
                      La segmentation et la contextualisation peuvent modifier les passages
                      retrouvés et leur classement. Une réponse bien rédigée ne suffit pas à valider
                      le retrieval.
                    </p>
                  </article>
                  <article>
                    <h2>Ce qu’il reste à consolider</h2>
                    <p>
                      Validation indépendante des annotations, diversité des questions et
                      vérification humaine des réponses critiques.
                    </p>
                  </article>
                </div>
                <p className="presentation-footnote">
                  {scores?.notice ||
                    'Les limites statistiques et la provenance des annotations doivent accompagner toute conclusion.'}
                </p>
                <Link className="text-link" href="/?view=evaluation">
                  Examiner les expériences et leurs limites <ArrowRight size={15} />
                </Link>
              </>
            )}
          </section>
          <footer className="presentation-controls">
            <Button disabled={!ready || step === 0} onClick={() => jump(step - 1)}>
              <ArrowLeft size={16} /> Précédent
            </Button>
            <span>
              {step + 1} / {TITLES.length}
              <small>Flèches du clavier pour naviguer</small>
            </span>
            <Button
              className="primary"
              disabled={!ready || step === 8}
              onClick={() => jump(step + 1)}
            >
              Suivant <ArrowRight size={16} />
            </Button>
          </footer>
        </main>
      </div>
    </div>
  );
}
