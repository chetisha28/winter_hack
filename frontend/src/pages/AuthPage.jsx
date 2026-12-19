import { useState } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import { Eye, EyeOff, Mail, Lock, User, KeyRound } from 'lucide-react';
import Logo from '../components/Logo';
import { useAuth } from '../context/AuthContext';

const RAW_API_URL = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/+$/, '');
const API_BASE = RAW_API_URL.endsWith('/api/v1') ? RAW_API_URL : `${RAW_API_URL}/api/v1`;

async function postJson(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.error?.message || data?.detail || `Request failed (${res.status})`);
  }
  return data;
}

export default function AuthPage() {
  const [searchParams] = useSearchParams();
  const [mode, setMode] = useState(
    searchParams.get('mode') === 'signup' ? 'signup' : 'login'
  );
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [email, setEmail] = useState(searchParams.get('email') || '');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [otp, setOtp] = useState('');
  const [otpSent, setOtpSent] = useState(false);
  const inviteToken = searchParams.get('invite') || '';
  const [info, setInfo] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();
  const { user, login, register } = useAuth();

  if (user && !inviteToken) {
    return <Navigate to="/dashboard" replace />;
  }

  const switchMode = (nextMode) => {
    setMode(nextMode);
    setOtpSent(false);
    setOtp('');
    setError('');
    setInfo('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setInfo('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
        navigate('/dashboard');
      } else if (mode === 'login_otp') {
        if (!otpSent) {
          await postJson('/auth/send-otp', { email, purpose: 'login' });
          setOtpSent(true);
          setInfo('OTP sent to your email! Enter it below to log in.');
        } else {
          const res = await postJson('/auth/login-otp', { email, otp });
          if (res?.access_token) {
            localStorage.setItem('splitmate_token', res.access_token);
            window.location.href = '/dashboard';
            return;
          }
        }
      } else if (mode === 'signup') {
        if (!otpSent) {
          await postJson('/auth/send-otp', { email, purpose: 'signup' });
          setOtpSent(true);
          setInfo('OTP sent to your email! Please enter it below.');
        } else {
          await postJson('/auth/verify-otp', { email, otp, purpose: 'signup' });
          if (inviteToken) {
            const regRes = await postJson(
              `/auth/register?invite_token=${encodeURIComponent(inviteToken)}`,
              { name, email, password }
            );
            if (regRes?.access_token) {
              localStorage.setItem('splitmate_token', regRes.access_token);
              window.location.href = '/dashboard';
              return;
            }
          } else {
            await register(name, email, password);
          }
          navigate('/dashboard');
        }
      } else if (mode === 'forgot') {
        if (!otpSent) {
          await postJson('/auth/send-otp', { email, purpose: 'forgot_password' });
          setOtpSent(true);
          setInfo('OTP sent to your email! Enter OTP and your new password.');
        } else {
          await postJson('/auth/reset-password', {
            email,
            otp,
            new_password: password,
          });
          switchMode('login');
          setInfo('Password reset successfully! Please log in.');
        }
      }
    } catch (err) {
      setError(err.message || 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F6F9F8] flex items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-4xl bg-white rounded-3xl shadow-xl shadow-slate-200/70 border border-slate-200/60 overflow-hidden grid md:grid-cols-2">
        {/* Left Dark Emerald Brand Panel */}
        <div className="bg-gradient-to-br from-[#06281E] via-[#0B3B2D] to-[#0E4A38] p-8 sm:p-10 text-white flex flex-col justify-between relative overflow-hidden">
          <div className="absolute -bottom-16 -right-16 w-56 h-56 rounded-full bg-emerald-400/15 blur-2xl" />

          <div className="relative z-10">
            <Link to="/">
              <Logo dark />
            </Link>
            <p className="mt-4 text-emerald-100/80 text-sm font-medium">
              Share. Track. Settle.
            </p>
          </div>

          <div className="relative z-10 my-10 flex flex-col items-center text-center">
            <div className="w-44 h-44 rounded-3xl bg-white/10 backdrop-blur-md border border-white/15 flex items-center justify-center p-4 shadow-inner">
              <div className="text-center space-y-2">
                <div className="flex justify-center -space-x-2">
                  <span className="w-10 h-10 rounded-full bg-emerald-400 text-[#042419] font-bold flex items-center justify-center border-2 border-[#0B3B2D]">
                    G
                  </span>
                  <span className="w-10 h-10 rounded-full bg-teal-300 text-[#042419] font-bold flex items-center justify-center border-2 border-[#0B3B2D]">
                    A
                  </span>
                  <span className="w-10 h-10 rounded-full bg-amber-300 text-[#042419] font-bold flex items-center justify-center border-2 border-[#0B3B2D]">
                    R
                  </span>
                </div>
                <p className="text-xs text-emerald-100/90 font-medium pt-1">
                  Split bills with friends without the awkward math.
                </p>
              </div>
            </div>
          </div>

          <p className="relative z-10 text-xs text-emerald-200/60">
            © 2026 SplitMate. Built for effortless group expenses.
          </p>
        </div>

        {/* Right Form Panel */}
        <div className="p-8 sm:p-10 flex flex-col justify-center">
          <div className="text-center mb-6">
            <h1 className="text-2xl font-bold text-slate-900">
              {mode === 'signup'
                ? 'Create Account'
                : mode === 'forgot'
                ? 'Reset Password'
                : 'Welcome Back!'}
            </h1>
            <p className="text-sm text-slate-500 mt-1">
              {mode === 'signup'
                ? 'Start splitting expenses with your group'
                : mode === 'forgot'
                ? 'Verify your email with OTP to set a new password'
                : 'Log in to continue your journey'}
            </p>
          </div>

          {/* OAuth Buttons */}
          <div className="space-y-2.5">
            <button
              type="button"
              onClick={() => setError('Social sign-in is not configured yet. Please use email and password.')}
              className="w-full py-2.5 px-4 rounded-xl border border-slate-200 hover:bg-slate-50 text-sm font-medium text-slate-700 flex items-center justify-center gap-2.5 transition"
            >
              <span className="font-bold text-base">G</span>
              Continue with Google
            </button>
          </div>

          <div className="relative my-5">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-slate-200" />
            </div>
            <div className="relative flex justify-center text-xs">
              <span className="bg-white px-3 text-slate-400">or</span>
            </div>
          </div>

          {info && (
            <div className="mb-4 rounded-xl bg-emerald-50 border border-emerald-200 px-3.5 py-2.5 text-xs font-medium text-emerald-700">
              {info}
            </div>
          )}

          {error && (
            <div className="mb-4 rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700">
              {error}
            </div>
          )}

          {/* Email / Password Form */}
          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'signup' && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1.5">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Garv Sharma"
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                    required
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                  required
                />
              </div>
            </div>

            {(mode === 'login' || ((mode === 'signup' || mode === 'forgot') && otpSent)) && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1.5">
                  {mode === 'forgot' ? 'New Password' : 'Password'}
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    minLength={mode === 'login' ? 1 : 6}
                    className="w-full pl-10 pr-10 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-2.5 text-slate-400 hover:text-slate-600"
                  >
                    {showPassword ? (
                      <EyeOff className="w-4 h-4" />
                    ) : (
                      <Eye className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
            )}

            {otpSent && (mode === 'signup' || mode === 'forgot' || mode === 'login_otp') && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1.5">
                  6-Digit OTP
                </label>
                <div className="relative">
                  <KeyRound className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    value={otp}
                    onChange={(e) => setOtp(e.target.value)}
                    placeholder="Enter 6-digit OTP"
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm tracking-widest font-semibold focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                    required
                  />
                </div>
              </div>
            )}

            {mode === 'login' && (
              <div className="flex items-center justify-between text-xs">
                <label className="flex items-center gap-2 text-slate-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500"
                  />
                  Remember me
                </label>
                <div className="flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => switchMode('login_otp')}
                    className="text-emerald-600 hover:text-emerald-700 font-medium"
                  >
                    Login with OTP
                  </button>
                  <button
                    type="button"
                    onClick={() => switchMode('forgot')}
                    className="text-emerald-600 hover:text-emerald-700 font-medium"
                  >
                    Forgot password?
                  </button>
                </div>
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 rounded-xl bg-[#059669] hover:bg-[#047857] disabled:opacity-60 text-white font-semibold text-sm shadow-md shadow-emerald-600/20 transition"
            >
              {submitting
                ? 'Please wait...'
                : mode === 'login'
                ? 'Log In'
                : mode === 'login_otp'
                ? otpSent
                  ? 'Verify & Log In'
                  : 'Send Login OTP'
                : mode === 'signup'
                ? otpSent
                  ? 'Verify & Sign Up'
                  : 'Send Verification OTP'
                : otpSent
                ? 'Reset Password'
                : 'Send Reset OTP'}
            </button>
          </form>

          <p className="text-center text-xs text-slate-500 mt-5">
            {mode === 'signup'
              ? 'Already have an account?'
              : mode === 'forgot'
              ? 'Remembered your password?'
              : "Don't have an account?"}{' '}
            <button
              type="button"
              onClick={() =>
                switchMode(mode === 'login' ? 'signup' : 'login')
              }
              className="text-emerald-600 hover:text-emerald-700 font-semibold"
            >
              {mode === 'login' ? 'Sign up' : 'Log in'}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
