'use client';

import { useQuery } from '@tanstack/react-query';
import { Bar, BarChart, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../../lib/api';

const methods: Record<string, string> = {
  fixed: 'Fixe',
  recursive: 'Récursif',
  semantic: 'Sémantique',
  hybrid: 'Hybride',
};
const modes: Record<string, string> = { baseline: 'Original', contextualized: 'Enrichi' };
const metrics: Record<string, string> = {
  precision_at_k: 'Précision@K',
  recall_at_k: 'Rappel@K',
  mrr: 'MRR',
  ndcg: 'nDCG@K',
  hit_rate: 'Taux de succès',
  source_character_coverage: 'Couverture des caractères source',
  latency_ms: 'Latence (ms)',
};
const types: Record<string, string> = {
  non_renseigne: 'Type non renseigné',
  article: 'Article précis',
  multi_passage: 'Plusieurs passages',
  factuelle: 'Question factuelle',
  factual: 'Question factuelle',
  regulatory_obligation: 'Obligation réglementaire',
  contexte_juridique: 'Contexte juridique',
  contextual: 'Contexte juridique',
};
type Summary = {
  conclusion: string;
  observed_leaders: { mode: string; metric: string; value: number; methods: string[] }[];
  by_question_type: {
    question_type: string;
    method: string;
    mode: string;
    questions: number;
    mrr?: number;
    recall_at_k?: number;
  }[];
  hierarchical_effects: {
    method: string;
    mode: string;
    questions: number;
    coverage_difference?: number;
    baseline_context_coverage?: number;
    expanded_reference_coverage?: number;
    expansion_ms?: number;
    seed_context_tokens?: number;
    expanded_context_tokens?: number;
  }[];
};
const measured = (value: number | undefined, digits = 3) =>
  value === undefined ? 'Non mesuré' : value.toFixed(digits);

export function ScientificSummary({ benchmarkId }: { benchmarkId: string }) {
  const summary = useQuery({
    queryKey: ['scientific-summary', benchmarkId],
    queryFn: () => api<Summary>('benchmarks/' + benchmarkId + '/summary'),
    enabled: !!benchmarkId,
    retry: 1,
  });
  if (!benchmarkId) return null;
  return (
    <section aria-label="Synthèse scientifique de l’expérience">
      <h2>Synthèse scientifique de l’expérience</h2>
      {summary.isPending && <p>Calcul de la synthèse enregistrée…</p>}
      {summary.error && <p role="alert">Synthèse indisponible : {summary.error.message}</p>}
      {summary.data && (
        <>
          <p>{summary.data.conclusion}</p>
          <p className="muted">
            Références relues par un agent ou déclarées dans l’interface ; aucune certification
            humaine indépendante. Le classement descriptif conserve les égalités et ne démontre pas
            une supériorité générale.
          </p>
          <h3>Meilleurs scores observés par mode</h3>
          <div className="table-scroll">
            <table aria-label="Meilleurs scores observés">
              <thead>
                <tr>
                  <th>Mode</th>
                  <th>Mesure</th>
                  <th>Méthodes à égalité</th>
                  <th>Valeur</th>
                </tr>
              </thead>
              <tbody>
                {(summary.data.observed_leaders || []).map((row) => (
                  <tr key={row.mode + row.metric}>
                    <td>{modes[row.mode] || row.mode}</td>
                    <td>{metrics[row.metric] || row.metric}</td>
                    <td>{row.methods.map((m) => methods[m] || m).join(', ')}</td>
                    <td>{measured(row.value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <details>
            <summary>Résultats par type de question</summary>
            <p>
              La catégorie provient des annotations enregistrées. Les questions sans catégorie
              explicite restent non renseignées.
            </p>
            <div className="table-scroll">
              <table aria-label="Résultats par type de question">
                <thead>
                  <tr>
                    <th>Type</th>
                    <th>Méthode</th>
                    <th>Mode</th>
                    <th>Questions</th>
                    <th>MRR</th>
                    <th>Rappel</th>
                  </tr>
                </thead>
                <tbody>
                  {(summary.data.by_question_type || []).map((row) => (
                    <tr key={row.question_type + row.method + row.mode}>
                      <td>{types[row.question_type] || 'Autre catégorie déclarée'}</td>
                      <td>{methods[row.method] || row.method}</td>
                      <td>{modes[row.mode] || row.mode}</td>
                      <td>{row.questions}</td>
                      <td>{measured(row.mrr)}</td>
                      <td>{measured(row.recall_at_k)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
          <h3>Effet des parents et voisins</h3>
          {!summary.data.hierarchical_effects?.length ? (
            <p>
              Cette expérience mesure le classement vectoriel. Sélectionnez une expérience
              hiérarchique pour consulter l’effet du contexte étendu.
            </p>
          ) : (
            <>
              <p>
                Couverture des références avant et après expansion, dans le budget de contexte
                enregistré. Les rangs vectoriels restent inchangés. Les mesures absentes des
                archives restent « Non mesuré ».
              </p>
              <ResponsiveContainer width="100%" height={320}>
                <BarChart
                  data={summary.data.hierarchical_effects.map((row) => ({
                    ...row,
                    label:
                      (methods[row.method] || row.method) + ' · ' + (modes[row.mode] || row.mode),
                  }))}
                >
                  <XAxis
                    dataKey="label"
                    angle={-40}
                    textAnchor="end"
                    height={100}
                    interval={0}
                    tick={{ fontSize: 10 }}
                  />
                  <YAxis domain={[0, 1]} />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="baseline_context_coverage"
                    name="Couverture des graines"
                    fill="#546e9c"
                  />
                  <Bar
                    dataKey="expanded_reference_coverage"
                    name="Couverture étendue"
                    fill="#287969"
                  />
                </BarChart>
              </ResponsiveContainer>
              <div className="table-scroll">
                <table aria-label="Mesures de l’expansion hiérarchique">
                  <thead>
                    <tr>
                      <th>Méthode</th>
                      <th>Mode</th>
                      <th>Variation couverture</th>
                      <th>Expansion (ms)</th>
                      <th>Tokens initiaux</th>
                      <th>Tokens étendus</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.data.hierarchical_effects.map((row) => (
                      <tr key={row.method + row.mode}>
                        <td>{methods[row.method] || row.method}</td>
                        <td>{modes[row.mode] || row.mode}</td>
                        <td>{measured(row.coverage_difference)}</td>
                        <td>{measured(row.expansion_ms, 2)}</td>
                        <td>{measured(row.seed_context_tokens, 1)}</td>
                        <td>{measured(row.expanded_context_tokens, 1)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
