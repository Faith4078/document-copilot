import { authClient } from '@/lib/auth';

export function useSession() {
  const session = authClient.useSession();
  return {
    session: session.data,
    user: session.data?.user ?? null,
    loading: session.isPending,
  };
}
