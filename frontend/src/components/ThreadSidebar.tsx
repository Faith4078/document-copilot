import { History, LogIn, LogOut, MessageSquarePlus, PanelLeftClose } from 'lucide-react';

import { CopilotMark } from '@/components/CopilotMark';
import { ThreadHistoryItem } from '@/components/ThreadHistoryItem';
import { Button } from '@/components/ui/button';
import type { Thread } from '@/lib/api';
import { cn } from '@/lib/utils';

type UserSummary = { name: string; email: string };

type Props = {
  user: UserSummary | null;
  threads: Thread[];
  activeId: string | null;
  open: boolean;
  onClose: () => void;
  onSelect: (id: string) => void;
  onCreate: () => void;
  onRename: (id: string, title: string) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
  onSignIn: () => void;
  onSignOut: () => void;
};

export function ThreadSidebar({ user, threads, activeId, open, onClose, onSelect, onCreate, onRename, onDelete, onSignIn, onSignOut }: Props) {
  return (
    <>
      {open ? <button className="fixed inset-0 z-30 bg-black/20 backdrop-blur-[1px] md:hidden" onClick={onClose} aria-label="Close sidebar" /> : null}
      <aside className={cn(
        'fixed inset-y-0 left-0 z-40 flex w-[280px] flex-col border-r border-black/5 bg-[#f1efeb] transition-transform duration-200 md:static md:z-auto md:h-dvh md:transition-[width,opacity]',
        open ? 'translate-x-0 md:w-[280px] md:opacity-100' : '-translate-x-full md:w-0 md:overflow-hidden md:border-0 md:opacity-0',
      )}>
        <div className="flex h-14 shrink-0 items-center justify-between px-3">
          <div className="flex items-center gap-2 px-1"><CopilotMark className="size-7" /><span className="font-semibold tracking-tight">Copilot</span></div>
          <Button size="icon-sm" variant="ghost" onClick={onClose} aria-label="Collapse sidebar"><PanelLeftClose /></Button>
        </div>

        <div className="px-3 pb-3">
          <Button variant="ghost" className="w-full justify-start gap-3 bg-black/[0.04]" onClick={onCreate}><MessageSquarePlus /> New conversation</Button>
        </div>

        <div className="flex min-h-0 flex-1 flex-col">
          <div className="flex items-center gap-2 px-4 py-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground"><History className="size-3.5" /> Conversations</div>
          {user ? (
            <nav className="min-h-0 flex-1 overflow-y-auto px-2 pb-3" aria-label="Conversation history">
              {threads.map((thread) => (
                <ThreadHistoryItem
                  key={thread.id}
                  thread={thread}
                  active={activeId === thread.id}
                  onSelect={() => onSelect(thread.id)}
                  onRename={(title) => onRename(thread.id, title)}
                  onDelete={() => onDelete(thread.id)}
                />
              ))}
              {!threads.length ? <p className="px-3 py-4 text-sm leading-5 text-muted-foreground">Your saved conversations will appear here.</p> : null}
            </nav>
          ) : (
            <div className="mx-3 rounded-xl border border-black/5 bg-white/60 p-3">
              <p className="text-sm font-medium">Guest conversation</p>
              <p className="mt-1 text-xs leading-5 text-muted-foreground">This chat works normally, but disappears when you leave.</p>
              <Button variant="outline" size="sm" className="mt-3 w-full gap-2 bg-white" onClick={onSignIn}><LogIn /> Sign in to save</Button>
            </div>
          )}
        </div>

        <div className="shrink-0 border-t border-black/5 p-3">
          {user ? (
            <div className="flex items-center gap-2">
              <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-white text-xs font-semibold shadow-sm">{(user.name || user.email).slice(0, 1).toUpperCase()}</span>
              <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{user.name || 'Researcher'}</p><p className="truncate text-xs text-muted-foreground">{user.email}</p></div>
              <Button size="icon-sm" variant="ghost" onClick={onSignOut} aria-label="Sign out"><LogOut /></Button>
            </div>
          ) : <p className="text-center text-xs text-muted-foreground">Answers are grounded in the document corpus.</p>}
        </div>
      </aside>
    </>
  );
}
