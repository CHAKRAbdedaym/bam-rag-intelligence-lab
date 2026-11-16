'use client';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { useState } from 'react';
type Metrics = {
  precision_at_k: number;
  recall_at_k: number;
  mrr: number;
  ndcg: number;
  latency_ms?: number;
};
type Row = Metrics & { method: string; mode: string; score: number; questions: number };
type Ranking = { rows: Row[]; notice: string; status?: string };
export type ComparisonScores = {
  question: Record<
    string,
    {
      score: number | null;
      metrics: Metrics | null;
      passage_correct: boolean | null;
      first_relevant_rank: number | null;
      latency_ms: number | null;
    }
  >;
  top_k: number;
  references: {
    page: number;
    start: number;
    end: number;
    text: string | null;
    article_number?: string | null;
    legal_text_reference?: string | null;
    hierarchy_path: string[];
  }[];
  leaders: string[];
  conclusion: string;
  annotation_status: string | null;
  reference_association: string;
  precision_definition: string;
  historical_difference: string;
  latency_tiebreak: string | null;
  unavailable_reason: string;
  notice: string;
  historical: Ranking & { top_k?: number; metric_version?: string; benchmark_ids?: string[] };
};
const labels: Record<string, string> = {
  fixed: 'Fixe',
  recursive: 'Récursif',
  semantic: 'Sémantique',
  hybrid: 'Hybride',
};
export function ScientificScoreboard({
  scores,
  initialMode = 'baseline',
  scope = 'all',
  onChooseReference,
}: {
  scores?: ComparisonScores;
  initialMode?: string;
  scope?: 'all' | 'question' | 'historical';
  onChooseReference?: () => void;
}) {
  const [mode, setMode] = useState(initialMode);
  const query = useQuery({
    queryKey: ['scientific-scores'],
    queryFn: () => api<Ranking>('scientific-scores'),
    enabled: !scores,
    staleTime: 60000,
  });
  const ranking = scores?.historical || query.data;
  const rows = ranking?.rows.filter((r) => r.mode === mode) || [];
  return (
    <section
      className="scientific-scoreboard"
      aria-label={scope === 'historical' ? 'Résultats globaux' : 'Scores scientifiques'}
    >
      <h2>
        {scope === 'historical'
          ? 'Résultats globaux sur le jeu de questions'
          : 'Classement scientifique /100'}
      </h2>
      {scope !== 'historical' && scores && (
        <>
          <div className="question-verdict">
            <div>
              <span className="kicker">Résultat de la question · K={scores.top_k}</span>
              <h3>Meilleure méthode pour cette question</h3>
              <p role="status">{scores.conclusion}</p>
              {scores.latency_tiebreak && (
                <small>
                  À note égale, latence la plus faible : {labels[scores.latency_tiebreak]}.
                  L’égalité de pertinence est conservée.
                </small>
              )}
            </div>
            {scores.leaders.length > 0 && (
              <div className="verdict-score">
                {scores.question[scores.leaders[0]]?.score?.toFixed(2)}
                <small>/100</small>
              </div>
            )}
          </div>
          <h3>Référence attendue</h3>
          {scores.references.length ? (
            <>
              <p className="reference-status">
                Statut : {scores.annotation_status}. {scores.reference_association}.
              </p>
              {scores.references.map((r, i) => (
                <blockquote className="reference-quote" key={i}>
                  <p>{r.text || 'Texte de référence non disponible dans le cache documentaire.'}</p>
                  <p>
                    {r.legal_text_reference
                      ? `Référence juridique : ${r.legal_text_reference} · `
                      : ''}
                    {r.article_number ? `Article ${r.article_number} · ` : ''}
                    <a
                      href={`/api/v1/documents/pdf#page=${r.page}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Page PDF {r.page}
                    </a>{' '}
                    · offsets [{r.start}, {r.end}[
                  </p>
                  <details>
                    <summary>Hiérarchie et provenance</summary>
                    <small>{r.hierarchy_path.join(' › ')}</small>
                  </details>
                </blockquote>
              ))}
            </>
          ) : (
            <p>Cette question ne dispose pas encore d’une référence de validation.</p>
          )}
          <h3>Pertinence pour la question courante — K={scores.top_k}</h3>
          {!Object.values(scores.question).some((v) => v.metrics !== null) && (
            <div className="method-guide" role="note">
              <p>
                La recherche a bien été effectuée. Sans passage de référence associé à cette
                question, il est impossible de calculer honnêtement sa précision, son rappel ou sa
                note /100. Les temps et les passages retrouvés restent disponibles ci-dessous.
              </p>
              <p>
                Choisissez une question du jeu d’évaluation, puis relancez la comparaison pour
                obtenir ces métriques. Les notes du benchmark global restent disponibles plus bas.
              </p>
              {onChooseReference && (
                <button type="button" onClick={onChooseReference}>
                  Choisir une question évaluée
                </button>
              )}
            </div>
          )}
          <details>
            <summary>Comment lire le score ?</summary>
            <p>
              100 × (0,35 × nDCG@K + 0,30 × Rappel@K + 0,20 × Précision@K + 0,15 × MRR). Convention,
              pas une probabilité d’exactitude.
            </p>
            <p className="muted">{scores.precision_definition}</p>
          </details>
          <div className="table-scroll">
            <table aria-label="Pertinence par question">
              <thead>
                <tr>
                  <th>Méthode</th>
                  <th>Passage correct ?</th>
                  <th>Premier rang pertinent</th>
                  <th>Précision@{scores.top_k}</th>
                  <th>Rappel@{scores.top_k}</th>
                  <th>MRR</th>
                  <th>nDCG@{scores.top_k}</th>
                  <th>Score /100</th>
                  <th>Temps</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(scores.question).map(([m, v]) => (
                  <tr key={m} className={scores.leaders.includes(m) ? 'best-row' : undefined}>
                    <th>{labels[m]}</th>
                    {v.metrics === null ? (
                      <td colSpan={7}>
                        Score non disponible : aucune référence associée à cette question.
                      </td>
                    ) : (
                      <>
                        <td>
                          {v.passage_correct === null
                            ? 'Non évaluable'
                            : v.passage_correct
                              ? 'Oui'
                              : 'Non'}
                        </td>
                        <td>{v.first_relevant_rank ?? 'Non retrouvé'}</td>
                        <td>{v.metrics?.precision_at_k.toFixed(3) ?? '—'}</td>
                        <td>{v.metrics?.recall_at_k.toFixed(3) ?? '—'}</td>
                        <td>{v.metrics?.mrr.toFixed(3) ?? '—'}</td>
                        <td>{v.metrics?.ndcg.toFixed(3) ?? '—'}</td>
                        <td>{v.score?.toFixed(2) ?? 'Score non disponible'}</td>
                      </>
                    )}
                    <td>{v.latency_ms == null ? 'Non mesuré' : `${v.latency_ms.toFixed(1)} ms`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {Object.values(scores.question).some((v) => v.score !== null) && (
            <div
              style={{ height: 190, minWidth: 0 }}
              aria-label="Graphique des scores de la question"
            >
              <ResponsiveContainer>
                <BarChart
                  data={Object.entries(scores.question)
                    .filter(([, v]) => v.score !== null)
                    .map(([m, v]) => ({ label: labels[m], score: v.score }))}
                >
                  <XAxis dataKey="label" />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="score" name="Score de la question /100" fill="#16816b" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
          {!Object.values(scores.question).some((v) => v.score !== null) && (
            <p>{scores.unavailable_reason}</p>
          )}
          <p className="muted">{scores.notice}</p>
        </>
      )}
      {scope !== 'question' && (
        <>
          <span className="kicker">Observation globale · benchmark enregistré</span>
          <p>
            {scores?.historical_difference ||
              'Benchmark global enregistré à K=5 ; distinct de la question courante.'}
          </p>
          <details>
            <summary>Protocole et versions du benchmark</summary>
            <p>
              Protocole historique : {scores?.historical.metric_version || 'source-coverage-v3'} ·
              versions :{' '}
              {scores?.historical.benchmark_ids?.join(', ') || 'voir les expériences enregistrées'}.
            </p>
            <p>100 × (0,35 × nDCG@5 + 0,30 × Rappel@5 + 0,20 × Précision@5 + 0,15 × MRR).</p>
          </details>
          {rows.length > 0 && (
            <p>
              Méthode(s) au meilleur score global observé :{' '}
              {rows
                .filter((r) => Math.abs(r.score - Math.max(...rows.map((x) => x.score))) < 1e-9)
                .map((r) => labels[r.method])
                .join(', ')}
              . Aucune supériorité statistique générale démontrée.
            </p>
          )}
          <label>
            Mode du classement{' '}
            <select value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="baseline">Original · Baseline</option>
              <option value="contextualized">Enrichi · Contextualized</option>
            </select>
          </label>
          {query.isError && <p role="alert">Impossible de charger les scores enregistrés.</p>}
          {!rows.length ? (
            <p>Aucun benchmark compatible disponible pour ce mode.</p>
          ) : (
            <>
              <div className="table-scroll">
                <table aria-label="Benchmark historique K=5">
                  <thead>
                    <tr>
                      <th>Méthode</th>
                      <th>Score /100</th>
                      <th>Précision@5</th>
                      <th>Rappel@5</th>
                      <th>MRR</th>
                      <th>nDCG@5</th>
                      <th>Latence moyenne</th>
                      <th>Questions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={r.method}>
                        <th>{labels[r.method]}</th>
                        {(['score', 'precision_at_k', 'recall_at_k', 'mrr', 'ndcg'] as const).map(
                          (k) => (
                            <td key={k}>
                              {r[k] === Math.max(...rows.map((x) => x[k])) ? (
                                <strong title="Meilleure valeur observée">
                                  {r[k].toFixed(k === 'score' ? 2 : 3)}
                                </strong>
                              ) : (
                                r[k].toFixed(k === 'score' ? 2 : 3)
                              )}
                            </td>
                          ),
                        )}
                        <td>{r.latency_ms?.toFixed(1)} ms</td>
                        <td>{r.questions}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div style={{ height: 240, width: '100%', minWidth: 0 }}>
                <ResponsiveContainer>
                  <BarChart data={rows.map((r) => ({ ...r, label: labels[r.method] }))}>
                    <XAxis dataKey="label" />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Bar dataKey="score" name="Score conventionnel /100" fill="#16816b" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </>
          )}
          {!rows.some((r) => r.method === 'hybrid') && (
            <p>
              Hybride : score historique indisponible tant que son benchmark compatible n’est pas
              terminé.
            </p>
          )}
          <p className="muted">
            {ranking?.notice || scores?.notice} {ranking?.status}
          </p>
        </>
      )}
    </section>
  );
}
