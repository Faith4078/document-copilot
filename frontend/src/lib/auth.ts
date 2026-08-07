import { createAuthClient } from '@neondatabase/auth';
import { BetterAuthReactAdapter } from '@neondatabase/auth/react/adapters';

import { env } from '@/lib/env';

export const authClient = createAuthClient(env.VITE_NEON_AUTH_URL, {
  adapter: BetterAuthReactAdapter(),
});

export async function getAccessToken(): Promise<string | null> {
  // The hosted auth response does not expose set-auth-jwt, so getSession() can
  // contain an opaque session token instead of the JWT our backend verifies.
  const result = await authClient.token();
  return result.data?.token ?? null;
}
