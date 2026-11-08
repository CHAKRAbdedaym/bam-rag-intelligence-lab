'use client';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../lib/api';
import { Button } from '../../components/ui/button';
type View = {
  reading_text: string;
  removed_formatting: object[];
  ambiguous_hyphenations: object[];
  repeated_margins: { text: string; occurrences: number }[];
  policy: string;
  character_source_offsets: object[];
};
export function ReadingView({ page }: { page: number }) {
  const [opened, setOpened] = useState(false);
  const view = useQuery({
    queryKey: ['reading-view', page],
    queryFn: () => api<View>('documents/reading-view/' + page),
    enabled: opened,
  });
  return (
    <div>
      <Button onClick={() => setOpened(!opened)}>Vue de lecture et traçabilité du nettoyage</Button>
      {opened && (
        <>
          {view.isPending && <p>Préparation de la vue de lecture…</p>}
          {view.error && <p role="alert">{view.error.message}</p>}
          {view.data && (
            <>
              <p>{view.data.policy}</p>
              <pre>{view.data.reading_text}</pre>
              <p>
                {view.data.removed_formatting.length} ajustements de mise en forme ·{' '}
                {view.data.ambiguous_hyphenations.length} césures ambiguës conservées.
              </p>
              <details>
                <summary>
                  Lignes de marge répétées détectées ({view.data.repeated_margins.length})
                </summary>
                {view.data.repeated_margins.map((margin, i) => (
                  <p key={i}>
                    {margin.text} · {margin.occurrences} pages ; texte conservé.
                  </p>
                ))}
              </details>
              <details>
                <summary>Correspondance caractère par caractère vers la source</summary>
                <pre>{JSON.stringify(view.data.character_source_offsets, null, 2)}</pre>
              </details>
            </>
          )}
        </>
      )}
    </div>
  );
}
