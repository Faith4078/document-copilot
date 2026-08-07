import { CopilotMark } from '@/components/CopilotMark';
import { Button } from '@/components/ui/button';
import type { Citation, Message } from '@/lib/api';

export function ChatMessage({ message, onCitation }: { message: Message; onCitation: (citation: Citation) => void }) {
  if (message.role === 'user') {
    return (
      <article className="ml-auto max-w-[90%] rounded-3xl bg-foreground px-4 py-2.5 text-background sm:max-w-2xl">
        <p className="break-words whitespace-pre-wrap text-sm leading-7">{message.content}</p>
      </article>
    );
  }

  return (
    <article className="flex w-full max-w-3xl items-start gap-3 sm:gap-4">
      <CopilotMark className="mt-0.5 size-8 sm:size-9" />
      <div className="min-w-0 flex-1 pt-0.5">
        <p className="mb-1 text-xs font-semibold text-foreground">Document Copilot</p>
        {message.content ? (
          <p className="break-words whitespace-pre-wrap text-sm leading-7">{message.content}</p>
        ) : (
          <span className="flex h-7 items-center gap-1" aria-label="Document Copilot is responding">
            <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:-0.3s]" />
            <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground [animation-delay:-0.15s]" />
            <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground" />
          </span>
        )}
        {!!message.citations.length && <div className="mt-4 flex flex-wrap gap-2">{message.citations.map((citation) => (
          <Button key={citation.chunk_id} variant="outline" size="xs" onClick={() => onCitation(citation)} className="max-w-full rounded-full bg-white px-3">{citation.label}</Button>
        ))}</div>}
      </div>
    </article>
  );
}
