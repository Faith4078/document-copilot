/**
 * Single source of truth for reading environment variables in the frontend.
 * Nothing else in the app should read `import.meta.env.*` directly — import
 * from here instead, so missing config fails fast at boot with a clear error.
 */

function requireEnv(key: string): string {
  const value = import.meta.env[key];
  if (!value) {
    throw new Error(`Missing required environment variable: ${key}`);
  }
  return value;
}

export const env = {
  VITE_API_BASE_URL: requireEnv('VITE_API_BASE_URL'),
  VITE_NEON_AUTH_URL: requireEnv('VITE_NEON_AUTH_URL'),
} as const;
