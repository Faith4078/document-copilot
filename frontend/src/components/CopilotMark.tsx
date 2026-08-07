import { Sparkles } from 'lucide-react';

export function CopilotMark({ className = '' }: { className?: string }) {
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-full bg-[conic-gradient(from_210deg,#36c5f0,#7c5cff,#ef5da8,#f6b73c,#36c5f0)] p-[2px] shadow-sm ${className}`}
      aria-label="Document Copilot"
    >
      <span className="flex size-full items-center justify-center rounded-full bg-white text-foreground">
        <Sparkles className="size-[48%]" strokeWidth={2.2} />
      </span>
    </span>
  );
}
