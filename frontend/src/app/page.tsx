'use client';
import { useEffect, useState } from 'react';
import { Button } from '../components/ui/button';
import Link from 'next/link';
import { ResearchOverview } from '../features/dashboard/research-overview';
import { api } from '../lib/api';
import { AnswerQualityDetails, type AnswerQuality } from '../features/comparison/answer-quality';
import {
  ScientificScoreboard,
  type ComparisonScores,
} from '../features/comparison/scientific-scoreboard';
import { readGenerationStream } from '../lib/generation-stream';
import { ReadingView } from '../features/documents/reading-view';
import { AnswerReview } from '../features/evaluation/answer-review';
import { ScientificSummary } from '../features/evaluation/scientific-summary';
import { JobMonitor, formatJobStage } from '../features/settings/job-monitor';
import dynamic from 'next/dynamic';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
const PdfViewer = dynamic(() => import('../components/pdf-viewer'), {
  ssr: false,
  loading: () => <p>Chargement du lecteur PDF…</p>,
});
import {
  BookOpen,
  LayoutDashboard,
  Settings,
  Search,
  Menu,
  Moon,
  BarChart3,
  GitMerge,
  Presentation,
  Sun,
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from 'recharts';
type Hit = {
  id: string;
  source_text: string;
  contextualized_text: string;
  pdf_page_start: number;
  pdf_page_end?: number;
  legal_text_reference?: string;
  article_number?: string;
  rank?: number;
  score: number;
  tokens: number;
  hierarchy_path: string[];
  source_offsets: object[];
  score_type?: string;
  provenance?: { method: string; rank: number; cosine_score: number; chunk_id: string }[];
};
type Index = {
  status: string;
  collection: string;
  active?: boolean;
  method: string;
  mode: string;
  count: number;
  model: string;
  pages: number;
  seconds?: number;
  token_distribution?: number[];
};
type Status = {
  services: Record<string, string>;
  documents: { name: string; pages: number; processed_pages: number }[];
  indexes: Index[];
  gemini_configured: boolean;
  gemini_model: string;
  embedding_model: string;
};
type Result = {
  index?: Index;
  hits: Hit[];
  latency_ms: number;
  parents?: { title: string; source_text: string; truncated: boolean }[];
  neighbors?: Hit[];
  generation_hits?: Hit[];
  answer?: {
    text: string;
    generation_ms: number;
    context_tokens_embedding_tokenizer?: number;
    generation_hits?: Hit[];
    answer_quality?: AnswerQuality;
  };
  generation_error?: string;
};
type EvaluationQuestion = {
  id: string;
  question: string;
  validated: boolean;
  validation_method?: string;
  references: { page: number; start: number; end: number }[];
};
type Conv = {
  id: string;
  title: string;
  method: string;
  mode?: string;
  messages: {
    role: string;
    text: string;
    sources?: Result;
    invalid_citations?: (number | string)[];
    answer_quality?: AnswerQuality;
  }[];
};
const methods = ['fixed', 'recursive', 'semantic'];
const assistantMethods = [...methods, 'hybrid'];
const names = ['Découpage fixe', 'Découpage récursif', 'Découpage sémantique', 'Assistant hybride'];
const methodLabel = (value: string) => names[assistantMethods.indexOf(value)] || value;
const modeLabel = (value: string) => (value === 'baseline' ? 'Original' : 'Enrichi');
export default function Application() {
  const [client] = useState(() => new QueryClient());
  return (
    <QueryClientProvider client={client}>
      <Home />
    </QueryClientProvider>
  );
}
const questionSchema = z.object({
  question: z
    .string()
    .trim()
    .min(2, 'Saisissez au moins deux caractères.')
    .max(4000, 'La question dépasse 4 000 caractères.'),
});
function Home() {
  const {
    watch,
    setValue,
    clearErrors,
    formState: { errors },
  } = useForm<{ question: string }>({
    resolver: zodResolver(questionSchema),
    defaultValues: { question: '' },
    mode: 'onChange',
  });
  const question = watch('question');
  const setQuestion = (v: string) => {
    setValue('question', v, { shouldValidate: !!v });
    if (!v) clearErrors('question');
  };
  const statusQuery = useQuery({
    queryKey: ['status'],
    queryFn: () => api<Status>('status'),
    retry: 1,
    refetchInterval: 15000,
  });
  const status = statusQuery.data;
  const [tab, setTab] = useState(0),
    [collapsed, setCollapsed] = useState(false),
    [dark, setDark] = useState(false),
    [mobile, setMobile] = useState(false),
    [themeReady, setThemeReady] = useState(false),
    [historyOpen, setHistoryOpen] = useState(false),
    [error, setError] = useState(''),
    [busy, setBusy] = useState(false),
    [mode, setMode] = useState('baseline'),
    [filters, setFilters] = useState<Record<string, string>>({}),
    [top, setTop] = useState(5),
    [result, setResult] = useState<Result>(),
    [comparison, setComparison] = useState<Record<string, Result>>(),
    [comparisonScores, setComparisonScores] = useState<ComparisonScores>(),
    [referenceQuestion, setReferenceQuestion] = useState(''),
    [referenceConfirmed, setReferenceConfirmed] = useState(false),
    [comparisonSnapshot, setComparisonSnapshot] = useState<{
      question: string;
      mode: string;
      top_k: number;
      embedding_model: string;
    }>(),
    [selected, setSelected] = useState<Hit>(),
    [page, setPage] = useState(1),
    [pageText, setPageText] = useState(''),
    [convs, setConvs] = useState<Conv[]>([]),
    [conv, setConv] = useState(''),
    [answer, setAnswer] = useState(''),
    [job, setJob] = useState(''),
    [jobState, setJobState] = useState(''),
    [pages, setPages] = useState(20),
    [rows, setRows] = useState<
      {
        question_id?: string;
        hits?: Hit[];
        latency_ms: number;
        method: string;
        mode: string;
        precision_at_k: number;
        recall_at_k: number;
        mrr: number;
        ndcg: number;
      }[]
    >([]),
    [benchmarkHistory, setBenchmarkHistory] = useState<
      {
        id: string;
        metric_version: string;
        indexes: { pages: number }[];
        dataset: EvaluationQuestion[];
      }[]
    >([]),
    [evaluationMethods, setEvaluationMethods] = useState(methods),
    [evaluationModes, setEvaluationModes] = useState(['baseline', 'contextualized']),
    [exportId, setExportId] = useState(''),
    [comparisonExportId, setComparisonExportId] = useState(''),
    [refStart, setRefStart] = useState(0),
    [refEnd, setRefEnd] = useState(100),
    [validated, setValidated] = useState(false),
    [microscope, setMicroscope] = useState<Record<string, Hit[]>>(),
    [microscopeScope, setMicroscopeScope] = useState('page'),
    [microscopeNode, setMicroscopeNode] = useState(''),
    [keywords, setKeywords] = useState(''),
    [matches, setMatches] = useState<{ page: number; snippet: string }[]>([]),
    [tree, setTree] = useState<
      { id: string; title: string; page_start: number; level: number; type: string }[]
    >([]),
    [hierarchical, setHierarchical] = useState(false),
    [generateComparison, setGenerateComparison] = useState(false),
    [evaluationQuestions, setEvaluationQuestions] = useState<EvaluationQuestion[]>([]),
    [questionIds, setQuestionIds] = useState<string[]>([]),
    [editingQuestion, setEditingQuestion] = useState(''),
    [analysis, setAnalysis] = useState<{
      common_pages: number[];
      common_source_characters: number;
      exclusive_source_characters: Record<string, number>;
      exclusive_pages: Record<string, number[]>;
      interpretation: string;
    }>();
  useEffect(() => {
    const media = window.matchMedia('(max-width: 900px)');
    const adapt = () => {
      setMobile(media.matches);
      setCollapsed(media.matches);
    };
    adapt();
    media.addEventListener('change', adapt);
    setDark(localStorage.getItem('bam-theme') === 'dark');
    setThemeReady(true);
    const view = new URLSearchParams(window.location.search).get('view');
    const tabs: Record<string, number> = {
      dashboard: 0,
      fixed: 1,
      recursive: 2,
      semantic: 3,
      hybrid: 4,
      comparison: 5,
      documents: 6,
      evaluation: 7,
      settings: 8,
    };
    if (view && view in tabs) setTab(tabs[view]);
    return () => media.removeEventListener('change', adapt);
  }, []);
  useEffect(() => {
    if (!themeReady) return;
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    localStorage.setItem('bam-theme', dark ? 'dark' : 'light');
  }, [dark, themeReady]);
  useEffect(() => {
    const escape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setHistoryOpen(false);
        if (mobile) setCollapsed(true);
      }
    };
    window.addEventListener('keydown', escape);
    return () => window.removeEventListener('keydown', escape);
  }, [mobile]);
  function navigate(next: number) {
    setTab(next);
    setResult(undefined);
    setAnswer('');
    setConv('');
    setQuestion('');
    setError('');
    setSelected(undefined);
    setHierarchical(false);
    setHistoryOpen(false);
    if (mobile) setCollapsed(true);
    window.scrollTo({ top: 0, behavior: 'instant' });
  }
  const method = assistantMethods[Math.min(3, Math.max(0, tab - 1))];
  useEffect(() => {
    if (!selected) return;
    const previous = document.activeElement as HTMLElement | null;
    const frame = requestAnimationFrame(() => document.getElementById('close-source')?.focus());
    return () => {
      cancelAnimationFrame(frame);
      previous?.focus();
    };
  }, [selected]);
  const { refetch: refresh } = statusQuery;
  useEffect(() => {
    if (statusQuery.error) setError('Backend indisponible : ' + statusQuery.error.message);
  }, [statusQuery.error]);
  useEffect(() => {
    if (tab === 5)
      api<EvaluationQuestion[]>('questions')
        .then(setEvaluationQuestions)
        .catch(() => setError('Impossible de charger les questions de référence.'));
  }, [tab]);
  useEffect(() => {
    api<Conv[]>('conversations')
      .then(setConvs)
      .catch(() => {});
  }, []);
  useEffect(() => {
    if (!job) return;
    const t = setInterval(() => {
      api<{
        status: string;
        progress: { stage?: string; done?: number; total?: number };
        result?: { id: string; rows: typeof rows; dataset?: EvaluationQuestion[] };
      }>('jobs/' + job)
        .then((r) => {
          setJobState(
            ({
              queued: 'En attente',
              started: 'En cours',
              finished: 'Terminé',
              failed: 'Échec',
              stopped: 'Interrompu',
              canceled: 'Annulé',
            }[r.status] || 'Traitement') +
              ' — ' +
              formatJobStage(r.progress.stage || '') +
              ' ' +
              (r.progress.done ?? 0) +
              ' / ' +
              (r.progress.total ?? '—'),
          );
          if (r.status === 'finished' && r.result?.rows) {
            setRows(r.result.rows);
            if (r.result.dataset) setEvaluationQuestions(r.result.dataset);
            setExportId(r.result.id);
          }
          if (['finished', 'failed', 'stopped', 'canceled'].includes(r.status)) {
            clearInterval(t);
            refresh();
          }
        })
        .catch((e) => setError(e.message));
    }, 3000);
    return () => clearInterval(t);
  }, [job, refresh]);
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError('');
    try {
      await action();
    } catch (e) {
      setError(
        e instanceof TypeError
          ? 'Connexion interrompue. Vérifiez la disponibilité du serveur.'
          : e instanceof SyntaxError
            ? 'Réponse du serveur illisible. Réessayez dans quelques instants.'
            : e instanceof Error
              ? e.message
              : 'Erreur inconnue',
      );
    } finally {
      setBusy(false);
    }
  }
  const payload = {
    question,
    method,
    mode,
    top_k: top,
    filters: Object.fromEntries(Object.entries(filters).filter(([, v]) => v.trim())),
  };
  async function chat() {
    let id = conv;
    if (!id) {
      const c = await api<{ id: string }>('conversations', {
        title: question.slice(0, 80),
        method,
        mode,
      });
      id = c.id;
      setConv(id);
      setConvs(await api<Conv[]>('conversations'));
    }
    const r = await fetch('/api/v1/conversations/' + id + '/messages', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!r.ok) {
      const failure = await r.json().catch(() => null);
      throw Error(
        typeof failure?.detail === 'string'
          ? failure.detail
          : 'Le serveur ne peut pas traiter cette demande pour le moment.',
      );
    }
    setAnswer('');
    await readGenerationStream<{
      text?: string;
      sources?: Result;
      done?: boolean;
      error?: string;
      error_code?: string;
      provider_http_status?: number;
    }>(r, (event) => {
      if (event.text) setAnswer((a) => a + event.text);
      if (event.sources) setResult(event.sources);
    });
    setConvs(await api<Conv[]>('conversations'));
    setAnswer('');
  }
  function cited(text: string, sources: Hit[]) {
    return text.split(/(\[(?:S|SOURCE_)\d+(?:\s*[,;]\s*(?:S|SOURCE_)?\d+)*\])/gi).map((part, i) => {
      if (!/^\[(?:S|SOURCE_)\d+/i.test(part)) return <span key={i}>{part}</span>;
      return (
        <span key={i}>
          {(part.match(/\d+/g) || []).map((n, j) => {
            const h = sources[Number(n) - 1];
            return h ? (
              <Button className="citation" key={j} onClick={() => setSelected(h)}>
                [S{n}]
              </Button>
            ) : (
              <span key={j} title="Source non transmise au modèle">
                [S{n} — hors contexte]
              </span>
            );
          })}
        </span>
      );
    });
  }

  function hits(r: Result) {
    return (
      <>
        <p className="muted">
          {r.hits.length} passages · {r.latency_ms.toFixed(0)} ms
        </p>
        {r.hits.map((h) => (
          <article className="source-card" key={h.id}>
            <Button className="source" onClick={() => setSelected(h)}>
              <div className="source-head">
                <b>
                  Page {h.pdf_page_start}
                  {h.pdf_page_end && h.pdf_page_end !== h.pdf_page_start
                    ? `–${h.pdf_page_end}`
                    : ''}
                </b>
                <span>
                  Rang {h.rank ?? '—'} · {h.score_type === 'rrf' ? 'RRF' : 'Cosinus'}{' '}
                  {h.score.toFixed(4)}
                </span>
              </div>
              {(h.legal_text_reference || h.article_number) && (
                <small className="source-reference">
                  {h.legal_text_reference ? `Réf. ${h.legal_text_reference}` : ''}
                  {h.article_number ? ` · Article ${h.article_number}` : ''}
                </small>
              )}
              <p>{h.source_text.slice(0, 210)}…</p>
              <small>{h.hierarchy_path.join(' › ') || 'Structure non identifiée'}</small>
              {h.provenance && (
                <small>
                  Retrouvé par :{' '}
                  {h.provenance.map((p) => `${methodLabel(p.method)} rang ${p.rank}`).join(' · ')}
                </small>
              )}
            </Button>
            <a
              className="pdf-link"
              href={'/api/v1/documents/pdf#page=' + h.pdf_page_start}
              target="_blank"
              rel="noreferrer"
            >
              PDF · page {h.pdf_page_start} ↗
            </a>
          </article>
        ))}
      </>
    );
  }
  const chartRows = assistantMethods.flatMap((m) =>
    ['baseline', 'contextualized'].flatMap((c) => {
      const group = rows.filter((r) => r.method === m && r.mode === c);
      if (!group.length) return [];
      return [
        {
          label: methodLabel(m) + ' · ' + modeLabel(c),
          precision_at_k: group.reduce((s, r) => s + r.precision_at_k, 0) / group.length,
          recall_at_k: group.reduce((s, r) => s + r.recall_at_k, 0) / group.length,
          mrr: group.reduce((s, r) => s + r.mrr, 0) / group.length,
          ndcg: group.reduce((s, r) => s + r.ndcg, 0) / group.length,
          latency_ms: group.reduce((s, r) => s + r.latency_ms, 0) / group.length,
        },
      ];
    }),
  );
  const nav = [
    'Tableau de bord',
    ...names,
    'Comparaison',
    'Explorateur documentaire',
    'Évaluation scientifique',
    'Paramètres',
  ];
  return (
    <div className={dark ? 'app dark' : 'app'}>
      <aside className={collapsed ? 'collapsed' : ''}>
        <div className="brand">
          <BookOpen />
          <strong>
            {!collapsed && (
              <>
                BAM <em>RAG LAB</em>
              </>
            )}
          </strong>
        </div>
        {[
          { title: 'Explorer', items: [0, 6] },
          { title: 'Interroger', items: [1, 2, 3, 4] },
          { title: 'Analyser', items: [5, 7] },
          { title: 'Configuration', items: [8] },
        ].map((group) => (
          <div className="nav-group" key={group.title}>
            <div className="nav-group-label">{group.title}</div>
            {group.items.map((i) => (
              <Button
                disabled={busy}
                title={nav[i]}
                aria-label={nav[i]}
                aria-current={tab === i ? 'page' : undefined}
                key={i}
                className={tab === i ? 'nav-link active' : 'nav-link'}
                onClick={() => navigate(i)}
              >
                {i >= 1 && i <= 4 ? (
                  <span className="nav-order" aria-hidden="true">
                    0{i}
                  </span>
                ) : i === 0 ? (
                  <LayoutDashboard size={17} />
                ) : i === 6 ? (
                  <BookOpen size={17} />
                ) : i === 5 ? (
                  <GitMerge size={17} />
                ) : i === 7 ? (
                  <BarChart3 size={17} />
                ) : (
                  <Settings size={17} />
                )}
                <span className="nav-link-label">{nav[i]}</span>
              </Button>
            ))}
          </div>
        ))}
        <Link className="presentation-link" title="Analyse multi-agents" href="/multiagent">
          <GitMerge size={17} />
          <span>Analyse multi-agents</span>
        </Link>
        <Link className="presentation-link" title="Mode Présentation" href="/presentation">
          <Presentation size={17} />
          <span>Mode Présentation</span>
        </Link>
        <footer>
          Édition du corpus · fin 2023
          <br />
          Recherche académique
        </footer>
      </aside>
      {mobile && !collapsed && (
        <button
          className="nav-backdrop"
          aria-label="Fermer la navigation"
          onClick={() => setCollapsed(true)}
        />
      )}
      <main>
        <header>
          <Button
            aria-label={
              mobile
                ? collapsed
                  ? 'Ouvrir la navigation'
                  : 'Fermer la navigation'
                : 'Réduire la navigation'
            }
            aria-expanded={!collapsed}
            onClick={() => setCollapsed(!collapsed)}
          >
            <Menu />
          </Button>
          <span>ESPACE DE RECHERCHE / {nav[tab]}</span>
          <div className="header-actions">
            <Link className="text-link" href="/presentation">
              Présentation <Presentation size={15} />
            </Link>
            <Button aria-label="Changer le thème" onClick={() => setDark(!dark)}>
              {dark ? <Sun size={17} /> : <Moon size={17} />}
            </Button>
          </div>
        </header>
        <div className="content">
          <div className="page-heading">
            <div className="eyebrow">BANK AL-MAGHRIB / LABORATOIRE DE RECHERCHE</div>
            <h1 className={tab === 0 ? 'dashboard-title' : ''}>
              {tab === 0 ? 'BAM RAG Intelligence Lab' : nav[tab]}
            </h1>
            <p className="intro">
              {tab === 0
                ? 'Plateforme d’exploration réglementaire et d’évaluation des stratégies RAG.'
                : tab === 5
                  ? 'Comparer la pertinence des passages, distinguer les résultats par question et les observations globales.'
                  : tab >= 1 && tab <= 4
                    ? 'Une question, des passages traçables et une réponse documentée.'
                    : tab === 6
                      ? 'Du document original aux frontières des chunks : suivre chaque passage jusqu’à sa source.'
                      : tab === 7
                        ? 'Des configurations reproductibles, des mesures enregistrées et des conclusions prudentes.'
                        : 'Configuration locale, index et traitements du laboratoire.'}
            </p>
            {tab === 0 && (
              <p className="intro intro-secondary">
                Étudier l’effet du découpage et du contexte sur la recherche dans un corpus
                réglementaire.
              </p>
            )}
          </div>
          {busy && (
            <div className="busy-note" role="status">
              Traitement en cours. Les résultats seront affichés dès leur réception.
            </div>
          )}
          {error && (
            <div role="alert" className="error">
              {error}
            </div>
          )}
          {tab === 0 && <ResearchOverview status={status} onNavigate={navigate} />}
          {tab >= 1 && tab <= 5 && (
            <div className={tab < 5 ? 'assistant-workspace' : 'comparison-workspace'}>
              {tab < 5 && (
                <Button
                  className="history-toggle"
                  aria-expanded={historyOpen}
                  onClick={() => setHistoryOpen(!historyOpen)}
                >
                  Historique des conversations
                </Button>
              )}
              {tab < 5 && (
                <section
                  className={
                    historyOpen ? 'conversation-history history-visible' : 'conversation-history'
                  }
                  aria-label="Historique des conversations"
                >
                  <h2>Conversations</h2>
                  <Button
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        const c = await api<{ id: string }>('conversations', { method, mode });
                        setConvs(await api<Conv[]>('conversations'));
                        setConv(c.id);
                        setQuestion('');
                        setAnswer('');
                        setResult(undefined);
                        setError('');
                        setSelected(undefined);
                      })
                    }
                  >
                    Nouvelle conversation
                  </Button>
                  {convs
                    .filter((c) => c.method === method)
                    .map((c) => (
                      <div key={c.id} className="toolbar">
                        <Button
                          disabled={busy}
                          onClick={() => {
                            setMode(
                              c.mode ||
                                [...c.messages].reverse().find((m) => m.sources)?.sources?.index
                                  ?.mode ||
                                'baseline',
                            );
                            setQuestion('');
                            setError('');
                            setSelected(undefined);
                            setConv(c.id);
                            setAnswer('');
                            const latest = [...c.messages]
                              .reverse()
                              .find((m) => m.role === 'assistant');
                            setResult(latest?.sources);
                          }}
                        >
                          {c.title}
                        </Button>
                        <Button
                          disabled={busy}
                          onClick={() =>
                            run(async () => {
                              const title = prompt('Nouveau titre', c.title);
                              if (title) {
                                await api('conversations/' + c.id, { title, method }, 'PATCH');
                                setConvs(await api('conversations'));
                              }
                            })
                          }
                        >
                          Renommer
                        </Button>
                        <Button
                          disabled={busy}
                          onClick={() =>
                            run(async () => {
                              await api('conversations/' + c.id, undefined, 'DELETE');
                              if (conv === c.id) {
                                setConv('');
                                setQuestion('');
                                setSelected(undefined);
                                setAnswer('');
                                setResult(undefined);
                              }
                              setConvs(await api('conversations'));
                            })
                          }
                        >
                          Supprimer
                        </Button>
                      </div>
                    ))}
                </section>
              )}

              {method === 'hybrid' && tab === 4 && (
                <section className="method-guide">
                  <h2>Fusion des trois segmentations</h2>
                  <p>
                    Cette méthode combine les résultats des découpages fixe, récursif et sémantique
                    grâce à une fusion des classements RRF. Il s’agit de retrieval hybride, pas d’un
                    quatrième algorithme de découpage. Le score RRF n’est ni une probabilité ni une
                    note scientifique.
                  </p>
                </section>
              )}
              <section className="composer">
                <div className="toolbar">
                  <label>
                    Contexte
                    <select value={mode} onChange={(e) => setMode(e.target.value)}>
                      <option value="baseline">Texte original · baseline</option>
                      <option value="contextualized">Contexte enrichi</option>
                    </select>
                  </label>
                  <label>
                    Top-K
                    <input
                      type="number"
                      min={1}
                      max={20}
                      value={top}
                      onChange={(e) => setTop(+e.target.value)}
                    />
                  </label>
                </div>
                {tab === 5 && (
                  <label>
                    <input
                      type="checkbox"
                      checked={generateComparison}
                      onChange={(e) => setGenerateComparison(e.target.checked)}
                    />{' '}
                    Générer les quatre réponses Gemini
                  </label>
                )}
                {tab < 5 && method !== 'hybrid' && (
                  <label>
                    <input
                      type="checkbox"
                      checked={hierarchical}
                      onChange={(e) => setHierarchical(e.target.checked)}
                    />{' '}
                    Ajouter les parents et voisins à la recherche documentaire
                  </label>
                )}
                <details>
                  <summary>Filtres documentaires</summary>
                  <Button
                    onClick={() =>
                      run(async () => setTree(await api<typeof tree>('documents/hierarchy')))
                    }
                  >
                    Charger les parties et textes juridiques
                  </Button>
                  <div className="toolbar">
                    {[
                      ['part_id', 'Partie', ['partie']],
                      ['section_id', 'Section', ['section']],
                      [
                        'legal_text_id',
                        'Texte juridique',
                        ['loi', 'dahir', 'circulaire', 'directive', 'décision'],
                      ],
                    ].map(([key, label, types]) => (
                      <label key={String(key)}>
                        {String(label)}
                        <select
                          value={filters[String(key)] || ''}
                          onChange={(e) =>
                            setFilters((f) => ({ ...f, [String(key)]: e.target.value }))
                          }
                        >
                          <option value="">Tous</option>
                          {tree
                            .filter((n) => (types as string[]).includes(n.type))
                            .map((n) => (
                              <option key={n.id} value={n.id}>
                                {n.title.slice(0, 120)} · p. {n.page_start}
                              </option>
                            ))}
                        </select>
                      </label>
                    ))}
                    <label>
                      Article
                      <input
                        value={filters.article_number || ''}
                        onChange={(e) =>
                          setFilters((f) => ({ ...f, article_number: e.target.value }))
                        }
                        placeholder="6, premier, 27 bis…"
                      />
                    </label>
                    <label>
                      Nature
                      <select
                        value={filters.legal_text_type || ''}
                        onChange={(e) =>
                          setFilters((f) => ({ ...f, legal_text_type: e.target.value }))
                        }
                      >
                        <option value="">Toutes</option>
                        <option value="loi">Loi</option>
                        <option value="dahir">Dahir</option>
                        <option value="circulaire">Circulaire</option>
                        <option value="directive">Directive</option>
                        <option value="décision">Décision</option>
                      </select>
                    </label>
                    <Button onClick={() => setFilters({})}>Réinitialiser les filtres</Button>
                  </div>
                </details>
                {tab === 5 && (
                  <>
                    <label>
                      Question du jeu d’évaluation
                      <select
                        id="reference-question"
                        value={referenceQuestion}
                        onChange={(e) => {
                          setReferenceQuestion(e.target.value);
                          setReferenceConfirmed(false);
                          const q = evaluationQuestions.find((q) => q.id === e.target.value);
                          if (q) setQuestion(q.question);
                        }}
                      >
                        <option value="">Question libre — sans référence sélectionnée</option>
                        {evaluationQuestions
                          .filter((q) => q.validated && q.references.length)
                          .map((q) => (
                            <option value={q.id} key={q.id}>
                              {q.question}
                            </option>
                          ))}
                      </select>
                    </label>
                    <p className="muted">
                      Pour obtenir les notes /100 de votre comparaison, sélectionnez une question
                      évaluée. Une question libre conserve ses résultats de recherche, mais ne peut
                      pas recevoir de note scientifique sans référence de pertinence.
                    </p>
                    {referenceQuestion &&
                      question !==
                        evaluationQuestions.find((q) => q.id === referenceQuestion)?.question && (
                        <label>
                          <input
                            type="checkbox"
                            checked={referenceConfirmed}
                            onChange={(e) => setReferenceConfirmed(e.target.checked)}
                          />{' '}
                          Je confirme que la référence sélectionnée convient à cette nouvelle
                          formulation.
                        </label>
                      )}
                    <Button
                      disabled={busy}
                      onClick={() => {
                        setTab(7);
                        setResult(undefined);
                      }}
                    >
                      Vérifier ou corriger les références dans le laboratoire d’évaluation
                    </Button>
                  </>
                )}
                <label htmlFor="question">Votre question en français</label>
                <textarea
                  id="question"
                  value={question}
                  onChange={(e) => {
                    setQuestion(e.target.value);
                    setReferenceConfirmed(false);
                  }}
                  placeholder="Quelles sont les obligations des établissements de crédit ?"
                />
                {errors.question && <p role="alert">{errors.question.message}</p>}
                <div className="toolbar">
                  <Button
                    disabled={busy || question.trim().length < 2}
                    className="primary"
                    onClick={() =>
                      run(async () => {
                        if (tab === 5) {
                          const r = await api<{
                            results: Record<string, Result>;
                            id: string;
                            analysis: typeof analysis;
                            scientific_scores: ComparisonScores;
                          }>('comparisons', {
                            ...payload,
                            generate: generateComparison,
                            reference_question_id: referenceQuestion || null,
                            reference_confirmed: referenceConfirmed,
                          });
                          setComparison(r.results);
                          setComparisonSnapshot({
                            question,
                            mode,
                            top_k: top,
                            embedding_model: status?.embedding_model || 'Non renseigné',
                          });
                          setComparisonScores(r.scientific_scores);
                          setAnalysis(r.analysis);
                          setComparisonExportId(r.id);
                        } else
                          setResult(
                            await api<Result>(
                              hierarchical && method !== 'hybrid'
                                ? 'retrieval/hierarchical'
                                : 'retrieval',
                              payload,
                            ),
                          );
                      })
                    }
                  >
                    <Search size={16} />
                    {busy
                      ? 'Traitement…'
                      : tab === 5
                        ? 'Comparer les quatre méthodes'
                        : 'Rechercher les passages'}
                  </Button>
                  {tab < 5 && (
                    <Button disabled={busy || question.trim().length < 2} onClick={() => run(chat)}>
                      Interroger Gemini
                    </Button>
                  )}
                </div>
              </section>
              {tab < 5 &&
                !convs.find((c) => c.id === conv)?.messages.length &&
                !answer &&
                !result && (
                  <section className="assistant-empty">
                    <span className="kicker">Espace de recherche</span>
                    <h2>Commencer par une question précise.</h2>
                    <p>
                      Recherchez les passages pour examiner les sources, ou interrogez Gemini pour
                      en obtenir une synthèse citée. Vos conversations restent propres à cet
                      assistant.
                    </p>
                    <Button
                      onClick={() =>
                        setQuestion('Quel est l’objectif principal de Bank Al-Maghrib ?')
                      }
                    >
                      Exemple : l’objectif de Bank Al-Maghrib
                    </Button>
                    <details>
                      <summary>Original ou contexte enrichi ?</summary>
                      <p>
                        Le mode original utilise le texte des chunks pour la recherche. Le mode
                        enrichi ajoute un contexte documentaire déterministe aux embeddings ; le
                        passage juridique original reste conservé.
                      </p>
                    </details>
                  </section>
                )}
              {tab < 5 &&
                convs
                  .find((c) => c.id === conv)
                  ?.messages.map((message, i) => (
                    <section
                      className={
                        message.role === 'user'
                          ? 'message message-user'
                          : 'message message-assistant'
                      }
                      key={`${conv}-${i}`}
                      aria-label={message.role === 'user' ? 'Votre message' : 'Réponse enregistrée'}
                    >
                      <h2>{message.role === 'user' ? 'Vous' : 'Réponse Gemini enregistrée'}</h2>
                      <div className="answer">
                        {message.role === 'assistant'
                          ? cited(
                              message.text,
                              message.sources?.generation_hits || message.sources?.hits || [],
                            )
                          : message.text}
                      </div>
                      {message.role === 'assistant' && (
                        <AnswerQualityDetails quality={message.answer_quality} />
                      )}
                      {message.role === 'assistant' && message.sources && (
                        <Button onClick={() => setResult(message.sources)}>
                          Consulter les sources de cette réponse
                        </Button>
                      )}
                      {!!message.invalid_citations?.length && (
                        <p role="alert">
                          Certaines citations de cette réponse sont invalides. Vérifiez les sources.
                        </p>
                      )}
                    </section>
                  ))}
              {answer && (
                <section className="message message-assistant streaming" aria-live="polite">
                  <h2>Réponse Gemini</h2>
                  <div className="answer">{cited(answer, result?.hits || [])}</div>
                  <small>
                    Vérifiez les sources ; une citation ne prouve pas le support de chaque
                    affirmation.
                  </small>
                </section>
              )}
              {result && (
                <section className="retrieval-results">
                  <h2>Sources et détails de recherche</h2>
                  {hits(result)}
                  {result.parents && (
                    <details>
                      <summary>Nœuds parents récupérés ({result.parents.length})</summary>
                      {result.parents.filter(Boolean).map((p, i) => (
                        <article key={i}>
                          <h3>{p.title}</h3>
                          <pre>{p.source_text}</pre>
                          {p.truncated && <small>Passage parent limité à 12 000 caractères.</small>}
                        </article>
                      ))}
                    </details>
                  )}
                  {result.neighbors && (
                    <details>
                      <summary>Passages voisins ({result.neighbors.length})</summary>
                      {result.neighbors.map((h) => (
                        <Button className="source" key={h.id} onClick={() => setSelected(h)}>
                          {h.source_text.slice(0, 240)}
                        </Button>
                      ))}
                    </details>
                  )}
                </section>
              )}
              {tab === 5 && comparison && (
                <>
                  <section aria-label="Configuration de la comparaison">
                    <h2>Question comparée</h2>
                    <p>{comparisonSnapshot?.question}</p>
                    <p>
                      Mode :{' '}
                      {comparisonSnapshot?.mode === 'baseline' ? 'Original' : 'Contextualisé'} ·
                      Top-K : {comparisonSnapshot?.top_k} · Embeddings :{' '}
                      {comparisonSnapshot?.embedding_model} · Corpus BAM, édition fin 2023.
                    </p>
                  </section>
                  <ScientificScoreboard
                    scope="question"
                    onChooseReference={() => document.getElementById('reference-question')?.focus()}
                    key={comparisonSnapshot?.mode}
                    scores={comparisonScores}
                    initialMode={comparisonSnapshot?.mode || mode}
                  />
                  <h2>Réponses naturelles par stratégie</h2>
                  <div className="comparison-grid">
                    {assistantMethods.map((m, i) => (
                      <section key={m}>
                        <h2>{names[i]}</h2>
                        {comparison[m].answer && (
                          <>
                            <p className="answer">
                              {cited(
                                comparison[m].answer!.text,
                                comparison[m].answer!.generation_hits || comparison[m].hits,
                              )}
                            </p>
                            <AnswerQualityDetails quality={comparison[m].answer!.answer_quality} />
                            <small>
                              Génération : {comparison[m].answer!.generation_ms.toFixed(0)} ms
                            </small>
                          </>
                        )}
                        {comparison[m].generation_error && (
                          <p role="alert">{comparison[m].generation_error}</p>
                        )}
                        <p>
                          Temps mesuré de recherche et génération :{' '}
                          {(
                            comparison[m].latency_ms + (comparison[m].answer?.generation_ms || 0)
                          ).toFixed(0)}{' '}
                          ms
                        </p>
                        <p>
                          Contexte :{' '}
                          {comparison[m].answer?.context_tokens_embedding_tokenizer ??
                            comparison[m].hits.reduce((sum, hit) => sum + hit.tokens, 0)}{' '}
                          tokens du modèle d’embeddings
                          {comparison[m].answer ? '' : ' retrouvés, sans génération'}
                        </p>
                        {!comparison[m].answer && !comparison[m].generation_error && (
                          <p className="muted">
                            Comparaison des passages uniquement. Activez la génération si Gemini et
                            son quota sont disponibles.
                          </p>
                        )}
                        <details>
                          <summary>
                            Détails techniques de la recherche — {comparison[m].hits.length}{' '}
                            passages
                          </summary>
                          {hits(comparison[m])}
                        </details>
                      </section>
                    ))}
                  </div>
                  <ScientificScoreboard
                    scope="historical"
                    key={'global-' + comparisonSnapshot?.mode}
                    scores={comparisonScores}
                    initialMode={comparisonSnapshot?.mode || mode}
                  />
                  <section className="export-links">
                    <details>
                      <summary>Analyse technique des sources communes et exclusives</summary>
                      {analysis && (
                        <>
                          <p>
                            Caractères source communs aux quatre méthodes :{' '}
                            {analysis.common_source_characters}
                          </p>
                          {assistantMethods.map((m) => (
                            <p key={m}>
                              Caractères source exclusifs · {methodLabel(m)} :{' '}
                              {analysis.exclusive_source_characters[m]}
                            </p>
                          ))}
                          <p>Pages communes : {analysis.common_pages.join(', ') || 'aucune'}</p>
                          {assistantMethods.map((m, i) => (
                            <p key={m}>
                              Pages exclusives · {names[i]} :{' '}
                              {analysis.exclusive_pages[m].join(', ') || 'aucune'}
                            </p>
                          ))}
                          <p className="muted">{analysis.interpretation}</p>
                        </>
                      )}
                      <p>Ces mesures de recouvrement ne déterminent pas la meilleure méthode.</p>
                    </details>
                    {['json', 'csv', 'html', 'pdf'].map((format) => (
                      <a
                        key={format}
                        href={'/api/v1/exports/' + comparisonExportId + '?format=' + format}
                      >
                        Exporter {format.toUpperCase()}{' '}
                      </a>
                    ))}
                  </section>
                </>
              )}
            </div>
          )}
          {tab === 6 && (
            <>
              <section>
                <div className="toolbar">
                  <label>
                    Page
                    <input
                      type="number"
                      min={1}
                      value={page}
                      onChange={(e) => setPage(+e.target.value)}
                    />
                  </label>
                  <Button
                    onClick={() =>
                      run(async () =>
                        setPageText((await api<{ text: string }>('documents/pages/' + page)).text),
                      )
                    }
                  >
                    Charger le texte et les offsets
                  </Button>
                  <a target="_blank" href={'/api/v1/documents/pdf#page=' + page}>
                    Ouvrir le PDF ↗
                  </a>
                </div>
                <div className="toolbar">
                  <input
                    aria-label="Mots-clés du document"
                    value={keywords}
                    onChange={(e) => setKeywords(e.target.value)}
                    placeholder="Rechercher dans le texte"
                  />
                  <Button
                    onClick={() =>
                      run(async () =>
                        setMatches(
                          await api<{ page: number; snippet: string }[]>(
                            'documents/search?q=' + encodeURIComponent(keywords),
                          ),
                        ),
                      )
                    }
                  >
                    Chercher dans le corpus
                  </Button>
                  <Button
                    onClick={() =>
                      run(async () => setTree(await api<typeof tree>('documents/hierarchy')))
                    }
                  >
                    Afficher la hiérarchie
                  </Button>
                </div>
                {matches.map((m, i) => (
                  <Button
                    className="source"
                    key={i}
                    onClick={() => {
                      setPage(m.page);
                      setPageText('');
                    }}
                  >
                    Page {m.page} · {m.snippet}
                  </Button>
                ))}
                {tree.length > 0 && (
                  <select
                    aria-label="Naviguer dans la hiérarchie"
                    value=""
                    onChange={(e) => {
                      setPage(+e.target.value);
                      setPageText('');
                    }}
                  >
                    <option value="">Choisir un nœud ({tree.length})</option>
                    {tree.map((n) => (
                      <option key={n.id} value={n.page_start}>
                        {'—'.repeat(Math.min(n.level, 6))} {n.title.slice(0, 150)} · p.{' '}
                        {n.page_start}
                      </option>
                    ))}
                  </select>
                )}
                <PdfViewer page={page} />
                <ReadingView page={page} />
                <pre>{pageText}</pre>
              </section>
              <section>
                <h2>Microscope des chunks</h2>
                <label>
                  Périmètre du microscope
                  <select
                    aria-label="Périmètre du microscope"
                    value={microscopeScope}
                    onChange={(e) => setMicroscopeScope(e.target.value)}
                  >
                    <option value="page">Page entière</option>
                    <option value="range">Plage du texte de cette page</option>
                    <option value="node">Section ou article détecté</option>
                  </select>
                </label>
                {microscopeScope === 'range' && (
                  <>
                    <label>
                      Début de la plage
                      <input
                        type="number"
                        min={0}
                        value={refStart}
                        onChange={(e) => setRefStart(+e.target.value)}
                      />
                    </label>
                    <label>
                      Fin de la plage
                      <input
                        type="number"
                        min={1}
                        value={refEnd}
                        onChange={(e) => setRefEnd(+e.target.value)}
                      />
                    </label>
                  </>
                )}
                {microscopeScope === 'node' && (
                  <>
                    <Button
                      onClick={() =>
                        run(async () => setTree(await api<typeof tree>('documents/hierarchy')))
                      }
                    >
                      Charger les sections et articles
                    </Button>
                    <select
                      aria-label="Section ou article du microscope"
                      value={microscopeNode}
                      onChange={(e) => setMicroscopeNode(e.target.value)}
                    >
                      <option value="">Sélectionner un nœud</option>
                      {tree.map((n) => (
                        <option key={n.id} value={n.id}>
                          {n.title.slice(0, 150)} · page {n.page_start}
                        </option>
                      ))}
                    </select>
                  </>
                )}

                <p>
                  Découpage recalculé sur le périmètre sélectionné, avec frontières exactes dans le
                  texte extrait. Le périmètre local peut différer des chunks de l’index complet.
                </p>
                <Button
                  disabled={busy || (microscopeScope === 'node' && !microscopeNode)}
                  onClick={() =>
                    run(async () =>
                      setMicroscope(
                        await api<Record<string, Hit[]>>(
                          'chunks/microscope?page_number=' +
                            page +
                            (microscopeScope === 'range'
                              ? `&start=${refStart}&end=${refEnd}`
                              : microscopeScope === 'node'
                                ? '&node_id=' + encodeURIComponent(microscopeNode)
                                : ''),
                        ),
                      ),
                    )
                  }
                >
                  Comparer les découpages de cette page
                </Button>
                {microscope && (
                  <div className="grid3">
                    {methods.map((m, i) => (
                      <div key={m}>
                        <h3>{names[i]}</h3>
                        {microscope[m].map((h) => (
                          <Button className="source" key={h.id} onClick={() => setSelected(h)}>
                            <b>{h.tokens} tokens</b>
                            <pre>{JSON.stringify(h.source_offsets)}</pre>
                            <p>{h.source_text.slice(0, 220)}…</p>
                          </Button>
                        ))}
                      </div>
                    ))}
                  </div>
                )}
              </section>
              <section>
                <h2>{editingQuestion ? 'Corriger une référence' : 'Référence d’évaluation'}</h2>
                {editingQuestion && (
                  <Button onClick={() => setEditingQuestion('')}>
                    Créer une nouvelle question
                  </Button>
                )}
                <label>
                  Question
                  <textarea value={question} onChange={(e) => setQuestion(e.target.value)} />
                </label>
                <label>
                  Offset début
                  <input
                    type="number"
                    value={refStart}
                    onChange={(e) => setRefStart(+e.target.value)}
                  />
                </label>
                <label>
                  Offset fin
                  <input
                    type="number"
                    value={refEnd}
                    onChange={(e) => setRefEnd(+e.target.value)}
                  />
                </label>
                <blockquote>{pageText.slice(refStart, refEnd)}</blockquote>
                <label>
                  <input
                    type="checkbox"
                    checked={validated}
                    onChange={(e) => setValidated(e.target.checked)}
                  />{' '}
                  Passage vérifié manuellement dans le PDF
                </label>
                <Button
                  onClick={() =>
                    run(async () => {
                      await api(
                        editingQuestion ? 'questions/' + editingQuestion : 'questions',
                        {
                          question,
                          references: [{ page, start: refStart, end: refEnd }],
                          validated,
                        },
                        editingQuestion ? 'PATCH' : 'POST',
                      );
                      setJobState('Question enregistrée');
                    })
                  }
                >
                  Enregistrer la référence
                </Button>
                <p>{jobState}</p>
              </section>
            </>
          )}
          {tab === 7 && (
            <>
              <section className="experiment-overview">
                <span className="kicker">Expériences et preuves</span>
                <h2>
                  {rows.length
                    ? `${rows.length.toLocaleString('fr-FR')} mesures affichées`
                    : 'Choisir une expérience pour lire ses résultats'}
                </h2>
                <p>
                  {rows.length
                    ? 'Les tableaux et graphiques ci-dessous représentent les résultats chargés, avec leur configuration enregistrée.'
                    : 'Consultez les expériences enregistrées ou configurez une nouvelle évaluation. La consultation ne relance aucun benchmark.'}
                </p>
                <small>
                  Le classement global et les notes par question sont des observations distinctes.
                  Les annotations ne sont pas certifiées par une revue humaine indépendante.
                </small>
              </section>
              <section>
                <h2>Protocole reproductible</h2>
                <label>
                  Recherche évaluée
                  <select
                    value={hierarchical ? 'hierarchical' : 'vector'}
                    onChange={(e) => setHierarchical(e.target.value === 'hierarchical')}
                  >
                    <option value="vector">Vectorielle de référence</option>
                    <option value="hierarchical">
                      Parents et voisins · couverture du contexte
                    </option>
                  </select>
                </label>
                <Button
                  onClick={() =>
                    run(async () => {
                      const history = await api<
                        {
                          id: string;
                          rows: typeof rows;
                          dataset: EvaluationQuestion[];
                          top_k: number;
                          metric_version: string;
                          retrieval_type?: string;
                        }[]
                      >('benchmarks');
                      const latest = history.find(
                        (b) =>
                          b.metric_version === 'source-coverage-v3' &&
                          b.retrieval_type !== 'hierarchical',
                      );
                      if (!latest) throw Error('Aucun benchmark de référence enregistré.');
                      setRows(latest.rows);
                      setEvaluationQuestions(latest.dataset);
                      setExportId(latest.id);
                      setTop(latest.top_k);
                      setJobState(
                        latest.dataset.length +
                          ' questions · résultats enregistrés · métriques version 3',
                      );
                    })
                  }
                >
                  Charger les derniers résultats enregistrés
                </Button>
                <Button
                  onClick={() =>
                    run(async () =>
                      setBenchmarkHistory(await api<typeof benchmarkHistory>('benchmarks')),
                    )
                  }
                >
                  Consulter l’historique des expériences
                </Button>
                {!!benchmarkHistory.length && (
                  <label>
                    Expérience enregistrée
                    <select
                      aria-label="Expérience enregistrée"
                      value={exportId}
                      onChange={(event) =>
                        run(async () => {
                          const identity = event.target.value;
                          if (!identity) return;
                          const selected = await api<{
                            rows: typeof rows;
                            dataset: EvaluationQuestion[];
                            top_k: number;
                            metric_version: string;
                          }>('exports/' + identity);
                          if (!Array.isArray(selected.rows) || !Array.isArray(selected.dataset))
                            throw Error('Archive incomplète : consultez son export JSON.');
                          setRows(selected.rows);
                          setEvaluationQuestions(selected.dataset);
                          setTop(selected.top_k);
                          setExportId(identity);
                          setJobState(
                            'Résultats historiques · ' +
                              selected.metric_version +
                              ' · ' +
                              selected.dataset.length +
                              ' questions. Configuration exacte dans les exports.',
                          );
                        })
                      }
                    >
                      <option value="">Choisir une expérience historique</option>
                      {benchmarkHistory.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.indexes?.[0]?.pages ?? '?'} pages · {item.dataset?.length ?? 0}{' '}
                          questions · {item.metric_version} · {item.id.slice(0, 8)}
                        </option>
                      ))}
                    </select>
                  </label>
                )}

                <Button
                  onClick={() =>
                    run(async () =>
                      setEvaluationQuestions(await api<EvaluationQuestion[]>('questions')),
                    )
                  }
                >
                  Consulter et sélectionner les questions
                </Button>
                {evaluationQuestions.length > 0 && (
                  <details open>
                    <summary>
                      {evaluationQuestions.length} questions enregistrées ·{' '}
                      {questionIds.length || 'toutes les références admissibles'} sélectionnées
                    </summary>
                    {evaluationQuestions.map((q) => (
                      <article key={q.id}>
                        <label>
                          <input
                            type="checkbox"
                            checked={questionIds.includes(q.id)}
                            onChange={(e) =>
                              setQuestionIds((ids) =>
                                e.target.checked ? [...ids, q.id] : ids.filter((id) => id !== q.id),
                              )
                            }
                          />
                          {q.question}
                        </label>
                        <p className="muted">
                          {q.validated ? 'Référence relue' : 'Proposition non validée'} ·{' '}
                          {q.validation_method || 'Méthode non renseignée'}
                        </p>
                        <Button
                          onClick={() => {
                            const r = q.references[0];
                            setEditingQuestion(q.id);
                            setQuestion(q.question);
                            setValidated(q.validated);
                            if (r) {
                              setPage(r.page);
                              setRefStart(r.start);
                              setRefEnd(r.end);
                            }
                            setTab(5);
                          }}
                        >
                          Examiner ou corriger les références
                        </Button>
                      </article>
                    ))}
                  </details>
                )}
                <p>
                  Six configurations, mêmes questions validées, mêmes embeddings et même Top-K. Les
                  passages sources communs définissent la pertinence.
                </p>
                <label>
                  Top-K
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={top}
                    onChange={(e) => setTop(+e.target.value)}
                  />
                </label>
                <fieldset>
                  <legend>Méthodes à évaluer</legend>
                  {assistantMethods.map((m) => (
                    <label key={m}>
                      <input
                        type="checkbox"
                        checked={evaluationMethods.includes(m)}
                        onChange={(e) =>
                          setEvaluationMethods((old) =>
                            e.target.checked ? [...old, m] : old.filter((value) => value !== m),
                          )
                        }
                      />
                      {methodLabel(m)}
                    </label>
                  ))}
                </fieldset>
                <fieldset>
                  <legend>Modes expérimentaux à évaluer</legend>
                  {['baseline', 'contextualized'].map((m) => (
                    <label key={m}>
                      <input
                        type="checkbox"
                        checked={evaluationModes.includes(m)}
                        onChange={(e) =>
                          setEvaluationModes((old) =>
                            e.target.checked ? [...old, m] : old.filter((value) => value !== m),
                          )
                        }
                      />
                      {modeLabel(m)}
                    </label>
                  ))}
                </fieldset>
                {(!evaluationMethods.length || !evaluationModes.length) && (
                  <p role="alert">Choisissez au moins une méthode et un mode.</p>
                )}
                <Button
                  disabled={busy || !evaluationMethods.length || !evaluationModes.length}
                  className="primary"
                  onClick={() =>
                    run(async () => {
                      const r = await api<{ id: string; questions: number; excluded: number }>(
                        'benchmark-jobs',
                        {
                          top_k: top,
                          methods: evaluationMethods,
                          modes: evaluationModes,
                          retrieval_type: hierarchical ? 'hierarchical' : 'vector',
                          question_ids: questionIds.length ? questionIds : undefined,
                        },
                      );
                      setJob(r.id);
                      setJobState(
                        r.questions +
                          ' questions retenues ; ' +
                          r.excluded +
                          ' hors des pages indexées',
                      );
                    })
                  }
                >
                  Lancer le benchmark
                </Button>
                <p aria-live="polite">{jobState}</p>
              </section>
              {rows.length > 0 && (
                <section>
                  <h2>Mesures par question et configuration</h2>
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={chartRows}>
                      <XAxis
                        dataKey="label"
                        angle={-45}
                        textAnchor="end"
                        height={120}
                        interval={0}
                        tick={{ fontSize: 10 }}
                      />
                      <YAxis domain={[0, 1]} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="precision_at_k" name="Précision" fill="#287969" />
                      <Bar dataKey="recall_at_k" name="Rappel" fill="#94bcb2" />
                      <Bar dataKey="mrr" name="MRR" fill="#546e9c" />
                      <Bar dataKey="ndcg" name="nDCG" fill="#b2925a" />
                    </BarChart>
                  </ResponsiveContainer>
                  <h3>Latence moyenne du retrieval</h3>
                  <p className="muted">
                    Mesures enregistrées pour chaque configuration, en millisecondes. Le cache
                    d’embeddings est partagé ; ces temps ne mesurent pas un démarrage à froid.
                  </p>
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={chartRows}>
                      <XAxis
                        dataKey="label"
                        angle={-45}
                        textAnchor="end"
                        height={120}
                        interval={0}
                        tick={{ fontSize: 10 }}
                      />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="latency_ms" name="Latence moyenne (ms)" fill="#287969" />
                    </BarChart>
                  </ResponsiveContainer>
                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Question · difficultés en tête</th>
                          <th>Méthode</th>
                          <th>Mode</th>
                          <th>Précision</th>
                          <th>Rappel</th>
                          <th>MRR</th>
                          <th>nDCG</th>
                        </tr>
                      </thead>
                      <tbody>
                        {[...rows]
                          .sort((a, b) => a.mrr - b.mrr)
                          .map((r, i) => (
                            <tr key={i}>
                              <td>
                                <Button
                                  onClick={() => {
                                    setQuestion(
                                      evaluationQuestions.find((q) => q.id === r.question_id)
                                        ?.question || '',
                                    );
                                    setMode(r.mode);
                                    setTab(methods.indexOf(r.method) + 1);
                                    setAnswer('');
                                    setResult({ hits: r.hits || [], latency_ms: r.latency_ms });
                                  }}
                                >
                                  {evaluationQuestions.find((q) => q.id === r.question_id)
                                    ?.question || r.question_id}
                                </Button>
                              </td>
                              <td>{methodLabel(r.method)}</td>
                              <td>{modeLabel(r.mode)}</td>
                              <td>{r.precision_at_k.toFixed(3)}</td>
                              <td>{r.recall_at_k.toFixed(3)}</td>
                              <td>{r.mrr.toFixed(3)}</td>
                              <td>{r.ndcg.toFixed(3)}</td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                  {['csv', 'json', 'html', 'pdf'].map((f) => (
                    <a key={f} href={'/api/v1/exports/' + exportId + '?format=' + f}>
                      Exporter {f.toUpperCase()}{' '}
                    </a>
                  ))}
                  <p>Résultats descriptifs ; aucun gagnant statistiquement établi.</p>
                  <h3>Tailles des chunks des index actifs</h3>
                  <p className="muted">
                    Hybrid réutilise ces trois segmentations et ne possède pas de distribution de
                    chunks propre. Nombre de chunks par tranche de tokens du texte original. Le mode
                    enrichi conserve les mêmes frontières. Ces index actifs peuvent différer des
                    versions figées dans un ancien benchmark.
                  </p>
                  <ResponsiveContainer width="100%" height={280}>
                    <BarChart
                      data={Array.from({ length: 6 }, (_, bucket) => ({
                        label:
                          bucket === 5
                            ? 'Plus de 500'
                            : `${bucket * 100 + 1}–${(bucket + 1) * 100}`,
                        ...Object.fromEntries(
                          methods.map((m) => [
                            m,
                            (
                              status?.indexes.find(
                                (idx) => idx.active && idx.method === m && idx.mode === 'baseline',
                              )?.token_distribution || []
                            ).filter((n) =>
                              bucket === 5 ? n > 500 : n > bucket * 100 && n <= (bucket + 1) * 100,
                            ).length,
                          ]),
                        ),
                      }))}
                    >
                      <XAxis dataKey="label" />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Legend />
                      {methods.map((m, i) => (
                        <Bar
                          key={m}
                          dataKey={m}
                          name={methodLabel(m)}
                          fill={['#287969', '#546e9c', '#b2925a'][i]}
                        />
                      ))}
                    </BarChart>
                  </ResponsiveContainer>
                  <h3>Volume et durée de construction</h3>
                  <p className="muted">
                    Durée enregistrée de la phase embeddings et insertion, avec le cache disponible
                    lors de l’exécution ; elle exclut l’extraction et le découpage. Une reprise peut
                    réutiliser des embeddings déjà calculés.
                  </p>
                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Méthode</th>
                          <th>Mode</th>
                          <th>Pages</th>
                          <th>Chunks</th>
                          <th>Durée (s)</th>
                        </tr>
                      </thead>
                      <tbody>
                        {status?.indexes
                          .filter((idx) => idx.active)
                          .map((idx) => (
                            <tr key={idx.collection}>
                              <td>{methodLabel(idx.method)}</td>
                              <td>{modeLabel(idx.mode)}</td>
                              <td>{idx.pages}</td>
                              <td>{idx.count}</td>
                              <td>{idx.seconds?.toFixed(1) ?? 'Non mesurée'}</td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}
            </>
          )}
          {tab === 7 && rows.length > 0 && <ScientificSummary benchmarkId={exportId} />}
          {tab === 7 && <ScientificScoreboard />}
          {tab === 7 && <AnswerReview />}
          {tab === 8 && (
            <>
              <JobMonitor />
              <section>
                <h2>Indexation explicite</h2>
                <p>
                  Chaque lancement construit les six configurations. Le modèle local est chargé à la
                  demande ; l’opération peut être longue.
                </p>
                <label>
                  Nombre de pages
                  <input
                    type="number"
                    min={1}
                    max={2000}
                    value={pages}
                    onChange={(e) => setPages(+e.target.value)}
                  />
                </label>
                <Button
                  disabled={busy}
                  onClick={() =>
                    run(async () => setJob((await api<{ id: string }>('index', { pages })).id))
                  }
                >
                  Lancer l’indexation
                </Button>
                <p aria-live="polite">{jobState}</p>
              </section>
              <section>
                <h2>Modèles et confidentialité</h2>
                <p>Modèle Gemini configuré : {status?.gemini_model || 'Non disponible'}</p>
                <p>Embeddings : {status?.embedding_model || 'Non disponible'}</p>
                <p>
                  Gemini :{' '}
                  {status?.gemini_configured
                    ? 'Clé configurée côté serveur ; appel à vérifier'
                    : 'Non configuré'}
                </p>
                <p>
                  Mode local mono-utilisateur. Configuration serveur via les variables
                  d’environnement.
                </p>
              </section>
            </>
          )}
        </div>
      </main>
      {selected && (
        <div
          className="overlay"
          onClick={() => setSelected(undefined)}
          onKeyDown={(e) => {
            if (e.key === 'Escape') setSelected(undefined);
            if (e.key === 'Tab') {
              const elements = e.currentTarget.querySelectorAll<HTMLElement>('button,a,summary');
              const first = elements[0],
                last = elements[elements.length - 1];
              if (e.shiftKey && document.activeElement === first) {
                e.preventDefault();
                last?.focus();
              } else if (!e.shiftKey && document.activeElement === last) {
                e.preventDefault();
                first?.focus();
              }
            }
          }}
        >
          <section
            role="dialog"
            aria-modal="true"
            aria-labelledby="source-dialog-title"
            className="detail"
            onClick={(e) => e.stopPropagation()}
          >
            <Button id="close-source" onClick={() => setSelected(undefined)}>
              Fermer
            </Button>
            <h2 id="source-dialog-title">Source · page {selected.pdf_page_start}</h2>
            <p>{selected.hierarchy_path.join(' › ')}</p>
            <p>
              {selected.tokens} tokens · {selected.score_type === 'rrf' ? 'fusion RRF' : 'cosinus'}{' '}
              {selected.score?.toFixed(4) ?? 'non classé'}
            </p>
            <h3>Texte original</h3>
            <pre>{selected.source_text}</pre>
            <h3>Texte contextualisé</h3>
            <pre>{selected.contextualized_text}</pre>
            <details>
              <summary>Métadonnées complètes</summary>
              <pre>{JSON.stringify(selected, null, 2)}</pre>
            </details>
            <h3>Provenance</h3>
            <pre>{JSON.stringify(selected.source_offsets, null, 2)}</pre>
            <a href={'/api/v1/documents/pdf#page=' + selected.pdf_page_start} target="_blank">
              Consulter la page PDF
            </a>
          </section>
        </div>
      )}
    </div>
  );
}
