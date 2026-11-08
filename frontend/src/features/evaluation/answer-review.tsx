'use client';
import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../lib/api';
import { Button } from '../../components/ui/button';

const dimensions = [
  ['relevance', 'Pertinence de la réponse'],
  ['faithfulness', 'Fidélité aux sources'],
  ['coverage', 'Couverture des éléments attendus'],
  ['citation_accuracy', 'Exactitude des citations'],
  ['supported_claims', 'Absence d’affirmations non supportées'],
] as const;
type Dimension = (typeof dimensions)[number][0];
type Conversation = {
  id: string;
  title: string;
  messages: {
    role: string;
    text: string;
    sources?: { hits: { source_text: string; pdf_page_start: number }[] };
  }[];
};
type Review = {
  id: string;
  reviewer: string;
  notes: string;
  assessment_type: string;
  reviewed_at: string;
} & Record<Dimension, number>;

export function AnswerReview() {
  const client = useQueryClient();
  const conversations = useQuery({
    queryKey: ['review-conversations'],
    queryFn: () => api<Conversation[]>('conversations'),
  });
  const reviews = useQuery({
    queryKey: ['answer-reviews'],
    queryFn: () => api<Review[]>('answer-reviews'),
  });
  const [selected, setSelected] = useState('');
  const [reviewer, setReviewer] = useState('');
  const [notes, setNotes] = useState('');
  const [scores, setScores] = useState<Partial<Record<Dimension, number>>>({});
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const choices = (conversations.data || []).flatMap((conversation) =>
    conversation.messages.flatMap((answer, i) =>
      answer.role === 'assistant'
        ? [{ key: `${conversation.id}:${i}`, conversation, answer, i }]
        : [],
    ),
  );
  const current = choices.find((choice) => choice.key === selected);
  return (
    <section>
      <h2>Évaluation des réponses générées</h2>
      <p>
        Grille distincte des métriques de retrieval. Lisez la réponse et ses passages avant de noter
        chaque dimension de 0 (insatisfaisant) à 4 (entièrement satisfait). L’absence de note reste
        une absence de jugement.
      </p>
      <p className="muted">
        Ces notes sont des jugements déclarés par leur auteur, sans validation indépendante. Elles
        ne prouvent pas automatiquement une vérité juridique ni la supériorité d’une méthode.
      </p>
      {(conversations.error || reviews.error) && (
        <p role="alert">
          Impossible de charger les évaluations : {(conversations.error || reviews.error)?.message}
        </p>
      )}
      {!choices.length && (
        <p>
          Aucune réponse enregistrée à évaluer. Les recherches seules ne sont pas des réponses
          Gemini.
        </p>
      )}
      {!!choices.length && (
        <form
          onSubmit={async (event) => {
            event.preventDefault();
            if (!current) return;
            setBusy(true);
            setMessage('');
            try {
              await api('answer-reviews', {
                conversation_id: current.conversation.id,
                message_index: current.i,
                reviewer,
                notes,
                ...scores,
              });
              setMessage('Évaluation enregistrée comme jugement déclaré.');
              await client.invalidateQueries({ queryKey: ['answer-reviews'] });
            } catch (e) {
              setMessage(e instanceof Error ? e.message : 'Enregistrement impossible.');
            } finally {
              setBusy(false);
            }
          }}
        >
          <label>
            Réponse à examiner
            <select
              aria-label="Réponse à examiner"
              required
              value={selected}
              onChange={(event) => {
                setSelected(event.target.value);
                setScores({});
                setMessage('');
              }}
            >
              <option value="">Sélectionner une réponse</option>
              {choices.map((choice) => (
                <option key={choice.key} value={choice.key}>
                  {choice.conversation.title} · réponse {choice.i + 1}
                </option>
              ))}
            </select>
          </label>
          {current && (
            <>
              <blockquote className="answer">{current.answer.text}</blockquote>
              <details>
                <summary>Passages enregistrés avec cette réponse</summary>
                {current.answer.sources?.hits.map((hit, i) => (
                  <article key={i}>
                    <h3>
                      Source S{i + 1} · page {hit.pdf_page_start}
                    </h3>
                    <p>{hit.source_text}</p>
                  </article>
                )) || <p>Aucune source enregistrée.</p>}
              </details>
            </>
          )}
          <label>
            Auteur du jugement
            <input
              required
              minLength={2}
              maxLength={100}
              value={reviewer}
              onChange={(event) => setReviewer(event.target.value)}
            />
          </label>
          {dimensions.map(([key, label]) => (
            <label key={key}>
              {label}
              <select
                aria-label={label}
                required
                value={scores[key] ?? ''}
                onChange={(event) =>
                  setScores((old) => ({
                    ...old,
                    [key]: event.target.value === '' ? undefined : Number(event.target.value),
                  }))
                }
              >
                <option value="">Non évalué</option>
                {[0, 1, 2, 3, 4].map((score) => (
                  <option key={score} value={score}>
                    {score} / 4
                  </option>
                ))}
              </select>
            </label>
          ))}
          <label>
            Justification et limites
            <textarea
              maxLength={4000}
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
            />
          </label>
          <Button
            disabled={busy || !current || dimensions.some(([key]) => scores[key] === undefined)}
            type="submit"
          >
            {busy ? 'Enregistrement…' : 'Enregistrer le jugement'}
          </Button>
        </form>
      )}
      <p role="status">{message}</p>
      {!!reviews.data?.length && (
        <details>
          <summary>Jugements enregistrés ({reviews.data.length})</summary>
          {reviews.data.map((review) => (
            <article key={review.id}>
              <h3>
                {review.reviewer} · {new Date(review.reviewed_at).toLocaleString('fr-FR')}
              </h3>
              <p>{dimensions.map(([key, label]) => `${label} : ${review[key]}/4`).join(' · ')}</p>
              <p>{review.notes}</p>
              <small>{review.assessment_type}</small>
            </article>
          ))}
        </details>
      )}
    </section>
  );
}
