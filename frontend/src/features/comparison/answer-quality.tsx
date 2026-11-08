export type AnswerQuality = {
  citations_valid: boolean;
  invalid_citations: number[];
  missing_citations: boolean;
  declared_abstention?: boolean;
  status: string;
  claims?: { numeric_tokens_not_found: string[] }[];
};
export function AnswerQualityDetails({ quality }: { quality?: AnswerQuality }) {
  if (!quality)
    return <p className="muted">Qualité de la réponse générée : contrôles non disponibles.</p>;
  return (
    <details>
      <summary>Qualité de la réponse générée — contrôles automatiques</summary>
      <p>{quality.status}</p>
      <p>
        Citations :{' '}
        {quality.citations_valid
          ? 'identifiants présents dans les sources transmises'
          : 'identifiants hors contexte détectés'}
        . Leur validité ne certifie pas le support des affirmations.
      </p>
      {!!quality.invalid_citations.length && (
        <p role="alert">
          Citations non transmises à Gemini :{' '}
          {quality.invalid_citations.map((n) => `[S${n}]`).join(', ')}.
        </p>
      )}
      {quality.missing_citations && (
        <p role="alert">Réponse sans citation : affirmations à vérifier.</p>
      )}
      {quality.claims?.some((c) => c.numeric_tokens_not_found.length > 0) && (
        <p role="alert">Des valeurs numériques ne sont pas retrouvées dans les passages cités.</p>
      )}
      <p>
        Couverture des éléments attendus et absence d’affirmations non justifiées : non certifiées.
        Ces contrôles ne modifient pas la note de retrieval.
      </p>
    </details>
  );
}
