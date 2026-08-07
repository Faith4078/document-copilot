import { ArrowUp, PanelLeftOpen } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';

import { ChatMessage } from '@/components/ChatMessage';
import { CitationPanel } from '@/components/CitationPanel';
import { CopilotMark } from '@/components/CopilotMark';
import { ThreadSidebar } from '@/components/ThreadSidebar';
import { Button } from '@/components/ui/button';
import { useSession } from '@/hooks/useSession';
import {
  createThread, deleteThread, getMessages, getThreads, renameThread, streamChat, streamGuestChat,
  type Citation, type Message, type StreamEvent, type Thread,
} from '@/lib/api';
import { authClient } from '@/lib/auth';
import { ApiError } from '@/lib/http';

function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) return error instanceof Error ? error.message : 'Something unexpected went wrong. Please try again.';
  if (error.isNetworkError) return 'The backend cannot be reached. Check your connection and try again.';
  if (error.status === 401) {
    const detail = typeof error.body === 'object' && error.body !== null && 'detail' in error.body
      ? error.body.detail
      : null;
    return typeof detail === 'string' ? detail : 'Your session has expired. Sign in again.';
  }
  if (error.status === 403) return 'You do not have access to that conversation.';
  if (error.status === 404) return 'That conversation no longer exists.';
  if (error.status === 422) return 'That message could not be submitted.';
  if (error.status === 502) return 'The research service is temporarily unavailable.';
  return 'The server encountered an error. Please try again.';
}

export function ShellPage() {
  const navigate = useNavigate();
  const { user } = useSession();
  const userId = user?.id ?? null;
  const [sidebarOpen, setSidebarOpen] = useState(() => window.innerWidth >= 768);
  const [threads, setThreads] = useState<Thread[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState('');
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!userId) {
      setThreads([]);
      setActiveId(null);
      setMessages([]);
      return;
    }
    setLoading(true);
    getThreads().then((items) => {
      setThreads(items);
      setActiveId(items[0]?.id ?? null);
    }).catch((cause: unknown) => toast.error(errorMessage(cause))).finally(() => setLoading(false));
  }, [userId]);

  useEffect(() => {
    if (!userId || !activeId) return;
    setLoading(true);
    getMessages(activeId).then(setMessages).catch((cause: unknown) => toast.error(errorMessage(cause))).finally(() => setLoading(false));
  }, [activeId, userId]);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  function handleNewConversation() {
    setActiveId(null);
    setMessages([]);
    setSelectedCitation(null);
    if (window.innerWidth < 768) setSidebarOpen(false);
  }

  async function handleRenameThread(threadId: string, title: string) {
    try {
      const updated = await renameThread(threadId, title);
      setThreads((current) => current.map((thread) => thread.id === threadId ? updated : thread));
      toast.success('Conversation renamed.');
    } catch (cause) {
      toast.error(errorMessage(cause));
      throw cause;
    }
  }

  async function handleDeleteThread(threadId: string) {
    try {
      await deleteThread(threadId);
      const remaining = threads.filter((thread) => thread.id !== threadId);
      setThreads(remaining);
      if (activeId === threadId) {
        setActiveId(remaining[0]?.id ?? null);
        setMessages([]);
        setSelectedCitation(null);
      }
      toast.success('Conversation deleted.');
    } catch (cause) {
      toast.error(errorMessage(cause));
    }
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = question.trim();
    if (!content || sending) return;

    let threadId = activeId;
    if (user && !threadId) {
      try {
        const thread = await createThread();
        threadId = thread.id;
        setThreads((current) => [thread, ...current]);
        setActiveId(thread.id);
      } catch (cause) {
        toast.error(errorMessage(cause));
        return;
      }
    }

    const priorMessages = messages;
    const userMessage: Message = { id: crypto.randomUUID(), role: 'user', content, citations: [] };
    const assistantId = crypto.randomUUID();
    setMessages((current) => [...current, userMessage, { id: assistantId, role: 'assistant', content: '', citations: [] }]);
    setQuestion('');
    setSending(true);

    let receivedText = false;
    const onEvent = (streamEvent: StreamEvent) => {
      if (streamEvent.type === 'status' && !receivedText) setMessages((current) => current.map((item) => item.id === assistantId ? { ...item, content: streamEvent.message } : item));
      if (streamEvent.type === 'text-delta') {
        setMessages((current) => current.map((item) => item.id === assistantId ? { ...item, content: receivedText ? item.content + streamEvent.delta : streamEvent.delta } : item));
        receivedText = true;
      }
      if (streamEvent.type === 'citations') setMessages((current) => current.map((item) => item.id === assistantId ? { ...item, id: streamEvent.message_id, citations: streamEvent.citations } : item));
      if (streamEvent.type === 'error') throw new ApiError(streamEvent.detail, { status: streamEvent.status, isNetworkError: false });
    };

    try {
      if (user && threadId) await streamChat(threadId, content, onEvent);
      else await streamGuestChat(content, priorMessages, onEvent);
      if (user) setThreads(await getThreads());
    } catch (cause) {
      setMessages((current) => current.filter((item) => item.id !== assistantId && item.id !== userMessage.id));
      toast.error(errorMessage(cause));
    } finally {
      setSending(false);
    }
  }

  const activeTitle = threads.find((thread) => thread.id === activeId)?.title;
  const firstName = user?.name?.split(' ')[0];

  return (
    <main className="flex h-dvh min-h-0 overflow-hidden bg-[#faf9f7] text-foreground">
      <ThreadSidebar
        user={user ? { name: user.name, email: user.email } : null}
        threads={threads}
        activeId={activeId}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onSelect={(id) => { setActiveId(id); if (window.innerWidth < 768) setSidebarOpen(false); }}
        onCreate={handleNewConversation}
        onRename={handleRenameThread}
        onDelete={handleDeleteThread}
        onSignIn={() => navigate('/sign-in')}
        onSignOut={() => { void authClient.signOut(); toast.success('Signed out. New chats will stay on this device only.'); }}
      />

      <section className="relative flex min-w-0 flex-1 flex-col rounded-none bg-[#faf9f7] md:my-1 md:mr-1 md:rounded-xl md:border md:border-black/5">
        <header className="flex h-14 shrink-0 items-center justify-between px-3 sm:px-5">
          <div className="flex min-w-0 items-center gap-2">
            {!sidebarOpen ? <Button size="icon-sm" variant="ghost" onClick={() => setSidebarOpen(true)} aria-label="Open sidebar"><PanelLeftOpen /></Button> : null}
            <p className="truncate text-sm font-medium text-muted-foreground">{activeTitle ?? 'Document Copilot'}</p>
          </div>
          {user ? <span className="flex size-8 items-center justify-center rounded-full border bg-white text-xs font-semibold">{(user.name || user.email).slice(0, 1).toUpperCase()}</span> : <Button size="sm" variant="outline" className="bg-white" onClick={() => navigate('/sign-in')}>Sign in</Button>}
        </header>

        <div className="min-h-0 flex-1 overscroll-contain overflow-y-auto px-3 pb-36 pt-4 sm:px-6 md:px-10">
          <div className="mx-auto flex max-w-3xl flex-col gap-7">
            {loading ? <p className="py-8 text-center text-sm text-muted-foreground">Restoring conversation…</p> : null}
            {!loading && !messages.length ? (
              <div className="flex min-h-[52vh] flex-col items-center justify-center text-center">
                <CopilotMark className="mb-4 size-11 shadow-lg shadow-primary/10" />
                <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Hey{firstName ? `, ${firstName}` : ''}! What are we researching?</h1>
                <p className="mt-3 max-w-lg text-sm leading-6 text-muted-foreground">Ask questions across the document corpus, compare disclosures, or continue a previous thread. Every supported claim includes its source.</p>
                {!user ? <p className="mt-4 rounded-full bg-black/[0.04] px-3 py-1.5 text-xs text-muted-foreground">Guest mode · this conversation is not saved</p> : null}
              </div>
            ) : null}
            {messages.map((message) => <ChatMessage key={message.id} message={message} onCitation={setSelectedCitation} />)}
            <div ref={endRef} />
          </div>
        </div>

        <form onSubmit={handleSubmit} className="pointer-events-none absolute inset-x-0 bottom-0 bg-gradient-to-t from-[#faf9f7] via-[#faf9f7] to-transparent px-3 pb-3 pt-10 sm:px-6 sm:pb-5">
          <div className="pointer-events-auto mx-auto flex max-w-3xl items-end gap-2 rounded-2xl border border-black/10 bg-white p-2 shadow-xl shadow-black/10 transition-shadow focus-within:border-black focus-within:ring-3 focus-within:ring-black/20">
            <label htmlFor="copilot-question" className="sr-only">Ask Document Copilot a question</label>
            <textarea id="copilot-question" value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); event.currentTarget.form?.requestSubmit(); } }} rows={1} maxLength={10000} placeholder="Message Document Copilot" className="max-h-36 min-h-11 min-w-0 flex-1 resize-none bg-transparent px-3 py-2.5 text-base outline-none placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm" disabled={sending} aria-describedby="copilot-question-help" />
            <Button type="submit" size="icon" className="rounded-xl" disabled={!question.trim() || sending} aria-label="Send question"><ArrowUp /></Button>
          </div>
          <p id="copilot-question-help" className="mx-auto mt-2 max-w-3xl text-center text-[10px] text-muted-foreground sm:text-xs">Press Enter to send or Shift+Enter for a new line. Verify important decisions against the cited source.</p>
        </form>
      </section>
      {selectedCitation ? <CitationPanel citation={selectedCitation} onClose={() => setSelectedCitation(null)} /> : null}
    </main>
  );
}
