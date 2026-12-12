import { useEffect, useState, type FormEvent } from 'react';
import { BrandMark, IconEye, IconEyeOff } from '../../components/Icons';
import { ApiError, api } from '../../services/api';
import type { DemoAccountHint, TokenResponse } from '../../types/api';

interface LoginViewProps {
  onLoginSuccess: (tokenRes: TokenResponse) => void;
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const SPECIAL_RE = /[!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?~`]/;

export function LoginView({ onLoginSuccess }: LoginViewProps) {
  const [mode, setMode] = useState<'signup' | 'signin'>('signup');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Local dev demo accounts state
  const [demoAccounts, setDemoAccounts] = useState<DemoAccountHint[]>([]);
  const [activePinEmail, setActivePinEmail] = useState<string | null>(null);
  const [pinInput, setPinInput] = useState('');
  const [pinError, setPinError] = useState<string | null>(null);
  const [revealedPasswords, setRevealedPasswords] = useState<Record<string, string>>({});
  const [visibleDemoEmails, setVisibleDemoEmails] = useState<Record<string, boolean>>({});

  useEffect(() => {
    const allowDemoFetch = import.meta.env.DEV || import.meta.env.VITE_ENABLE_DEMO_HINTS === 'true';
    if (!allowDemoFetch) {
      return;
    }
    api
      .getDemoAccounts()
      .then(setDemoAccounts)
      .catch(() => setDemoAccounts([]));
  }, []);

  const emailValid = EMAIL_RE.test(email.trim());
  const passwordChecks = {
    length: password.length >= 8,
    upper: /[A-Z]/.test(password),
    lower: /[a-z]/.test(password),
    digit: /\d/.test(password),
    special: SPECIAL_RE.test(password),
  };
  const passwordValid = Object.values(passwordChecks).every(Boolean);

  function switchMode(nextMode: 'signup' | 'signin') {
    setMode(nextMode);
    setError(null);
    setShowPassword(false);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (mode === 'signup') {
      if (fullName.trim().length < 2) {
        setError('Full name must be at least 2 characters.');
        return;
      }
      if (!emailValid) {
        setError('Enter a valid email address (for example, name@company.com).');
        return;
      }
      if (!passwordValid) {
        setError('Password does not meet all security constraints below.');
        return;
      }
      setLoading(true);
      try {
        const res = await api.signup(fullName.trim(), email.trim(), password);
        onLoginSuccess(res);
      } catch (err) {
        setError(err instanceof ApiError ? err.message : 'Unable to create account.');
      } finally {
        setLoading(false);
      }
      return;
    }

    if (!emailValid || !password) {
      setError('Enter a valid email address and password.');
      return;
    }
    setLoading(true);
    try {
      const res = await api.login(email.trim(), password);
      onLoginSuccess(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to reach the authentication service.');
    } finally {
      setLoading(false);
    }
  }

  function handleDemoEyeClick(accEmail: string) {
    setPinError(null);
    if (revealedPasswords[accEmail]) {
      setVisibleDemoEmails((prev) => ({ ...prev, [accEmail]: !prev[accEmail] }));
      return;
    }
    setActivePinEmail((prev) => (prev === accEmail ? null : accEmail));
    setPinInput('');
  }

  async function handlePinVerify(accEmail: string) {
    setPinError(null);
    if (!pinInput.trim()) {
      setPinError('Enter PIN to reveal password.');
      return;
    }
    try {
      const res = await api.revealDemoPassword(accEmail, pinInput.trim());
      setRevealedPasswords((prev) => ({ ...prev, [accEmail]: res.password }));
      setVisibleDemoEmails((prev) => ({ ...prev, [accEmail]: true }));
      setActivePinEmail(null);
      setPinInput('');
    } catch (err) {
      setPinError(err instanceof ApiError ? err.message : 'Incorrect PIN.');
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card auth-glass-card">
        <div className="auth-brand">
          <BrandMark size={30} />
          <div>
            <div className="auth-brand-title">NEXAURA</div>
            <div className="auth-brand-sub">Enterprise IT Support Copilot</div>
          </div>
        </div>

        <h1 className="auth-heading">
          {mode === 'signup' ? 'Create your account' : 'Sign in to your workspace'}
        </h1>

        {error && (
          <div className="alert alert-danger" role="alert">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate>
          {mode === 'signup' && (
            <div className="field-group">
              <label className="field-label" htmlFor="auth-name">
                Full name
              </label>
              <input
                id="auth-name"
                type="text"
                className="text-input auth-glass-input"
                placeholder="Alex Rivera"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                autoComplete="name"
                required
              />
            </div>
          )}

          <div className="field-group">
            <label className="field-label" htmlFor="login-email">
              Work email
            </label>
            <input
              id="login-email"
              type="email"
              className="text-input auth-glass-input"
              placeholder="name@northstar.example"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              required
            />
            {mode === 'signup' && email.length > 0 && !emailValid && (
              <span className="auth-constraint bad">Must be a valid email format (name@domain.ext)</span>
            )}
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="login-password">
              Password
            </label>
            <div className="password-input-wrap">
              <input
                id="login-password"
                type={showPassword ? 'text' : 'password'}
                className="text-input auth-glass-input"
                placeholder={mode === 'signup' ? 'Create a strong password' : 'Enter password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete={mode === 'signup' ? 'new-password' : 'current-password'}
                required
              />
              <button
                type="button"
                className="eye-toggle-btn"
                onClick={() => setShowPassword((v) => !v)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <IconEyeOff size={16} /> : <IconEye size={16} />}
              </button>
            </div>
          </div>

          {mode === 'signup' && (
            <div className="password-constraints" aria-label="Password constraints">
              <span className={`auth-constraint ${passwordChecks.length ? 'ok' : ''}`}>8+ chars</span>
              <span className={`auth-constraint ${passwordChecks.upper ? 'ok' : ''}`}>Uppercase</span>
              <span className={`auth-constraint ${passwordChecks.lower ? 'ok' : ''}`}>Lowercase</span>
              <span className={`auth-constraint ${passwordChecks.digit ? 'ok' : ''}`}>Number</span>
              <span className={`auth-constraint ${passwordChecks.special ? 'ok' : ''}`}>Special char</span>
            </div>
          )}

          <button type="submit" className="btn btn-navy auth-submit-btn" disabled={loading}>
            {loading
              ? mode === 'signup'
                ? 'Creating account...'
                : 'Signing in...'
              : mode === 'signup'
                ? 'Sign up'
                : 'Sign in'}
          </button>
        </form>

        <div className="auth-switch-row">
          {mode === 'signup' ? (
            <span>
              Already have an account?{' '}
              <button type="button" className="auth-link-btn" onClick={() => switchMode('signin')}>
                Sign in
              </button>
            </span>
          ) : (
            <span>
              Need an account?{' '}
              <button type="button" className="auth-link-btn" onClick={() => switchMode('signup')}>
                Sign up
              </button>
            </span>
          )}
        </div>

        {mode === 'signin' && demoAccounts.length > 0 && (
          <div className="demo-hints-box">
            <div className="demo-hints-title">Local development demo accounts</div>
            {pinError && <div className="alert alert-danger" style={{ padding: '6px 9px', fontSize: 12 }}>{pinError}</div>}
            <div className="demo-chip-list">
              {demoAccounts.map((acc) => {
                const revealed = revealedPasswords[acc.email];
                const isVisible = !!visibleDemoEmails[acc.email];
                const pinOpen = activePinEmail === acc.email;
                return (
                  <div key={acc.email} className="demo-account-row">
                    <div className="demo-account-top">
                      <button
                        type="button"
                        className="demo-account-fill"
                        onClick={() => {
                          setEmail(acc.email);
                          if (revealed) {
                            setPassword(revealed);
                          }
                          setError(null);
                        }}
                      >
                        <div className="demo-account-name">
                          <strong>{acc.full_name}</strong>
                          <span className="badge">{acc.role.replace('_', ' ')}</span>
                        </div>
                        <div className="demo-account-email">{acc.email}</div>
                      </button>
                      <button
                        type="button"
                        className="eye-toggle-btn demo-eye-btn"
                        onClick={() => handleDemoEyeClick(acc.email)}
                        aria-label={`Reveal password for ${acc.email}`}
                        title={revealed ? (isVisible ? 'Hide password' : 'Show password') : 'Unlock demo password with PIN'}
                      >
                        {revealed && isVisible ? <IconEyeOff size={15} /> : <IconEye size={15} />}
                      </button>
                    </div>

                    {revealed && (
                      <div className="demo-pass-row">
                        <span className="tabular demo-pass-value">
                          {isVisible ? revealed : '••••••••••••••'}
                        </span>
                        <button
                          type="button"
                          className="auth-link-btn"
                          style={{ fontSize: 11.5 }}
                          onClick={() => {
                            setEmail(acc.email);
                            setPassword(revealed);
                          }}
                        >
                          Use credentials
                        </button>
                      </div>
                    )}

                    {pinOpen && !revealed && (
                      <div className="demo-pin-row">
                        <input
                          type="password"
                          inputMode="numeric"
                          maxLength={8}
                          className="text-input auth-glass-input demo-pin-input"
                          placeholder="Enter PIN (4 digits)"
                          aria-label={`PIN for ${acc.email}`}
                          value={pinInput}
                          onChange={(e) => setPinInput(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') {
                              e.preventDefault();
                              void handlePinVerify(acc.email);
                            }
                          }}
                        />
                        <button
                          type="button"
                          className="btn btn-navy btn-sm"
                          onClick={() => void handlePinVerify(acc.email)}
                        >
                          Unlock
                        </button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
