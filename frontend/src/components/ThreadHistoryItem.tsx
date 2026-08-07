import { Check, Pencil, Trash2, X } from 'lucide-react';
import { type FormEvent, useId, useState } from 'react';

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import type { Thread } from '@/lib/api';
import { cn } from '@/lib/utils';

type Props = {
  thread: Thread;
  active: boolean;
  onSelect: () => void;
  onRename: (title: string) => Promise<void>;
  onDelete: () => Promise<void>;
};

export function ThreadHistoryItem({ thread, active, onSelect, onRename, onDelete }: Props) {
  const [editing, setEditing] = useState(false);
  const [draftTitle, setDraftTitle] = useState(thread.title);
  const [saving, setSaving] = useState(false);
  const titleInputId = useId();

  async function submitRename(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draftTitle.trim() || saving) return;
    setSaving(true);
    try {
      await onRename(draftTitle.trim());
      setEditing(false);
    } catch {
      return;
    } finally {
      setSaving(false);
    }
  }

  if (editing) {
    return (
      <form onSubmit={submitRename} className="mb-1 flex items-center gap-1 rounded-lg bg-white/80 p-1 shadow-sm">
        <label htmlFor={titleInputId} className="sr-only">Conversation title</label>
        <Input id={titleInputId} name="conversation-title" autoFocus value={draftTitle} onChange={(event) => setDraftTitle(event.target.value)} maxLength={160} className="min-w-0 flex-1" aria-invalid={!draftTitle.trim()} />
        <Button type="submit" size="icon-xs" disabled={!draftTitle.trim() || saving} aria-label="Save conversation title"><Check /></Button>
        <Button type="button" size="icon-xs" variant="ghost" onClick={() => setEditing(false)} aria-label="Cancel rename"><X /></Button>
      </form>
    );
  }

  return (
    <div className={cn(
      'mb-0.5 flex items-center rounded-lg pr-1',
      active && 'bg-white/75 font-medium shadow-sm',
    )}>
      <Button variant="ghost" onClick={onSelect} className="h-auto min-w-0 flex-1 justify-start px-3 py-2 text-left text-sm"><span className="truncate">{thread.title}</span></Button>
      <Button size="icon-xs" variant="ghost" onClick={() => { setDraftTitle(thread.title); setEditing(true); }} aria-label={`Rename ${thread.title}`}><Pencil /></Button>
      <AlertDialog>
        <AlertDialogTrigger render={<Button size="icon-xs" variant="ghost" className="text-destructive hover:bg-destructive/10 hover:text-destructive" aria-label={`Delete ${thread.title}`} />}><Trash2 /></AlertDialogTrigger>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete this conversation?</AlertDialogTitle>
            <AlertDialogDescription>“{thread.title}” and all of its messages will be permanently deleted.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction variant="destructive" onClick={() => void onDelete()}>Delete conversation</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
