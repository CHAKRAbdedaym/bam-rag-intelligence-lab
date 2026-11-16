'use client';
import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Presentation } from 'lucide-react';
import { api } from '../../lib/api';
import { Button } from '../../components/ui/button';
export type ResearchStatus = {
  documents: { name: string; pages: number; processed_pages: number }[];
  indexes: { active?: boolean; method: string; mode: string; count: number; pages: number }[];
  embedding_model: string;
  gemini_configured: boolean;
  gemini_model: string;
  services: Record<string, string>;
};
export type ResearchScores = {
  rows: {
    method: string;
    mode: string;
    score: number;
    questions: number;
    precision_at_k: number;
    recall_at_k: number;
    mrr: number;
    ndcg: number;
    latency_ms: number;
  }[];
  notice: string;
  top_k?: number;
  benchmark_ids?: string[];
};
export const STRATEGIES = [
  {
    key: 'fixed',
    name: 'Découpage fixe',
    short: 'Fixe',
    description: 'Une fenêtre constante, un chevauchement contrôlé.',
    principle: 'Régularité des tailles',
    tab: 1,
  },
  {
    key: 'recursive',
    name: 'Découpage récursif',
    short: 'Récursif',
    description: 'La structure et les paragraphes guident les frontières.',
    principle: 'Continuité documentaire',
    tab: 2,
  },
  {
    key: 'semantic',
    name: 'Découpage sémantique',
    short: 'Sémantique',
    description: 'Les changements de sens séparent les passages.',
    principle: 'Cohérence des thèmes',
    tab: 3,
  },
  {
    key: 'hybrid',
    name: 'Fusion hybride RRF',
    short: 'Hybride',
    description: 'Trois recherches, un classement fusionné et dédupliqué.',
    principle: 'Ensemble de retrieval, sans nouvel index',
    tab: 4,
  },
];
export function ResearchOverview({
  status,
  onNavigate,
}: {
  status?: ResearchStatus;
  onNavigate: (tab: number) => void;
}) {
  const science = useQuery({
    queryKey: ['scientific-scores'],
    queryFn: () => api<ResearchScores>('scientific-scores'),
    staleTime: 60000,
  });
  const active = status?.indexes.filter((i) => i.active) || [];
  const count = new Set(active.map((i) => i.method)).size;
  const hybrid = ['fixed', 'recursive', 'semantic'].every((m) =>
    active.some((i) => i.method === m),
  );
  const rows = science.data?.rows.filter((r) => r.mode === 'contextualized') || [];
  const best = rows.length ? Math.max(...rows.map((r) => r.score)) : null;
  const leaders = rows.filter((r) => r.score === best);
  const format = (v: number | undefined) => (v === undefined ? '—' : v.toLocaleString('fr-FR'));
  return (
    <>
      <div className="dashboard-actions">
        <Button className="primary" onClick={() => onNavigate(4)}>
          Poser une question <ArrowRight size={16} />
        </Button>
        <Button onClick={() => onNavigate(5)}>Comparer les méthodes</Button>
        <Link className="text-link" href="/presentation">
          <Presentation size={16} /> Mode Présentation
        </Link>
      </div>
      <div className="metrics-grid" aria-label="État réel de la plateforme" aria-busy={!status}>
        {[
          [
            'Pages du corpus',
            format(status?.documents[0]?.pages),
            'Édition mise à jour à fin 2023',
          ],
          [
            'Pages traitées',
            format(status?.documents[0]?.processed_pages),
            'Extraction du document source',
          ],
          [
            'Index vectoriels',
            status ? format(active.length) : '—',
            'Collections actives et versionnées',
          ],
          [
            'Stratégies de recherche',
            status ? format(count + (hybrid ? 1 : 0)) : '—',
            'Segmentations et fusion des classements',
          ],
          ['Embeddings', status?.embedding_model || '—', 'Modèle local déclaré par le serveur'],
          [
            'Gemini',
            status ? (status.gemini_configured ? 'Configuré' : 'Non configuré') : '—',
            status?.gemini_model || 'Configuration serveur',
          ],
        ].map(([label, value, detail], i) => (
          <article className="metric" key={label}>
            <span className="metric-label">{label}</span>
            <strong className={i === 4 ? 'metric-value metric-value-text' : 'metric-value'}>
              {value}
            </strong>
            <small>{detail}</small>
          </article>
        ))}
      </div>
      <div className="dashboard-research-row">
        <section className="corpus-note">
          <span className="kicker">Document de référence</span>
          <h2>Un corpus, des sources vérifiables.</h2>
          <p>{status?.documents[0]?.name || 'Aucun document disponible pour le moment.'}</p>
          <small>
            L’édition fin 2023 constitue le périmètre étudié ; elle ne garantit pas l’état actuel du
            droit.
          </small>
          <Button variant="ghost" onClick={() => onNavigate(6)}>
            Ouvrir l’explorateur <ArrowRight size={15} />
          </Button>
        </section>
        <section className="benchmark-note">
          <span className="kicker">Résultat expérimental · contextualisé</span>
          <h2>Meilleure note observée</h2>
          {best === null ? (
            <p>
              {science.isPending
                ? 'Lecture des résultats enregistrés…'
                : science.isError
                  ? 'Résultats enregistrés indisponibles.'
                  : 'Aucun benchmark contextualisé disponible.'}
            </p>
          ) : (
            <>
              <div className="benchmark-number">
                {best.toFixed(2)}
                <span>/100</span>
              </div>
              <p>
                {leaders
                  .map((r) => STRATEGIES.find((s) => s.key === r.method)?.short || r.method)
                  .join(' · ')}{' '}
                · {leaders[0]?.questions} questions · K={science.data?.top_k ?? '—'}
              </p>
              <small>
                Annotations relues par agent. Aucune supériorité statistique générale démontrée.
              </small>
            </>
          )}
          <Button variant="ghost" onClick={() => onNavigate(7)}>
            Voir l’évaluation complète <ArrowRight size={15} />
          </Button>
        </section>
      </div>
      <div className="section-heading">
        <div>
          <span className="kicker">Méthodologie</span>
          <h2>Quatre façons d’explorer le même corpus</h2>
        </div>
        <small>Trois segmentations. Une fusion de recherche.</small>
      </div>
      <div className="strategy-grid">
        {STRATEGIES.map((s, i) => (
          <article className="strategy-card" key={s.key}>
            <span className="strategy-index">
              0{i + 1} / {i === 3 ? 'Fusion' : 'Segmentation'}
            </span>
            <h3>{s.name}</h3>
            <p>{s.description}</p>
            <small>{s.principle}</small>
            <div className="strategy-facts">
              {s.key === 'hybrid' ? (
                <span>
                  {hybrid
                    ? 'Trois index réutilisés par mode'
                    : 'Collections requises indisponibles'}
                </span>
              ) : (
                active
                  .filter((idx) => idx.method === s.key)
                  .sort((a, b) => a.mode.localeCompare(b.mode))
                  .map((idx) => (
                    <span key={idx.mode}>
                      {idx.count.toLocaleString('fr-FR')} chunks ·{' '}
                      {idx.mode === 'baseline' ? 'Original' : 'Enrichi'}
                    </span>
                  ))
              )}
            </div>
            <Button onClick={() => onNavigate(s.tab)}>
              Ouvrir l’assistant <ArrowRight size={14} />
            </Button>
          </article>
        ))}
      </div>
      <section className="service-strip" aria-label="État des services">
        <h2>Services connectés</h2>
        {Object.entries(status?.services || {}).map(([name, state]) => (
          <div key={name}>
            <span
              className={state === 'opérationnel' ? 'status-dot' : 'status-dot status-dot-warning'}
            />
            <span>{name}</span>
            <small>{state}</small>
          </div>
        ))}
      </section>
    </>
  );
}
