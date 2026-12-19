'use client';
import { useEffect, useState } from 'react';
import { Button } from '../../components/ui/button';
import { api } from '../../lib/api';
import './multiagent.css';
import { PhaseHeader, statusLabels, failureExplanation } from './shared';
const roles: Record<string, string> = {
  main_synthesis_agent: 'Agent principal',
  reference_verifier_agent: 'Références juridiques',
  synthesis_reviewer_agent: 'Qualité de la synthèse',
  consistency_verifier_agent: 'Cohérence',
  completeness_research_agent: 'Exhaustivité et recherche',
};
const terminal = ['VALIDATED', 'PARTIALLY_VALIDATED', 'BLOCKED', 'TIMEOUT', 'FAILED', 'CANCELLED'];
type Finding = {
  finding_id: string;
  agent_id: string;
  iteration: number;
  severity: string;
  description: string;
  resolved: boolean;
  proposed_correction: string;
};
type Draft = {
  draft_id: string;
  iteration: number;
  summary: string;
  subquestions: string[];
  legal_claims: {
    claim_id: string;
    text: string;
    proofs: { source_id: string; quote: string; page: number }[];
  }[];
  recommendation: string;
};
type Evidence = {
  rank?: number;
  score?: number;
  retrieval_method?: string;
  index_version?: Record<string, unknown>;
  context_description?: string;
  source_id: string;
  source_text: string;
  pdf_page_start: number;
  pdf_page_end: number;
  article_number?: string;
  legal_text_reference?: string;
  discovered_by: string;
  source_offsets: unknown[];
  hierarchy_path: string[];
};
type Report = {
  agent_id: string;
  iteration: number;
  verdict: string;
  findings: Finding[];
  duration_ms: number;
};
type Run = {
  run_id: string;
  question: string;
  status: string;
  created_at: string;
  iteration: number;
  stop_reason?: string;
  request?: Record<string, unknown> & { context?: string };
  error?: { error: string; error_code: string };
  drafts: Draft[];
  evidence: Evidence[];
  timing?: Record<string, number | null>;
  events: {
    sequence: number;
    event_type: string;
    timestamp: string;
    iteration: number;
    agent_id: string | null;
    verdict: string | null;
  }[];
  reports: Report[];
  findings: Finding[];
  calls: Record<string, { status: string; usage?: { duration_ms: number } }>;
  result?: {
    final_answer: string;
    visual_summary: {
      rows: {
        option_id: string;
        title: string;
        conditions: string[];
        advantages: string[];
        risks: string[];
        missing_information: string[];
        source_ids: string[];
      }[];
    };
    limitations: string[];
    total_duration_ms: number;
    iterations: number;
    model_usage: { attempts: number; tokens_known: number; unknown_usage_calls: number };
  };
};
type History = Pick<Run, 'run_id' | 'question' | 'status' | 'created_at' | 'iteration'>;
const eventLabels: Record<string, string> = {
  question_received: 'Question reçue',
  state_changed: 'Transition',
  retrieval_started: 'Recherche démarrée',
  retrieval_completed: 'Preuves retrouvées',
  hierarchy_consulted: 'Hiérarchie consultée',
  agent_started: 'Agent démarré',
  agent_completed: 'Sortie structurée reçue',
  draft_produced: 'Première version',
  revision_produced: 'Révision produite',
  validation_report: 'Rapport de contrôle',
  validation_decision: 'Décision du cycle',
  finding_resolved: 'Remarque résolue',
  final_synthesis: 'Synthèse finale',
  run_stopped: 'Arrêt contrôlé',
  malformed_output: 'Format invalide',
  resume_requested: 'Reprise demandée',
  cancelled: 'Annulation',
  evaluation_result: 'Évaluation estimée',
};
export default function MultiAgentPage() {
  const [question, setQuestion] = useState(''),
    [context, setContext] = useState(''),
    [method, setMethod] = useState('hybrid'),
    [mode, setMode] = useState('contextualized'),
    [top, setTop] = useState(5),
    [cycles, setCycles] = useState(3),
    [deadline, setDeadline] = useState(900),
    [configuration, setConfiguration] = useState('multiagent');
  const [run, setRun] = useState<Run>(),
    [history, setHistory] = useState<History[]>([]),
    [search, setSearch] = useState(''),
    [error, setError] = useState(''),
    [busy, setBusy] = useState(false),
    [note, setNote] = useState(''),
    [key, setKey] = useState('');
  const active = !!run && !terminal.includes(run.status);
  const runId = run?.run_id;
  async function refreshHistory() {
    setHistory(await api<History[]>('multiagent/runs'));
  }
  useEffect(() => {
    refreshHistory().catch(() => setError('Impossible de charger l’historique.'));
    const id = new URLSearchParams(window.location.search).get('run');
    if (id)
      api<Run>('multiagent/runs/' + id)
        .then(setRun)
        .catch(() => setError('Analyse introuvable.'));
  }, []);
  useEffect(() => {
    if (!active || !runId) return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    const id = runId;
    async function poll() {
      try {
        const next = await api<Run>('multiagent/runs/' + id);
        if (!stopped) {
          setRun(next);
          if (terminal.includes(next.status)) await refreshHistory();
        }
      } catch {
        if (!stopped) setError('Suivi interrompu ; checkpoints conservés.');
      } finally {
        if (!stopped) timer = setTimeout(poll, 2000);
      }
    }
    timer = setTimeout(poll, 1200);
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [active, runId]);
  async function action(callback: () => Promise<void>) {
    setBusy(true);
    setError('');
    try {
      await callback();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur de traitement.');
    } finally {
      setBusy(false);
    }
  }
  function select(value: Run) {
    setRun(value);
    setQuestion(value.question);
    setContext(value.request?.context || '');
    window.history.replaceState(null, '', '/multiagent?run=' + value.run_id);
    setNote('');
  }
  function cited(text: string) {
    const known = new Set(run?.evidence.map((e) => e.source_id));
    return text.split(/\[(E[a-f0-9]{16})\]/g).map((part, i) =>
      known.has(part) ? (
        <a
          key={i}
          href={'#proof-' + part}
          onClick={() => {
            const target = document.getElementById('proof-' + part);
            if (target instanceof HTMLDetailsElement) target.open = true;
          }}
        >
          [{part}]
        </a>
      ) : (
        part
      ),
    );
  }
  const hasDraft = !!run?.drafts.length;
  const blocked = !!run && terminal.includes(run.status) && run.status !== 'VALIDATED';
  async function retryAnalysis() {
    if (!run) return;
    const request = run.request || { question: run.question };
    select(await api<Run>('multiagent/runs', { ...request, idempotency_key: crypto.randomUUID() }));
    await refreshHistory();
  }
  return (
    <div className="ma-shell">
      <PhaseHeader />
      <main className="ma-main ma-simple">
        <span className="kicker">Recherche dans le recueil Bank Al-Maghrib · édition fin 2023</span>
        <h1>Analyse multi-agents</h1>
        <p>
          Posez une question. Les agents recherchent les textes, rédigent une réponse et vérifient
          leurs conclusions.
        </p>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        {note && <p role="status">{note}</p>}
        <div className="ma-workspace">
          {' '}
          <aside className="ma-history" aria-label="Historique des analyses">
            <details>
              <summary>Historique des analyses ({history.length})</summary>
              <label>
                Rechercher une analyse
                <input value={search} onChange={(e) => setSearch(e.target.value)} />
              </label>
              <Button
                onClick={() => {
                  setRun(undefined);
                  setQuestion('');
                  setContext('');
                  setKey('');
                  window.history.replaceState(null, '', '/multiagent');
                }}
              >
                Nouvelle analyse
              </Button>
              {history
                .filter((r) => r.question.toLowerCase().includes(search.toLowerCase()))
                .map((r) => (
                  <div key={r.run_id}>
                    <button
                      onClick={() =>
                        action(async () => select(await api<Run>('multiagent/runs/' + r.run_id)))
                      }
                    >
                      {r.question}
                      <small>
                        {statusLabels[r.status]} · {new Date(r.created_at).toLocaleString('fr-FR')}
                      </small>
                    </button>
                    {terminal.includes(r.status) && (
                      <button
                        aria-label={'Supprimer l’analyse ' + r.question}
                        onClick={() => {
                          if (window.confirm('Supprimer cette analyse et son journal JSONL ?'))
                            action(async () => {
                              await api('multiagent/runs/' + r.run_id, undefined, 'DELETE');
                              if (run?.run_id === r.run_id) setRun(undefined);
                              await refreshHistory();
                            });
                        }}
                      >
                        Supprimer
                      </button>
                    )}
                  </div>
                ))}
              {!history.length && <p>Aucune analyse enregistrée.</p>}
            </details>
          </aside>
          <div className="ma-content">
            {!run ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  action(async () => {
                    const id = key || crypto.randomUUID();
                    setKey(id);
                    const value = await api<Run>('multiagent/runs', {
                      question,
                      context,
                      selected_retrieval_method: method,
                      selected_context_mode: mode,
                      top_k: top,
                      max_cycles: cycles,
                      timeout_seconds: deadline,
                      max_llm_calls: Math.min(26, cycles * 5 + 1),
                      configuration,
                      idempotency_key: id,
                    });
                    select(value);
                    setKey('');
                    await refreshHistory();
                  });
                }}
              >
                <h2>Que souhaitez-vous savoir ?</h2>
                <label>
                  Question juridique complexe
                  <textarea
                    required
                    minLength={8}
                    maxLength={4000}
                    value={question}
                    onChange={(e) => {
                      setQuestion(e.target.value);
                      setKey('');
                    }}
                    placeholder="Exemple : notre banque souhaite externaliser une activité. Quelles conditions et quels contrôles faut-il prévoir ?"
                  />
                </label>
                <details className="ma-fold">
                  <summary>Ajouter un contexte (facultatif)</summary>
                  <label>
                    Contexte de l’entreprise
                    <textarea
                      value={context}
                      maxLength={4000}
                      onChange={(e) => {
                        setContext(e.target.value);
                        setKey('');
                      }}
                    />
                  </label>
                </details>
                <details className="ma-fold">
                  <summary>Réglages avancés</summary>{' '}
                  <div className="toolbar">
                    <label>
                      Méthode RAG
                      <select value={method} onChange={(e) => setMethod(e.target.value)}>
                        <option value="hybrid">Hybride · RRF</option>
                        <option value="fixed">Fixe</option>
                        <option value="recursive">Récursif</option>
                        <option value="semantic">Sémantique</option>
                      </select>
                    </label>
                    <label>
                      Contexte documentaire
                      <select value={mode} onChange={(e) => setMode(e.target.value)}>
                        <option value="contextualized">Contextualisé</option>
                        <option value="baseline">Texte original</option>
                      </select>
                    </label>
                    <label>
                      Top-K
                      <input
                        type="number"
                        min={1}
                        max={10}
                        value={top}
                        onChange={(e) => setTop(+e.target.value)}
                      />
                    </label>
                    <label>
                      Cycles maximum
                      <input
                        type="number"
                        min={1}
                        max={5}
                        value={cycles}
                        onChange={(e) => setCycles(+e.target.value)}
                      />
                    </label>
                    <label>
                      Délai global (secondes)
                      <input
                        type="number"
                        min={10}
                        max={900}
                        value={deadline}
                        onChange={(e) => setDeadline(+e.target.value)}
                      />
                    </label>
                    <label>
                      Configuration
                      <select
                        value={configuration}
                        onChange={(e) => setConfiguration(e.target.value)}
                      >
                        <option value="multiagent">Cinq agents avec révisions</option>
                        <option value="baseline">Baseline mono-agent</option>
                      </select>
                    </label>
                  </div>
                  <p className="muted">
                    {Math.min(26, cycles * 5 + 1)} appels maximum, quatre recherches maximum. Délai
                    incluant l’attente en file. Aucune facturation activée par l’application.
                  </p>
                </details>
                <div className="toolbar">
                  <Button
                    className="primary"
                    type="submit"
                    disabled={busy || question.trim().length < 8}
                  >
                    Lancer l’analyse
                  </Button>
                  <Button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      action(async () => {
                        const examples =
                          await api<{ question: string; business_scenario: string }[]>(
                            'multiagent/dataset',
                          );
                        setQuestion(examples[0].question);
                        setContext(examples[0].business_scenario);
                        setKey('');
                      })
                    }
                  >
                    Utiliser un exemple
                  </Button>
                </div>
                <p className="muted">
                  Les réglages recommandés sont déjà sélectionnés. Durée maximale : 15 minutes.
                </p>
              </form>
            ) : (
              <>
                <section className="ma-question-summary">
                  <span className="kicker">Votre question</span>
                  <p>{run.question}</p>
                  <Button
                    onClick={() => {
                      setRun(undefined);
                      setKey('');
                      window.history.replaceState(null, '', '/multiagent');
                    }}
                  >
                    Poser une autre question
                  </Button>
                </section>
                <section
                  aria-label="État de l’analyse"
                  className={blocked ? 'ma-outcome ma-outcome-warning' : 'ma-outcome'}
                >
                  <h2 role="status">
                    {run.status === 'CANCELLED'
                      ? 'Analyse annulée'
                      : blocked
                        ? hasDraft
                          ? 'Réponse disponible, vérifications incomplètes'
                          : 'La réponse n’a pas pu être rédigée'
                        : statusLabels[run.status] || run.status}
                  </h2>
                  {active && (
                    <p>
                      Le traitement est en cours. Vous pouvez laisser cette page ouverte ou
                      retrouver l’analyse dans l’historique.
                    </p>
                  )}
                  {blocked && (
                    <p>
                      {failureExplanation(
                        run.error?.error_code,
                        run.error?.error || run.stop_reason,
                      )}
                    </p>
                  )}
                  {blocked && run.evidence.length > 0 && (
                    <p>
                      La recherche documentaire a fonctionné : {run.evidence.length} sources sont
                      disponibles ci-dessous.{' '}
                      {hasDraft
                        ? 'La dernière réponse reste consultable, avec ses limites.'
                        : 'Les vérificateurs n’ont pas pu terminer sans première réponse.'}
                    </p>
                  )}
                  <div className="toolbar">
                    {active && (
                      <Button
                        disabled={busy}
                        onClick={() =>
                          action(async () => {
                            await api('multiagent/runs/' + run.run_id + '/cancel', {});
                            setNote('Annulation demandée.');
                          })
                        }
                      >
                        Annuler l’analyse
                      </Button>
                    )}
                    {blocked && (
                      <Button
                        className="primary"
                        disabled={busy}
                        onClick={() => action(retryAnalysis)}
                      >
                        Réessayer cette question
                      </Button>
                    )}
                  </div>
                </section>
                {(active || hasDraft) && (
                  <details className="ma-fold" open={active}>
                    <summary>État des cinq agents</summary>
                    <div className="ma-agents" aria-label="Les cinq agents">
                      {Object.entries(roles).map(([id, label], i) => {
                        const report = run.reports.filter((r) => r.agent_id === id).at(-1);
                        const call = Object.entries(run.calls)
                          .filter(([k]) => k.endsWith(':' + id))
                          .at(-1)?.[1];
                        return (
                          <section key={id}>
                            <span className="kicker">{i === 0 ? 'Synthèse' : 'Contrôle ' + i}</span>
                            <h3>{label}</h3>
                            <strong>
                              {report
                                ? report.verdict === 'PASS'
                                  ? 'Contrôle satisfait'
                                  : report.verdict === 'FAIL'
                                    ? 'Révision nécessaire'
                                    : 'Incertain'
                                : call?.status === 'completed'
                                  ? 'Terminé'
                                  : call?.status === 'started' && active
                                    ? 'En cours'
                                    : 'Non exécuté ou interrompu'}
                            </strong>
                            <small>
                              {report ? report.findings.length + ' remarques' : 'Aucun rapport'} ·{' '}
                              {(
                                (report?.duration_ms || call?.usage?.duration_ms || 0) / 1000
                              ).toFixed(1)}{' '}
                              s
                            </small>
                          </section>
                        );
                      })}
                    </div>
                  </details>
                )}
                {run.result && (
                  <section aria-label="Synthèse finale">
                    <span className="kicker">
                      {run.status === 'VALIDATED'
                        ? 'Contrôles logiciels satisfaits'
                        : 'Réponse provisoire — vérification incomplète'}
                    </span>
                    <h2>Synthèse et matrice de décision</h2>
                    <div className="ma-metrics">
                      <span>
                        {(run.result.total_duration_ms / 1000).toFixed(1)} s{' '}
                        <small>durée totale</small>
                      </span>
                      <span>
                        {run.result.iterations}
                        <small>cycles</small>
                      </span>
                      <span>
                        {run.result.model_usage.attempts}
                        <small>appels tentés</small>
                      </span>
                      <span>
                        {run.findings.filter((f) => f.resolved).length}
                        <small>remarques résolues</small>
                      </span>
                    </div>
                    <p className="ma-answer">{cited(run.result.final_answer)}</p>
                    <div className="table-scroll">
                      <table aria-label="Matrice de décision">
                        <thead>
                          <tr>
                            <th>Option</th>
                            <th>Conditions</th>
                            <th>Avantages</th>
                            <th>Risques</th>
                            <th>Informations manquantes</th>
                            <th>Preuves</th>
                          </tr>
                        </thead>
                        <tbody>
                          {run.result.visual_summary.rows.map((r) => (
                            <tr key={r.option_id}>
                              <th>{r.title}</th>
                              <td>{r.conditions.join(' ; ')}</td>
                              <td>{r.advantages.join(' ; ')}</td>
                              <td>{r.risks.join(' ; ')}</td>
                              <td>{r.missing_information.join(' ; ')}</td>
                              <td>
                                {r.source_ids.map((id) => (
                                  <a key={id} href={'#proof-' + id}>
                                    [{id}]{' '}
                                  </a>
                                ))}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                    {!run.result.visual_summary.rows.length && (
                      <p>Aucune option suffisamment étayée ; aucune matrice fictive.</p>
                    )}
                    <details>
                      <summary>Limites et niveau de validation</summary>
                      <ul>
                        {run.result.limitations.map((l, i) => (
                          <li key={i}>{l}</li>
                        ))}
                      </ul>
                      <p>
                        Aucune validation humaine indépendante. Tokens connus :{' '}
                        {run.result.model_usage.tokens_known} ; appels sans consommation exacte :{' '}
                        {run.result.model_usage.unknown_usage_calls}.
                      </p>
                    </details>
                  </section>
                )}
                <details className="ma-fold">
                  <summary>Consulter les {run.evidence.length} sources retrouvées</summary>
                  {run.evidence.map((e) => (
                    <details id={'proof-' + e.source_id} key={e.source_id}>
                      <summary>
                        {e.source_id} · PDF {e.pdf_page_start}–{e.pdf_page_end} ·{' '}
                        {e.legal_text_reference || 'Référence non identifiée'}{' '}
                        {e.article_number ? '· article ' + e.article_number : ''}
                      </summary>
                      <p>Origine : {roles[e.discovered_by] || 'Recherche initiale'}</p>
                      <blockquote>{e.source_text}</blockquote>
                      <p>{e.hierarchy_path.join(' › ')}</p>
                      <a
                        target="_blank"
                        rel="noreferrer"
                        href={'/api/v1/documents/pdf#page=' + e.pdf_page_start}
                      >
                        Consulter la page PDF {e.pdf_page_start}
                      </a>
                      <details>
                        <summary>Provenance technique et contexte</summary>
                        <p>{e.context_description || 'Aucun contexte supplémentaire identifié.'}</p>
                        <p>
                          Méthode : {e.retrieval_method} · rang : {e.rank} · score de recherche :{' '}
                          {e.score}. Le score RRF ou cosinus n’est pas une note scientifique.
                        </p>
                        <pre>
                          {JSON.stringify(
                            { offsets: e.source_offsets, index: e.index_version },
                            null,
                            2,
                          )}
                        </pre>
                      </details>
                    </details>
                  ))}
                </details>

                <details className="ma-fold ma-execution-details">
                  <summary>Voir les vérifications et les détails de l’exécution</summary>
                  <p>
                    Statut technique : {run.status}
                    {run.error ? ' · ' + run.error.error_code : ''}. Ces contrôles ne remplacent pas
                    une revue juridique humaine.
                  </p>
                  {run.drafts.length > 0 && (
                    <>
                      {' '}
                      <section>
                        <h2>Versions et cycles de correction</h2>
                        {!run.drafts.length && <p>Aucune version rédigée.</p>}
                        {run.drafts.map((d, i) => {
                          const previous = run.drafts[i - 1];
                          const changed = d.legal_claims.filter(
                            (c) =>
                              !previous?.legal_claims.some(
                                (p) =>
                                  p.claim_id === c.claim_id &&
                                  JSON.stringify(p) === JSON.stringify(c),
                              ),
                          );
                          return (
                            <details key={d.draft_id}>
                              <summary>
                                Cycle {d.iteration} ·{' '}
                                {i === 0
                                  ? 'Draft initial non vérifié'
                                  : changed.length + ' affirmations ajoutées ou modifiées'}
                              </summary>
                              <p>{d.summary}</p>
                              <ol>
                                {d.subquestions.map((q, n) => (
                                  <li key={n}>{q}</li>
                                ))}
                              </ol>
                              {d.legal_claims.map((c) => (
                                <blockquote key={c.claim_id}>
                                  <strong>{c.claim_id}</strong> {c.text}
                                  {c.proofs.map((p, n) => (
                                    <p key={n}>
                                      <a href={'#proof-' + p.source_id}>[{p.source_id}]</a> · page{' '}
                                      {p.page} · « {p.quote} »
                                    </p>
                                  ))}
                                </blockquote>
                              ))}
                              <p>{d.recommendation}</p>
                            </details>
                          );
                        })}
                      </section>
                      <section>
                        <h2>Remarques et corrections</h2>
                        {!run.findings.length && (
                          <p>
                            Aucune remarque enregistrée ; cela ne prouve pas la validité juridique.
                          </p>
                        )}
                        {run.findings.map((f) => (
                          <details key={f.finding_id}>
                            <summary>
                              {f.severity} · {roles[f.agent_id]} · cycle {f.iteration} ·{' '}
                              {f.resolved ? 'Résolue par contrôle' : 'À examiner'}
                            </summary>
                            <p>{f.description}</p>
                            <p>Correction proposée : {f.proposed_correction}</p>
                          </details>
                        ))}
                      </section>
                    </>
                  )}
                  {run.timing && (
                    <details>
                      <summary>Durées et budget</summary>
                      <pre>{JSON.stringify(run.timing, null, 2)}</pre>
                    </details>
                  )}
                  <section>
                    <h2>Chronologie des interactions</h2>
                    <ol className="ma-timeline">
                      {run.events.map((e) => (
                        <li key={e.sequence}>
                          <time>{new Date(e.timestamp).toLocaleTimeString('fr-FR')}</time>
                          <strong>{eventLabels[e.event_type] || e.event_type}</strong>
                          <span>
                            {roles[e.agent_id || ''] || 'Orchestrateur'} · cycle {e.iteration}{' '}
                            {e.verdict
                              ? '· ' +
                                (statusLabels[e.verdict] ||
                                  (
                                    {
                                      PASS: 'Satisfait',
                                      FAIL: 'Non satisfait',
                                      UNCERTAIN: 'Incertain',
                                      REVISION_REQUIRED: 'Révision requise',
                                      AUTOMATED_ESTIMATE: 'Estimation automatisée',
                                    } as Record<string, string>
                                  )[e.verdict] ||
                                  e.verdict)
                              : ''}
                          </span>
                        </li>
                      ))}
                    </ol>
                    <div className="toolbar">
                      <a download href={'/api/v1/multiagent/runs/' + run.run_id + '/logs'}>
                        Télécharger les logs JSONL
                      </a>
                      {['json', 'html', 'pdf'].map((f) => (
                        <a
                          key={f}
                          href={'/api/v1/multiagent/runs/' + run.run_id + '/export?format=' + f}
                          target="_blank"
                          rel="noreferrer"
                        >
                          Rapport {f.toUpperCase()}
                        </a>
                      ))}
                    </div>
                  </section>
                </details>
              </>
            )}
          </div>
        </div>
        <p className="muted">
          Les réponses reposent sur le corpus fin 2023. Les contrôles sont automatisés et ne
          constituent pas une validation juridique indépendante.
        </p>
      </main>
    </div>
  );
}
