import { ExternalLink, X } from 'lucide-react';

import { Button } from '@/components/ui/button';
import type { Citation } from '@/lib/api';

export function CitationPanel({ citation, onClose }: { citation: Citation; onClose: () => void }) {
  return (
    <aside className="fixed inset-0 z-20 w-full max-w-none overscroll-contain overflow-y-auto bg-background p-4 shadow-2xl sm:inset-y-0 sm:right-0 sm:left-auto sm:max-w-md sm:border-l sm:p-6">
      <div className="mb-6 flex items-start justify-between gap-4">
        <div className="min-w-0"><p className="truncate text-xs font-medium uppercase tracking-wider text-muted-foreground">{citation.label}</p><h2 className="mt-1 break-words text-lg font-semibold">{citation.company} ({citation.ticker})</h2></div>
        <Button size="icon" variant="ghost" onClick={onClose} aria-label="Close source"><X /></Button>
      </div>
      <dl className="mb-6 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
        <div><dt className="text-muted-foreground">Filing</dt><dd>{citation.filing_type}, FY{citation.fiscal_year}</dd></div>
        <div><dt className="text-muted-foreground">Location</dt><dd>{citation.section ?? (citation.page_number ? `Page ${citation.page_number}` : 'Section unavailable')}</dd></div>
      </dl>
      <blockquote className="break-words whitespace-pre-wrap border-l-2 pl-4 text-sm leading-7">{citation.excerpt}</blockquote>
      <a className="mt-6 inline-flex items-center gap-2 text-sm font-medium underline" href={citation.source_url} target="_blank" rel="noreferrer">Open SEC filing <ExternalLink className="size-4" /></a>
    </aside>
  );
}
