import { isAuthApiError } from '@neondatabase/auth';
import { ArrowLeft, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { authClient } from '@/lib/auth';

type Mode = 'sign-in' | 'sign-up';

export function SignInPage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<Mode>('sign-in');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState('');
  const [credentialsInvalid, setCredentialsInvalid] = useState(false);

  function clearError() {
    setFormError('');
    setCredentialsInvalid(false);
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    clearError();
    setSubmitting(true);
    try {
      const result = mode === 'sign-in'
        ? await authClient.signIn.email({ email, password })
        : await authClient.signUp.email({ email, password, name: email.split('@')[0] || 'Researcher' });
      if (result.error) {
        const message = result.error.message || 'Authentication failed. Please try again.';
        setFormError(message);
        setCredentialsInvalid(true);
        toast.error(message);
        return;
      }
      toast.success(mode === 'sign-in' ? 'Welcome back.' : 'Account created. Your future chats will be saved.');
      navigate('/');
    } catch (cause) {
      const message = isAuthApiError(cause) && cause.message
        ? cause.message
        : 'The authentication service could not be reached. Please try again.';
      setFormError(message);
      setCredentialsInvalid(false);
      toast.error(message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="relative flex min-h-svh items-center justify-center bg-[#f7f5f2] p-4">
      <Link to="/" className="absolute left-4 top-4 inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="size-4" /> Continue as guest
      </Link>
      <Card className="w-full max-w-sm border-black/5 bg-white/90 shadow-xl shadow-black/5">
        <CardHeader className="text-center">
          <div className="mx-auto mb-2 flex size-10 items-center justify-center rounded-xl bg-primary text-primary-foreground"><Sparkles className="size-5" /></div>
          <CardTitle>{mode === 'sign-in' ? 'Save your research' : 'Create your workspace'}</CardTitle>
          <CardDescription>{mode === 'sign-in' ? 'Sign in to restore your conversation history.' : 'Create an account to keep conversations across sessions.'}</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="flex flex-col gap-4" onSubmit={handleSubmit}>
            <div className="grid gap-1.5">
              <Label htmlFor="email">Email address</Label>
              <Input id="email" name="email" type="email" inputMode="email" autoComplete="email" required aria-invalid={credentialsInvalid || undefined} aria-describedby={formError ? 'authentication-error' : undefined} value={email} onChange={(event) => { setEmail(event.target.value); clearError(); }} />
            </div>
            <div className="grid gap-1.5">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                name="password"
                type="password"
                autoComplete={mode === 'sign-in' ? 'current-password' : 'new-password'}
                required
                minLength={8}
                maxLength={128}
                aria-invalid={credentialsInvalid || undefined}
                aria-describedby={[mode === 'sign-up' ? 'password-requirements' : '', formError ? 'authentication-error' : ''].filter(Boolean).join(' ') || undefined}
                value={password}
                onChange={(event) => { setPassword(event.target.value); clearError(); }}
              />
              {mode === 'sign-up' ? (
                <p id="password-requirements" className="rounded-lg border border-border bg-muted/70 px-3 py-2 text-xs leading-5 text-muted-foreground">
                  <span className="font-medium text-foreground">Password requirement:</span> use at least 8 characters.
                </p>
              ) : null}
            </div>
            {formError ? <p id="authentication-error" role="alert" className="text-sm leading-5 text-destructive">{formError}</p> : null}
            <Button type="submit" disabled={submitting}>{submitting ? 'Please wait…' : mode === 'sign-in' ? 'Sign in' : 'Create account'}</Button>
            <Button type="button" variant="link" className="h-auto whitespace-normal py-1 text-muted-foreground" onClick={() => { setMode(mode === 'sign-in' ? 'sign-up' : 'sign-in'); clearError(); }}>
              {mode === 'sign-in' ? 'New here? Create an account' : 'Already have an account? Sign in'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </main>
  );
}
