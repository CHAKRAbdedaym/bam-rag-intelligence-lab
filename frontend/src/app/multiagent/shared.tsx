'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { Button } from '../../components/ui/button';
export const statusLabels: Record<string, string> = {
  QUEUED: 'En attente',
  RETRIEVING: 'Recherche documentaire',
  DRAFTING: 'Rédaction initiale',
  VALIDATING: 'Contrôles croisés',
  REVISING: 'Révision',
  FINALIZING: 'Finalisation',
  VALIDATED: 'Contrôles logiciels satisfaits',
  PARTIALLY_VALIDATED: 'Validation partielle',
  BLOCKED: 'Analyse bloquée',
  TIMEOUT: 'Délai dépassé',
  FAILED: 'Échec',
  CANCELLED: 'Annulée',
  RUNNING: 'En cours',
  COMPLETED: 'Terminée',
  PARTIAL: 'Partielle',
  NOT_RUN: 'Non exécutée',
};
export function PhaseHeader() {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    const value = localStorage.getItem('bam-theme') === 'dark';
    setDark(value);
    document.documentElement.dataset.theme = value ? 'dark' : 'light';
  }, []);
  return (
    <header className="ma-header">
      <Link href="/">BAM · RAG LAB</Link>
      <nav>
        <Link href="/multiagent">Poser une question</Link>
        <Link href="/multiagent/evaluation">Comparer les résultats</Link>
        <Button
          onClick={() => {
            const next = !dark;
            setDark(next);
            localStorage.setItem('bam-theme', next ? 'dark' : 'light');
            document.documentElement.dataset.theme = next ? 'dark' : 'light';
          }}
        >
          Changer le thème
        </Button>
      </nav>
    </header>
  );
}

export function failureExplanation(code?: string, fallback?: string) {
  const messages: Record<string, string> = {
    GEMINI_INVALID_REQUEST:
      'Le format de cet essai a été refusé par Gemini. Aucune réponse n’a été produite. Réessayez cette question pour utiliser le format courant de l’application.',
    GEMINI_UNAVAILABLE:
      'Google Gemini est temporairement indisponible. La recherche documentaire reste accessible. Réessayez plus tard.',
    GEMINI_QUOTA_EXHAUSTED:
      'La limite de requêtes Gemini a été atteinte. Attendez la réinitialisation du quota avant de réessayer.',
    GEMINI_KEY_MISSING:
      'La clé Gemini n’est pas configurée sur le serveur. Les sources peuvent être consultées, mais la réponse ne peut pas être rédigée.',
    GEMINI_AUTHENTICATION: 'Google refuse la clé API. Vérifiez la clé configurée sur le serveur.',
    RETRIEVAL_UNAVAILABLE:
      'Le moteur de recherche documentaire n’est pas disponible. Vérifiez les services avant de réessayer.',
    GEMINI_TIMEOUT: 'Gemini n’a pas répondu à temps. Cet essai n’a pas pu être terminé.',
  };
  return (
    messages[code || ''] ||
    fallback ||
    'L’analyse n’a pas pu être terminée. Consultez les sources et les détails, ou réessayez.'
  );
}
