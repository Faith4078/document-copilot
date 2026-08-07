import { env } from '@/lib/env';
import { getAccessToken } from '@/lib/auth';

/**
 * A typed error for any failed request — either the network/fetch call
 * itself failed (CORS, offline, DNS, etc.) or the backend responded with a
 * non-2xx status. `isNetworkError` lets callers tell the two apart.
 */
export class ApiError extends Error {
  readonly status: number | null;
  readonly isNetworkError: boolean;
  readonly body: unknown;

  constructor(message: string, options: { status: number | null; isNetworkError: boolean; body?: unknown }) {
    super(message);
    this.name = 'ApiError';
    this.status = options.status;
    this.isNetworkError = options.isNetworkError;
    this.body = options.body;
  }
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  headers?: Record<string, string>;
};

async function buildHeaders(hasBody: boolean, authenticated: boolean): Promise<Record<string, string>> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (hasBody) headers['Content-Type'] = 'application/json';
  if (authenticated) {
    const token = await getAccessToken();
    if (!token) {
      throw new ApiError('The authentication session did not provide an access token', {
        status: 401,
        isNetworkError: false,
        body: { detail: 'Your session has expired. Sign in again.' },
      });
    }
    headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, headers = {} } = options;

  const requestHeaders: Record<string, string> = {
    ...(await buildHeaders(body !== undefined, true)),
    ...headers,
  };

  let response: Response;
  try {
    response = await fetch(`${env.VITE_API_BASE_URL}${path}`, {
      method,
      headers: requestHeaders,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (cause) {
    throw new ApiError('Network request failed', {
      status: null,
      isNetworkError: true,
      body: cause,
    });
  }

  if (!response.ok) {
    let responseBody: unknown = undefined;
    try {
      responseBody = await response.json();
    } catch {
      // Response had no JSON body — leave responseBody undefined.
    }
    throw new ApiError(`Request failed with status ${response.status}`, {
      status: response.status,
      isNetworkError: false,
      body: responseBody,
    });
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

async function stream(path: string, body: unknown, authenticated = true): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${env.VITE_API_BASE_URL}${path}`, {
      method: 'POST', headers: await buildHeaders(true, authenticated), body: JSON.stringify(body),
    });
  } catch (cause) {
    throw new ApiError('Network request failed', { status: null, isNetworkError: true, body: cause });
  }
  if (!response.ok) {
    let responseBody: unknown;
    try { responseBody = await response.json(); } catch { responseBody = undefined; }
    throw new ApiError(`Request failed with status ${response.status}`, {
      status: response.status, isNetworkError: false, body: responseBody,
    });
  }
  return response;
}

export const http = { request, stream };
