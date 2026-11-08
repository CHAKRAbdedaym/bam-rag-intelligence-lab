'use client';
import { Document, Page, pdfjs } from 'react-pdf';
import { useEffect, useRef, useState } from 'react';
import 'react-pdf/dist/Page/TextLayer.css';
import 'react-pdf/dist/Page/AnnotationLayer.css';
pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  'pdfjs-dist/build/pdf.worker.min.mjs',
  import.meta.url,
).toString();
export default function PdfViewer({ page }: { page: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(600);
  useEffect(() => {
    if (!ref.current) return;
    const r = new ResizeObserver((entries) =>
      setWidth(Math.min(entries[0].contentRect.width, 900)),
    );
    r.observe(ref.current);
    return () => r.disconnect();
  }, []);
  return (
    <div ref={ref} className="pdf-viewer">
      <Document
        file="/api/v1/documents/pdf"
        loading="Chargement du document…"
        error="Le document PDF est indisponible."
      >
        <Page
          pageNumber={page}
          width={width}
          loading="Chargement de la page…"
          error="Cette page ne peut pas être affichée."
        />
      </Document>
      <small>Page source {page}. Aucun surlignage de coordonnées non vérifiées.</small>
    </div>
  );
}
