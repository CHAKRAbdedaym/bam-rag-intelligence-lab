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
  question: Record<string, { score: number | null; metrics: Metrics | null }>;
  unavailable_reason: string;
  notice: string;
  historical: Ranking;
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
}: {
  scores?: ComparisonScores;
  initialMode?: string;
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
    <section aria-label="Scores scientifiques">
      <h2>Classement scientifique /100</h2>
      <p>
        100 × (0,35 × nDCG@5 + 0,30 × Rappel@5 + 0,20 × Précision@5 + 0,15 × MRR). Cette note ne
        provient ni du cosinus ni du score RRF.
      </p>
      {scores && (
        <>
          <h3>Question courante</h3>
          {Object.entries(scores.question).some(([, v]) => v.score !== null) ? (
            <ul>
              {Object.entries(scores.question).map(([m, v]) => (
                <li key={m}>
                  {labels[m]} : {v.score?.toFixed(2) ?? 'Indisponible'} /100 · Précision@5{' '}
                  {v.metrics?.precision_at_k.toFixed(3)} · Rappel@5{' '}
                  {v.metrics?.recall_at_k.toFixed(3)} · MRR {v.metrics?.mrr.toFixed(3)} · nDCG@5{' '}
                  {v.metrics?.ndcg.toFixed(3)}
                </li>
              ))}
            </ul>
          ) : (
            <p>{scores.unavailable_reason}</p>
          )}
        </>
      )}
      <h3>Référence historique du benchmark — distincte de la question courante</h3>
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
            <table>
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
    </section>
  );
}
