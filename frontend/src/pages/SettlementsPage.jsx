import { useCallback, useEffect, useState } from 'react';
import { TrendingUp, TrendingDown, Clock, CheckCircle2, ArrowRight } from 'lucide-react';
import { api, avatarFor, formatINR } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function SettlementsPage() {
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [busyKey, setBusyKey] = useState('');

  const loadSettlements = useCallback(async () => {
    setError('');
    try {
      const data = await api.get('/settlements');
      setOverview(data);
    } catch (err) {
      setError(err.message || 'Failed to load settlements');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSettlements();
  }, [loadSettlements]);

  const handleReportPay = async (item) => {
    const key = `pay-${item.group_id}-${item.from_user_id}-${item.to_user_id}`;
    setBusyKey(key);
    setError('');
    try {
      await api.post(`/groups/${item.group_id}/settlements`, {
        to_user_id: item.to_user_id,
        amount_paise: item.amount_paise,
      });
      await loadSettlements();
    } catch (err) {
      setError(err.message || 'Failed to report payment');
    } finally {
      setBusyKey('');
    }
  };

  const handleConfirm = async (settlementId) => {
    setBusyKey(`confirm-${settlementId}`);
    setError('');
    try {
      await api.post(`/settlements/${settlementId}/confirm`, {});
      await loadSettlements();
    } catch (err) {
      setError(err.message || 'Failed to confirm settlement');
    } finally {
      setBusyKey('');
    }
  };

  const youAreOwedPaise = overview?.you_are_owed_paise || 0;
  const youOwePaise = overview?.you_owe_paise || 0;
  const pendingCount = overview?.pending_count || 0;
  const suggestions = overview?.suggested_transfers || [];
  const settlements = overview?.settlements || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settlements</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Settle outstanding balances with minimal transfers
        </p>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* 3 Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl bg-[#E8F8F0] border border-emerald-100 dark:border-emerald-500/20 p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-white text-[#059669] flex items-center justify-center">
            <TrendingUp className="w-5 h-5" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-600">You&apos;re Owed</p>
            <p className="text-xl font-extrabold text-slate-900">
              {loading ? '—' : `₹${formatINR(youAreOwedPaise)}`}
            </p>
          </div>
        </div>

        <div className="rounded-2xl bg-[#FFF1F2] border border-rose-100 dark:border-rose-500/20 p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-white text-rose-600 flex items-center justify-center">
            <TrendingDown className="w-5 h-5" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-600">You Owe</p>
            <p className="text-xl font-extrabold text-slate-900">
              {loading ? '—' : `₹${formatINR(youOwePaise)}`}
            </p>
          </div>
        </div>

        <div className="rounded-2xl bg-[#F3E8FF] border border-purple-100 dark:border-purple-500/20 p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-white text-purple-600 flex items-center justify-center">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-600">Pending</p>
            <p className="text-xl font-extrabold text-slate-900">
              {loading ? '—' : pendingCount}
            </p>
          </div>
        </div>
      </div>

      {/* Suggested Transfers + All Settled Card */}
      <div className="grid lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 space-y-5">
          <div className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-4">
            <h2 className="text-base font-bold text-slate-900">
              Suggested Transfers
            </h2>

            <div className="space-y-3">
              {suggestions.length === 0 ? (
                <p className="text-xs text-slate-500">
                  No outstanding transfers needed right now.
                </p>
              ) : (
                suggestions.map((item, idx) => {
                  const key = `pay-${item.group_id}-${item.from_user_id}-${item.to_user_id}`;
                  const canPay = item.from_user_id === user?.id;
                  return (
                    <div
                      key={`${key}-${idx}`}
                      className="p-4 rounded-2xl border border-slate-100 bg-slate-50/50 flex flex-wrap items-center justify-between gap-4"
                    >
                      <div className="flex items-center gap-3">
                        <img
                          src={avatarFor(item.from_user_name, item.from_user_avatar)}
                          alt={item.from_user_name}
                          className="w-10 h-10 rounded-full object-cover"
                        />
                        <div>
                          <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                            <span>{item.from_user_name}</span>
                            <ArrowRight className="w-4 h-4 text-slate-400" />
                            <span>{item.to_user_name}</span>
                          </div>
                          <p className="text-[11px] text-slate-400">{item.group_name}</p>
                        </div>
                      </div>

                      <div className="flex items-center gap-4 ml-auto">
                        <span className="text-base font-extrabold text-slate-900">
                          ₹{formatINR(item.amount_paise)}
                        </span>
                        {canPay && (
                          <button
                            type="button"
                            disabled={busyKey === key}
                            onClick={() => handleReportPay(item)}
                            className="px-4 py-1.5 rounded-xl bg-[#059669] hover:bg-[#047857] disabled:opacity-60 text-white text-xs font-semibold transition"
                          >
                            {busyKey === key ? 'Sending...' : 'Pay'}
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {settlements.length > 0 && (
            <div className="bg-white rounded-2xl border border-slate-200/80 p-5 space-y-4">
              <h2 className="text-base font-bold text-slate-900">
                Payment History &amp; Confirmations
              </h2>
              <div className="space-y-3">
                {settlements.map((s) => {
                  const isReceiver = s.to_user_id === user?.id;
                  return (
                    <div
                      key={s.id}
                      className="p-4 rounded-2xl border border-slate-100 bg-slate-50/50 flex flex-wrap items-center justify-between gap-4"
                    >
                      <div className="flex items-center gap-3">
                        <img
                          src={avatarFor(s.from_user_name, s.from_user_avatar)}
                          alt={s.from_user_name}
                          className="w-10 h-10 rounded-full object-cover"
                        />
                        <div>
                          <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                            <span>{s.from_user_name}</span>
                            <ArrowRight className="w-4 h-4 text-slate-400" />
                            <span>{s.to_user_name}</span>
                          </div>
                          <p className="text-[11px] text-slate-400">{s.group_name}</p>
                        </div>
                      </div>

                      <div className="flex items-center gap-4 ml-auto">
                        <span className="text-base font-extrabold text-slate-900">
                          ₹{formatINR(s.amount_paise)}
                        </span>
                        {s.status === 'confirmed' ? (
                          <span className="px-3.5 py-1.5 rounded-xl bg-emerald-50 text-[#059669] text-xs font-semibold">
                            Paid ✓
                          </span>
                        ) : isReceiver ? (
                          <button
                            type="button"
                            disabled={busyKey === `confirm-${s.id}`}
                            onClick={() => handleConfirm(s.id)}
                            className="px-4 py-1.5 rounded-xl bg-[#059669] hover:bg-[#047857] disabled:opacity-60 text-white text-xs font-semibold transition"
                          >
                            {busyKey === `confirm-${s.id}` ? 'Confirming...' : 'Confirm'}
                          </button>
                        ) : (
                          <span className="px-3.5 py-1.5 rounded-xl bg-amber-50 text-amber-700 text-xs font-semibold">
                            Awaiting confirmation
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* Right Celebration Card */}
        <div className="bg-white rounded-2xl border border-slate-200/80 p-6 flex flex-col items-center justify-center text-center space-y-3 h-fit">
          <div className="w-16 h-16 rounded-full bg-[#E8F8F0] text-[#059669] flex items-center justify-center">
            <CheckCircle2 className="w-8 h-8" />
          </div>
          <h3 className="text-base font-bold text-slate-900">
            All settled? Nice! 🎉
          </h3>
          <p className="text-xs text-slate-500 max-w-[200px]">
            Keep the good vibes going!
          </p>
        </div>
      </div>
    </div>
  );
}
