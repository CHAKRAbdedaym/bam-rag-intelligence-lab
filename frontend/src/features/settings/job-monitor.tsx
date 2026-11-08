'use client';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';

export function formatJobStage(stage: string) {
  return stage
    .replace(/fixed/g, 'Découpage fixe')
    .replace(/recursive/g, 'Découpage récursif')
    .replace(/semantic/g, 'Découpage sémantique')
    .replace(/contextualized/g, 'Texte enrichi')
    .replace(/baseline/g, 'Texte original');
}
type Job = {
  id: string;
  type: string;
  status: string;
  progress: { stage?: string; done?: number; total?: number };
  pages_requested?: number;
  state_origin: string;
};
const labels: Record<string, string> = {
  queued: 'En attente',
  started: 'En cours',
  finished: 'Terminé',
  failed: 'Échoué',
  stopped: 'Interrompu',
  canceled: 'Annulé',
  deferred: 'Différé',
  scheduled: 'Planifié',
  unknown: 'État inconnu',
};
export function JobMonitor() {
  const jobs = useQuery({
    queryKey: ['jobs'],
    queryFn: () => api<Job[]>('jobs'),
    refetchInterval: 5000,
    retry: 1,
  });
  return (
    <section>
      <h2>Suivi des traitements</h2>
      <p>
        Les traitements déjà lancés restent visibles après rechargement. Le suivi n’en déclenche
        aucun nouveau.
      </p>
      {jobs.isPending && <p>Chargement des traitements…</p>}
      {jobs.error && <p role="alert">Suivi indisponible : {jobs.error.message}</p>}
      {jobs.data?.length === 0 && <p>Aucun traitement enregistré.</p>}
      {jobs.data?.map((job) => (
        <article key={job.id}>
          <h3>
            {job.type === 'index'
              ? 'Indexation'
              : job.type === 'evaluation'
                ? 'Évaluation'
                : 'Traitement'}{' '}
            · {labels[job.status] || 'État inconnu'}
          </h3>
          <small style={{ overflowWrap: 'anywhere' }}>{job.id}</small>
          {job.pages_requested && <p>{job.pages_requested} pages demandées</p>}
          <p aria-live="polite">
            {formatJobStage(job.progress.stage || '')}{' '}
            {job.progress.done !== undefined &&
              `${job.progress.done} / ${job.progress.total ?? '—'}`}
          </p>
          {job.progress.total !== undefined && job.progress.total > 0 && (
            <progress
              aria-label="Progression du traitement"
              max={job.progress.total}
              value={job.progress.done || 0}
            />
          )}
          {job.state_origin === 'postgres_only' && (
            <small>
              État archivé dans PostgreSQL ; le job n’est plus présent dans Redis. Cet état ne
              prouve pas qu’un worker travaille encore.
            </small>
          )}
          {job.status === 'failed' && (
            <p>
              Le traitement a échoué. Consultez les journaux locaux et le guide de reprise avant de
              le relancer.
            </p>
          )}
        </article>
      ))}
    </section>
  );
}
