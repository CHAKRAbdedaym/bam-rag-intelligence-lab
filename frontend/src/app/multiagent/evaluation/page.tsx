'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { Button } from '../../../components/ui/button';
import { api } from '../../../lib/api';
import { PhaseHeader, statusLabels, failureExplanation } from '../shared';
import '../multiagent.css';
type Case = {
  question_id: string;
  business_scenario: string;
  question: string;
  relevant_legal_sources: { page: number; text: string }[];
};
type Row = {
  question_id: string;
  configuration: string;
  run_id?: string;
  status: string;
  duration_ms?: number;
  iterations?: number;
  corrections?: number;
  provider_error?: { error_code: string; error: string };
  evaluation_error?: { error_code: string; error: string };
  quality?: { score: number; issues_resolved: string[]; valid_options: string[] };
};
type Evaluation = {
  id: string;
  status: string;
  created_at: string;
  stop_reason?: string;
  llm_attempts: number;
  rows?: Row[];
  summary: {
    paired_questions: number;
    paired_mean_difference: number | null;
    conclusion: string;
    groups: {
      configuration: string;
      executed: number;
      scored: number;
      mean_score: number | null;
      mean_duration_ms: number | null;
      median_duration_ms: number | null;
      mean_options: number | null;
      mean_issues: number | null;
      validation_rate: number | null;
      known_tokens: number;
    }[];
  };
};
export default function EvaluationPage() {
  const [cases, setCases] = useState<Case[]>([]),
    [history, setHistory] = useState<Evaluation[]>([]),
    [selected, setSelected] = useState<Evaluation>(),
    [scenario, setScenario] = useState('MA01'),
    [batch, setBatch] = useState(false),
    [count, setCount] = useState(20),
    [budget, setBudget] = useState(32),
    [confirmed, setConfirmed] = useState(false),
    [error, setError] = useState(''),
    [busy, setBusy] = useState(false);
  async function refresh() {
    const values = await api<Evaluation[]>('multiagent/evaluations');
    setHistory(values);
    return values;
  }
  useEffect(() => {
    let stopped = false;
    refresh()
      .then(async (values) => {
        if (values.length) {
          const value = await api<Evaluation>('multiagent/evaluations/' + values[0].id);
          if (!stopped) setSelected(value);
        }
      })
      .catch(() => setError('Impossible de charger les essais précédents.'));
    api<Case[]>('multiagent/dataset')
      .then(setCases)
      .catch(() => setError('Exemples indisponibles.'));
    return () => {
      stopped = true;
    };
  }, []);
  const selectedId = selected?.id;
  const active = !!selected && ['QUEUED', 'RUNNING'].includes(selected.status);
  useEffect(() => {
    if (!active || !selectedId) return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const next = await api<Evaluation>('multiagent/evaluations/' + selectedId);
        if (!stopped) {
          setSelected(next);
          if (!['QUEUED', 'RUNNING'].includes(next.status)) await refresh();
        }
      } catch {
        if (!stopped) setError('Suivi momentanément indisponible.');
      } finally {
        if (!stopped) timer = setTimeout(poll, 3000);
      }
    }
    timer = setTimeout(poll, 1500);
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [active, selectedId]);
  async function action(f: () => Promise<void>) {
    setBusy(true);
    setError('');
    try {
      await f();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Erreur de traitement.');
    } finally {
      setBusy(false);
    }
  }
  const rows = selected?.rows || [];
  const attempted = rows.filter((r) => r.run_id);
  const scored = rows.filter((r) => r.quality != null);
  const groups = selected?.summary.groups.filter((g) => g.mean_score !== null) || [];
  const failure = attempted.find((r) => r.provider_error || r.evaluation_error);
  const diagnostic = failure?.provider_error || failure?.evaluation_error;
  const chosen = cases.find((c) => c.question_id === scenario);
  return (
    <div className="ma-shell">
      <PhaseHeader />
      <main className="ma-main ma-simple">
        <span className="kicker">Laboratoire de comparaison</span>
        <h1>Comparer une réponse simple et une réponse vérifiée</h1>
        <p>
          Le même scénario est traité une fois par l’assistant seul, puis par les cinq agents. Les
          résultats ne s’affichent que si les réponses ont pu être produites et évaluées.
        </p>
        <div className="ma-tip">
          <strong>Vous souhaitez seulement poser une question ?</strong>
          <Link href="/multiagent">Ouvrir l’analyse juridique →</Link>
        </div>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <div className="ma-evaluation">
          <section>
            <h2>1. Choisir un scénario</h2>
            <label>
              Scénario à tester
              <select value={scenario} onChange={(e) => setScenario(e.target.value)}>
                {cases.map((c) => (
                  <option key={c.question_id} value={c.question_id}>
                    {c.business_scenario}
                  </option>
                ))}
              </select>
            </label>
            {chosen && <p className="ma-scenario-preview">{chosen.question}</p>}
            <details className="ma-fold">
              <summary>Options du test</summary>
              <label>
                <input
                  type="checkbox"
                  checked={batch}
                  onChange={(e) => {
                    setBatch(e.target.checked);
                    setBudget(e.target.checked ? 180 : 32);
                  }}
                />{' '}
                Tester plusieurs scénarios
              </label>
              {batch && (
                <label>
                  Nombre de scénarios
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={count}
                    onChange={(e) => setCount(+e.target.value)}
                  />
                </label>
              )}
              <label>
                Budget total d’appels
                <input
                  type="number"
                  min={2}
                  max={400}
                  value={budget}
                  onChange={(e) => setBudget(+e.target.value)}
                />
              </label>
              <p>
                La comparaison utilise les mêmes sources, le même modèle et les mêmes réglages.
                Aucun index n’est reconstruit.
              </p>
            </details>
            <label className="ma-check">
              <input
                type="checkbox"
                checked={confirmed}
                onChange={(e) => setConfirmed(e.target.checked)}
              />{' '}
              Mon projet Gemini est gratuit, sans facturation activée.
            </label>
            <Button
              className="primary"
              disabled={busy || active || !confirmed || !chosen}
              onClick={() =>
                action(async () => {
                  const value = await api<Evaluation>('multiagent/evaluations/start', {
                    free_tier_confirmed: true,
                    question_ids: batch ? [] : [scenario],
                    max_questions: batch ? count : 1,
                    max_total_calls: budget,
                  });
                  setSelected(value);
                  await refresh();
                })
              }
            >
              {batch ? 'Lancer les tests sélectionnés' : 'Tester ce scénario'}
            </Button>
            <p className="muted">
              Commencez par un seul scénario. Un échec Gemini arrête le test pour éviter des appels
              inutiles.
            </p>
          </section>
          <section>
            <h2>2. Lire les résultats</h2>
            {history.length > 0 && (
              <label>
                Essais précédents
                <select
                  value={selected?.id || ''}
                  onChange={(e) =>
                    action(async () =>
                      setSelected(
                        await api<Evaluation>('multiagent/evaluations/' + e.target.value),
                      ),
                    )
                  }
                >
                  <option value="" disabled>
                    Choisir un essai
                  </option>
                  {history.map((e) => (
                    <option key={e.id} value={e.id}>
                      {new Date(e.created_at).toLocaleString('fr-FR')} ·{' '}
                      {statusLabels[e.status] || e.status}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {!selected && (
              <p className="ma-empty">
                Aucun essai à afficher. Choisissez un scénario et lancez le test.
              </p>
            )}
            {selected && (
              <>
                {active ? (
                  <div className="ma-outcome">
                    <h3 role="status">Test en cours</h3>
                    <p>
                      Les réponses sont en préparation. Vous pourrez retrouver ce test après
                      rechargement.
                    </p>
                    <Button
                      disabled={busy}
                      onClick={() =>
                        action(async () => {
                          await api('multiagent/evaluations/' + selected.id + '/cancel', {});
                        })
                      }
                    >
                      Arrêter le test
                    </Button>
                  </div>
                ) : scored.length === 0 ? (
                  <div className="ma-outcome ma-outcome-warning" role="status">
                    <h3>Aucun résultat à comparer pour cet essai</h3>
                    <p>{failureExplanation(diagnostic?.error_code, selected.stop_reason)}</p>
                    <p>
                      Aucune réponse n’a pu être évaluée. Les valeurs absentes ne sont pas des notes
                      nulles et ne permettent pas de classer les méthodes.
                    </p>
                    <p>
                      Vous pouvez relancer <strong>un seul scénario</strong> avec le bouton
                      ci-dessus. Les anciens essais sont conservés.
                    </p>
                    {failure?.run_id && (
                      <Link href={'/multiagent?run=' + failure.run_id}>
                        Voir les sources retrouvées et la cause de l’arrêt →
                      </Link>
                    )}
                  </div>
                ) : (
                  <>
                    <h3>Résultats disponibles</h3>
                    <p>
                      {selected.summary.paired_questions} scénario(s) avec les deux résultats
                      évalués · notes estimées automatiquement, sans certification juridique.
                    </p>
                    <div className="ma-result-cards">
                      {selected.summary.groups.map((g) => (
                        <div key={g.configuration}>
                          <h3>
                            {g.configuration === 'baseline' ? 'Assistant seul' : 'Cinq agents'}
                          </h3>
                          <strong>
                            {g.mean_score == null
                              ? 'Pas encore évalué'
                              : g.mean_score.toFixed(1) + ' /100'}
                          </strong>
                          <small>{g.scored} réponse(s) évaluée(s)</small>
                        </div>
                      ))}
                    </div>
                    {groups.length > 0 && (
                      <div className="ma-chart">
                        <ResponsiveContainer>
                          <BarChart
                            data={groups.map((g) => ({
                              name:
                                g.configuration === 'baseline' ? 'Assistant seul' : 'Cinq agents',
                              score: g.mean_score,
                            }))}
                          >
                            <XAxis dataKey="name" />
                            <YAxis domain={[0, 100]} />
                            <Tooltip />
                            <Bar dataKey="score" name="Qualité estimée /100" fill="#16816b" />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    )}
                    <p>
                      {selected.summary.paired_questions === 0
                        ? 'La comparaison reste incomplète : il manque au moins un résultat pour un même scénario.'
                        : selected.summary.conclusion}
                    </p>
                    <div className="table-scroll">
                      <table aria-label="Résultats évalués">
                        <thead>
                          <tr>
                            <th>Scénario</th>
                            <th>Approche</th>
                            <th>Qualité estimée</th>
                            <th>Problèmes traités</th>
                            <th>Options justifiées</th>
                            <th>Réponse</th>
                          </tr>
                        </thead>
                        <tbody>
                          {scored.map((r) => (
                            <tr key={r.question_id + r.configuration}>
                              <th>{r.question_id}</th>
                              <td>
                                {r.configuration === 'baseline' ? 'Assistant seul' : 'Cinq agents'}
                              </td>
                              <td>{r.quality?.score.toFixed(1)} /100</td>
                              <td>{r.quality?.issues_resolved.length}</td>
                              <td>{r.quality?.valid_options.length}</td>
                              <td>
                                <Link href={'/multiagent?run=' + r.run_id}>Consulter</Link>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </>
                )}
                <details className="ma-fold">
                  <summary>Détails techniques de cet essai</summary>
                  <p>
                    Statut : {statusLabels[selected.status] || selected.status}. {attempted.length}{' '}
                    configuration(s) commencée(s) sur {rows.length} · {selected.llm_attempts}{' '}
                    appel(s) tenté(s) · {scored.length} résultat(s) évalué(s).
                  </p>
                  {diagnostic && (
                    <p>
                      Diagnostic : {diagnostic.error_code} · {diagnostic.error}
                    </p>
                  )}
                  {attempted.length > 0 && (
                    <div className="table-scroll">
                      <table aria-label="Diagnostic des essais">
                        <thead>
                          <tr>
                            <th>Scénario</th>
                            <th>Approche</th>
                            <th>État</th>
                            <th>Temps écoulé</th>
                            <th>Sources</th>
                          </tr>
                        </thead>
                        <tbody>
                          {attempted.map((r) => (
                            <tr key={r.question_id + r.configuration}>
                              <th>{r.question_id}</th>
                              <td>
                                {r.configuration === 'baseline' ? 'Assistant seul' : 'Cinq agents'}
                              </td>
                              <td>{statusLabels[r.status] || r.status}</td>
                              <td>
                                {r.duration_ms == null
                                  ? 'Non mesuré'
                                  : (r.duration_ms / 1000).toFixed(1) + ' s'}
                              </td>
                              <td>
                                <Link href={'/multiagent?run=' + r.run_id}>Ouvrir</Link>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                  {['BLOCKED', 'PARTIAL', 'FAILED'].includes(selected.status) && (
                    <Button
                      disabled={busy}
                      onClick={() =>
                        action(async () => {
                          setSelected(
                            await api<Evaluation>(
                              'multiagent/evaluations/' + selected.id + '/resume',
                              {},
                            ),
                          );
                          await refresh();
                        })
                      }
                    >
                      Reprendre uniquement les configurations non exécutées
                    </Button>
                  )}
                </details>
                <details className="ma-fold">
                  <summary>Exporter cet essai</summary>
                  <div className="toolbar">
                    {['json', 'csv', 'html', 'pdf'].map((f) => (
                      <a
                        key={f}
                        href={
                          '/api/v1/multiagent/evaluations/' + selected.id + '/export?format=' + f
                        }
                        target="_blank"
                        rel="noreferrer"
                      >
                        Rapport {f.toUpperCase()}
                      </a>
                    ))}
                  </div>
                  <p>
                    Le rapport indique aussi les configurations non exécutées et les limites du
                    test.
                  </p>
                </details>
              </>
            )}
          </section>
          <details className="ma-fold">
            <summary>Comment les réponses sont-elles évaluées ?</summary>
            <p>
              La grille attribue 30 points à la couverture des problématiques, 25 aux options
              pertinentes, 20 au fondement juridique, 15 à la cohérence et 10 à la synthèse. Une
              erreur juridique critique détectée impose un score nul. Ce sont des estimations
              automatisées, distinctes du score historique de recherche documentaire.
            </p>
            <p>
              Les vingt scénarios reposent sur des passages du PDF relus par agent, sans annotation
              juridique humaine indépendante. Une réponse plus longue n’est pas automatiquement
              meilleure.
            </p>
          </details>
          <details className="ma-fold">
            <summary>Consulter les 20 scénarios et leurs sources</summary>
            {cases.map((c) => (
              <details key={c.question_id}>
                <summary>
                  {c.question_id} · {c.business_scenario}
                </summary>
                <p>{c.question}</p>
                {c.relevant_legal_sources.map((r, i) => (
                  <blockquote key={i}>
                    <a
                      href={'/api/v1/documents/pdf#page=' + r.page}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Page PDF {r.page}
                    </a>
                    <p>{r.text}</p>
                  </blockquote>
                ))}
              </details>
            ))}
          </details>
        </div>
      </main>
    </div>
  );
}
