import { describe, expect, it, vi } from 'vitest';

describe('API base URL resolution', () => {
  it('uses relative /api paths when VITE_API_BASE_URL is unset', async () => {
    vi.stubEnv('VITE_API_BASE_URL', '');
    vi.resetModules();
    const { buildApiUrl } = await import('./api');
    expect(buildApiUrl('/api/health')).toBe('/api/health');
    expect(buildApiUrl('api/auth/login')).toBe('/api/auth/login');
    vi.unstubAllEnvs();
  });

  it('prepends VITE_API_BASE_URL and normalizes trailing slashes', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://nexaura-backend.onrender.com/');
    vi.resetModules();
    const { buildApiUrl } = await import('./api');
    expect(buildApiUrl('/api/auth/me')).toBe('https://nexaura-backend.onrender.com/api/auth/me');
    vi.unstubAllEnvs();
  });

  it('avoids duplicating /api if VITE_API_BASE_URL already ends with /api', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://nexaura-backend.onrender.com/api/');
    vi.resetModules();
    const { buildApiUrl } = await import('./api');
    expect(buildApiUrl('/api/tickets')).toBe('https://nexaura-backend.onrender.com/api/tickets');
    vi.unstubAllEnvs();
  });
});
