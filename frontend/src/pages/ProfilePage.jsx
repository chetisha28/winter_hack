import { useEffect, useRef, useState } from 'react';
import { User, Mail, Lock, Trash2, Check, Camera, ShieldCheck } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import { avatarFor } from '../api/client';

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const [name, setName] = useState(user?.name || '');
  const [email, setEmail] = useState(user?.email || '');
  const [avatarUrl, setAvatarUrl] = useState(avatarFor(user?.name, user?.avatar_url));
  const [emailNotifications, setEmailNotifications] = useState(true);
  const { darkMode, setDarkMode } = useTheme();
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (user) {
      setName(user.name);
      setEmail(user.email);
      setAvatarUrl(avatarFor(user.name, user.avatar_url));
    }
  }, [user]);

  const handlePhotoChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setAvatarUrl(URL.createObjectURL(file));

    try {
      const raw = (import.meta.env.API_URL || '/api/v1').replace(/\/+$/, '');
      const base = raw.endsWith('/api/v1') ? raw : `${raw}/api/v1`;
      const token = localStorage.getItem('splitmate_token');
      const formData = new FormData();
      formData.append('file', file);
      const res = await fetch(`${base}/auth/me/avatar`, {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
      });
      if (res.ok) {
        const data = await res.json();
        if (data?.avatar_url) {
          setAvatarUrl(data.avatar_url);
        }
      }
    } catch {
      // keep preview
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    try {
      await updateProfile({ name });
      setSaved(true);
      setTimeout(() => setSaved(false), 1800);
    } catch (err) {
      setError(err.message || 'Failed to update profile');
    }
  };

  return (
    <form onSubmit={handleSave} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            My Profile
          </h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Manage your account details &amp; preferences
          </p>
        </div>

        <button
          type="submit"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-sm font-semibold shadow-sm shadow-emerald-600/20 transition"
        >
          {saved ? (
            <>
              <Check className="w-4 h-4" />
              Saved!
            </>
          ) : (
            'Save Changes'
          )}
        </button>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Account Details Card */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/80 overflow-hidden shadow-2xs">
          {/* Subtle Emerald Banner */}
          <div className="h-24 bg-gradient-to-r from-[#06281E] via-[#0B3B2D] to-[#10B981]/80 relative" />

          <div className="px-6 pb-6">
            {/* Avatar overlapping banner */}
            <div className="flex flex-wrap items-end justify-between gap-4 -mt-12 mb-6 relative z-10">
              <div className="flex items-end gap-4">
                <div className="relative">
                  <img
                    src={avatarUrl}
                    alt={name}
                    className="w-24 h-24 rounded-2xl object-cover border-4 border-white dark:border-[#0E231B] shadow-md"
                  />
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handlePhotoChange}
                    className="hidden"
                  />
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className="absolute -bottom-1.5 -right-1.5 w-7 h-7 rounded-lg bg-[#059669] text-white flex items-center justify-center shadow-sm hover:bg-[#047857] transition"
                    title="Change photo"
                  >
                    <Camera className="w-3.5 h-3.5" />
                  </button>
                </div>
                <div className="pt-14">
                  <h2 className="text-lg font-bold text-slate-900">{name}</h2>
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#059669] bg-emerald-50 dark:bg-emerald-500/15 px-2 py-0.5 rounded-full">
                    <ShieldCheck className="w-3 h-3" />
                    Verified Account
                  </span>
                </div>
              </div>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Full Name
                </label>
                <div className="relative">
                  <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-50/70 border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="email"
                    value={email}
                    readOnly
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-100/80 border border-slate-200 text-sm text-slate-500 cursor-not-allowed"
                  />
                </div>
              </div>

              <div className="sm:col-span-2 pt-2 border-t border-slate-100">
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Change Password
                </label>
                <div className="relative max-w-md">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="password"
                    defaultValue="••••••••••"
                    disabled
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl bg-slate-100/80 border border-slate-200 text-sm text-slate-400 cursor-not-allowed"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Preferences Card */}
        <div className="bg-white rounded-2xl border border-slate-200/80 p-6 flex flex-col justify-between space-y-6 shadow-2xs">
          <div className="space-y-4">
            <h2 className="text-base font-bold text-slate-900">Preferences</h2>

            <div className="flex items-center justify-between gap-3 py-2">
              <div>
                <p className="text-sm font-medium text-slate-700">
                  Email Notifications
                </p>
                <p className="text-xs text-slate-400">
                  Expense &amp; settlement alerts
                </p>
              </div>
              <button
                type="button"
                onClick={() => setEmailNotifications(!emailNotifications)}
                className={`w-11 h-6 rounded-full transition-colors p-0.5 shrink-0 ${
                  emailNotifications ? 'bg-[#059669]' : 'bg-slate-200'
                }`}
              >
                <span
                  className={`block w-5 h-5 rounded-full bg-white shadow-xs transition-transform ${
                    emailNotifications ? 'translate-x-5' : 'translate-x-0'
                  }`}
                />
              </button>
            </div>

            <div className="flex items-center justify-between gap-3 py-2 border-t border-slate-100">
              <div>
                <p className="text-sm font-medium text-slate-700">
                  Dark Mode
                </p>
                <p className="text-xs text-slate-400">
                  Switch light / dark theme
                </p>
              </div>
              <button
                type="button"
                onClick={() => setDarkMode(!darkMode)}
                className={`w-11 h-6 rounded-full transition-colors p-0.5 shrink-0 ${
                  darkMode ? 'bg-[#059669]' : 'bg-slate-200'
                }`}
              >
                <span
                  className={`block w-5 h-5 rounded-full bg-white shadow-xs transition-transform ${
                    darkMode ? 'translate-x-5' : 'translate-x-0'
                  }`}
                />
              </button>
            </div>
          </div>

          <div className="pt-4 border-t border-slate-100 space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Danger Zone
            </p>
            <button
              type="button"
              onClick={async () => {
                if (
                  !window.confirm(
                    'Are you sure you want to delete your account? You will be removed from all groups, but your past transactions will be preserved.'
                  )
                ) {
                  return;
                }
                const raw = (import.meta.env.API_URL || '/api/v1').replace(/\/+$/, '');
                const base = raw.endsWith('/api/v1') ? raw : `${raw}/api/v1`;
                const token = localStorage.getItem('splitmate_token');
                const res = await fetch(`${base}/auth/me`, {
                  method: 'DELETE',
                  headers: token ? { Authorization: `Bearer ${token}` } : {},
                });
                if (res.ok) {
                  localStorage.removeItem('splitmate_token');
                  window.location.href = '/login';
                }
              }}
              className="w-full py-2.5 px-4 rounded-xl bg-rose-50 hover:bg-rose-100 dark:bg-rose-500/10 dark:hover:bg-rose-500/20 text-rose-600 dark:text-rose-400 text-xs font-semibold flex items-center justify-center gap-2 transition"
            >
              <Trash2 className="w-4 h-4" />
              Delete Account
            </button>
          </div>
        </div>
      </div>
    </form>
  );
}
