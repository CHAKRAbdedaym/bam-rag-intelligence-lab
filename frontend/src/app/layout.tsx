import './globals.css';
export const metadata = {
  title: 'BAM RAG Intelligence Lab',
  description: 'Laboratoire de recherche réglementaire — corpus fin 2023',
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
