import { useEffect, useRef, useState } from 'react';
import {
  TrendingUp,
  TrendingDown,
  Clock,
  CheckCircle2,
  ArrowRight,
  Upload,
  Eye,
  X,
  AlertCircle,
} from 'lucide-react';
import { avatarFor, getToken } from '../api/client';
import { useAuth } from '../context/AuthContext';

const defaultTransfers = [
  {
    id: 's1',
    from: { name: 'Garv Agarwal', avatar: avatarFor('Garv Agarwal') },
    to: { name: 'Garv Sharma', avatar: avatarFor('Garv Sharma') },
    amount: 500,
    status: 'pending',
    screenshotUrl: null,
  },
];

const statusStyles = {
  pending: 'bg-slate-50/70 border-slate-200/80',
  awaiting_confirmation: 'bg-amber-50/70 dark:bg-amber-500/10 border-amber-200 dark:border-amber-500/30',
  proof_requested: 'bg-rose-50/70 dark:bg-rose-500/10 border-rose-200 dark:border-rose-500/30',
  settled: 'bg-emerald-50/70 dark:bg-emerald-500/10 border-emerald-200 dark:border-emerald-500/30',
};

export default function SettlementsPage() {
  const { user } = useAuth();
  const [transfers, setTransfers] = useState([]);

  useEffect(() => {
    let active = true;
    const raw = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/+$/, '');
    const base = raw.endsWith('/api/v1') ? raw : `${raw}/api/v1`;
    const token = getToken();
    fetch(`${base}/settlements`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((res) => {
        if (!active || !res) return;
        const existingKeys = new Set(
          (res.settlements || [])
            .filter((h) => h.status !== 'confirmed')
            .map((h) => `${h.group_id}-${h.from_user_id}-${h.to_user_id}`)
        );
        const seenSettlements = new Set();
        const uniqueSettlements = (res.settlements || []).filter((h) => {
          const k = `${h.group_id}-${h.from_user_id}-${h.to_user_id}-${h.status}`;
          if (seenSettlements.has(k)) return false;
          seenSettlements.add(k);
          return true;
        });
        const items = [
          ...(res.suggested_transfers || [])
            .filter(
              (s) =>
                !existingKeys.has(
                  `${s.group_id}-${s.from_user_id}-${s.to_user_id}`
                )
            )
            .map((s, i) => ({
            id: `sug-${s.group_id}-${s.from_user_id}-${s.to_user_id}-${i}`,
            groupId: s.group_id,
            toUserId: s.to_user_id,
            amountPaise: s.amount_paise,
            settlementId: null,
            groupName: s.group_name,
            from: { name: s.from_user_name, avatar: avatarFor(s.from_user_name, s.from_user_avatar) },
            to: { name: s.to_user_name, avatar: avatarFor(s.to_user_name, s.to_user_avatar) },
            amount: Math.round((s.amount_paise || 0) / 100),
            status: 'pending',
            screenshotUrl: null,
          })),
          ...uniqueSettlements.map((h) => ({
            id: `hist-${h.id}`,
            groupId: h.group_id,
            toUserId: h.to_user_id,
            amountPaise: h.amount_paise,
            settlementId: h.id,
            groupName: h.group_name || 'Group',
            from: { name: h.from_user_name, avatar: avatarFor(h.from_user_name, h.from_user_avatar) },
            to: { name: h.to_user_name, avatar: avatarFor(h.to_user_name, h.to_user_avatar) },
            amount: Math.round((h.amount_paise || 0) / 100),
            status: h.status === 'confirmed' ? 'settled' : 'awaiting_confirmation',
            screenshotUrl: null,
          })),
        ];
        setTransfers(items);

        // Fetch proof state (proof_requested / screenshot_url) for each settlement
        uniqueSettlements.forEach((h) => {
          fetch(`${base}/settlements/${h.id}/proof`, {
            headers: token ? { Authorization: `Bearer ${token}` } : {},
          })
            .then((r) => (r.ok ? r.json() : null))
            .then((proof) => {
              if (!active || !proof) return;
              setTransfers((prev) =>
                prev.map((t) => {
                  if (t.settlementId !== h.id) return t;
                  return {
                    ...t,
                    screenshotUrl: proof.screenshot_url || t.screenshotUrl,
                    status:
                      t.status === 'settled'
                        ? 'settled'
                        : proof.proof_requested
                        ? 'proof_requested'
                        : t.status,
                  };
                })
              );
            })
            .catch(() => {});
        });
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);
  const [previewUrl, setPreviewUrl] = useState(null);
  const fileInputRef = useRef(null);
  const [uploadingId, setUploadingId] = useState(null);

  const updateStatus = async (id, status) => {
    const item = transfers.find((t) => t.id === id);
    const raw = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/+$/, '');
    const base = raw.endsWith('/api/v1') ? raw : `${raw}/api/v1`;
    const token = getToken();
    const headers = {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };

    try {
      if (status === 'awaiting_confirmation' && item?.groupId && item?.toUserId) {
        const res = await fetch(`${base}/groups/${item.groupId}/settlements`, {
          method: 'POST',
          headers,
          body: JSON.stringify({
            to_user_id: item.toUserId,
            amount_paise: item.amountPaise,
          }),
        });
        if (res.ok) {
          const created = await res.json();
          setTransfers((prev) =>
            prev.map((t) =>
              t.id === id ? { ...t, status, settlementId: created.id } : t
            )
          );
          return;
        }
      } else if (status === 'settled' && item?.settlementId) {
        await fetch(`${base}/settlements/${item.settlementId}/confirm`, {
          method: 'POST',
          headers,
        });
      } else if (status === 'proof_requested' && item?.settlementId) {
        await fetch(`${base}/settlements/${item.settlementId}/request-proof`, {
          method: 'POST',
          headers,
        });
      }
    } catch {
      // Fallback to optimistic UI update
    }

    setTransfers((prev) =>
      prev.map((t) => (t.id === id ? { ...t, status } : t))
    );
  };

  const handleUploadClick = (id) => {
    setUploadingId(id);
    fileInputRef.current?.click();
  };

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (file && uploadingId) {
      const item = transfers.find((t) => t.id === uploadingId);
      let finalUrl = URL.createObjectURL(file);

      if (item?.settlementId) {
        try {
          const raw = (import.meta.env.VITE_API_URL || '/api/v1').replace(/\/+$/, '');
          const base = raw.endsWith('/api/v1') ? raw : `${raw}/api/v1`;
          const token = getToken();
          const formData = new FormData();
          formData.append('file', file);
          const res = await fetch(`${base}/settlements/${item.settlementId}/upload-proof`, {
            method: 'POST',
            headers: token ? { Authorization: `Bearer ${token}` } : {},
            body: formData,
          });
          if (res.ok) {
            const data = await res.json();
            if (data?.screenshot_url) {
              finalUrl = data.screenshot_url;
            }
          } else {
            const errData = await res.json().catch(() => ({}));
            alert(errData?.error?.message || errData?.detail || `Upload failed (${res.status})`);
          }
        } catch {
          // fallback to local preview
        }
      }

      setTransfers((prev) =>
        prev.map((t) =>
          t.id === uploadingId
            ? { ...t, screenshotUrl: finalUrl, status: 'awaiting_confirmation' }
            : t
        )
      );
    }
    setUploadingId(null);
    e.target.value = '';
  };

  const currentName = (user?.name || '').toLowerCase().trim();
  const pendingTransfers = transfers.filter((t) => t.status !== 'settled');
  const pendingCount = pendingTransfers.length;
  const youOweAmount = pendingTransfers
    .filter((t) => t.from.name.toLowerCase() === currentName)
    .reduce((sum, t) => sum + t.amount, 0);
  const youAreOwedAmount = pendingTransfers
    .filter((t) => t.to.name.toLowerCase() === currentName)
    .reduce((sum, t) => sum + t.amount, 0);

  return (
    <div className="space-y-6">
      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        onChange={handleFileChange}
        className="hidden"
      />

      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settlements</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Settle outstanding balances with minimal transfers &amp; payment proof
        </p>
      </div>

      {/* 3 Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl bg-[#E8F8F0] border border-emerald-100 dark:border-emerald-500/20 p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-white text-[#059669] flex items-center justify-center">
            <TrendingUp className="w-5 h-5" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-600">You&apos;re Owed</p>
            <p className="text-xl font-extrabold text-slate-900">₹{youAreOwedAmount}</p>
          </div>
        </div>

        <div className="rounded-2xl bg-[#FFF1F2] border border-rose-100 dark:border-rose-500/20 p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-white text-rose-600 flex items-center justify-center">
            <TrendingDown className="w-5 h-5" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-600">You Owe</p>
            <p className="text-xl font-extrabold text-slate-900">₹{youOweAmount}</p>
          </div>
        </div>

        <div className="rounded-2xl bg-[#F3E8FF] border border-purple-100 dark:border-purple-500/20 p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-white text-purple-600 flex items-center justify-center">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-600">Pending</p>
            <p className="text-xl font-extrabold text-slate-900">{pendingCount}</p>
          </div>
        </div>
      </div>

      {/* Suggested Transfers + All Settled Card */}
      <div className="grid lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/80 p-5 space-y-4">
          <h2 className="text-base font-bold text-slate-900">
            Suggested Transfers
          </h2>

          <div className="space-y-3">
            {transfers.map((item) => (
              <div
                key={item.id}
                className={`p-4 rounded-2xl border transition flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
                  statusStyles[item.status] || statusStyles.pending
                }`}
              >
                <div className="flex items-center gap-3">
                  <img
                    src={item.from.avatar}
                    alt={item.from.name}
                    className="w-10 h-10 rounded-full object-cover"
                  />
                  <div>
                    <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                      <span>{item.from.name}</span>
                      <ArrowRight className="w-4 h-4 text-slate-400" />
                      <span>{item.to.name}</span>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      {item.groupName ? `Group: ${item.groupName} · ` : ''}
                      {item.status === 'pending' && 'Pending payment'}
                      {item.status === 'awaiting_confirmation' &&
                        'Marked as paid — awaiting receiver confirmation'}
                      {item.status === 'proof_requested' &&
                        'Receiver requested payment screenshot'}
                      {item.status === 'settled' && 'Confirmed & settled ✓'}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2 sm:ml-auto">
                  <span className="text-base font-extrabold text-slate-900 mr-2">
                    ₹{item.amount}
                  </span>

                  {item.screenshotUrl && (
                    <button
                      type="button"
                      onClick={() => setPreviewUrl(item.screenshotUrl)}
                      className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-white border border-slate-200 text-xs font-semibold text-slate-700 hover:bg-slate-50 transition"
                    >
                      <Eye className="w-3.5 h-3.5" />
                      View SS
                    </button>
                  )}

                  {item.status === 'pending' &&
                    item.from.name.toLowerCase() === currentName && (
                      <button
                        type="button"
                        onClick={() => updateStatus(item.id, 'awaiting_confirmation')}
                        className="px-3.5 py-1.5 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-xs font-semibold transition"
                      >
                        Done (Mark Paid)
                      </button>
                    )}

                  {item.status === 'pending' &&
                    item.from.name.toLowerCase() !== currentName && (
                      <span className="px-3 py-1.5 rounded-xl bg-slate-100 text-slate-600 text-xs font-semibold">
                        Awaiting payment
                      </span>
                    )}

                  {item.status === 'proof_requested' &&
                    item.from.name.toLowerCase() === currentName && (
                      <button
                        type="button"
                        onClick={() => handleUploadClick(item.id)}
                        className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold transition"
                      >
                        <Upload className="w-3.5 h-3.5" />
                        Upload Screenshot
                      </button>
                    )}

                  {item.status === 'proof_requested' &&
                    item.from.name.toLowerCase() !== currentName && (
                      <span className="px-3 py-1.5 rounded-xl bg-rose-100 text-rose-700 text-xs font-semibold">
                        Waiting for screenshot
                      </span>
                    )}

                  {item.status === 'awaiting_confirmation' &&
                    item.to.name.toLowerCase() === currentName && (
                      <>
                        <button
                          type="button"
                          onClick={() => updateStatus(item.id, 'settled')}
                          className="px-3 py-1.5 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-xs font-semibold transition"
                        >
                          Confirm Received
                        </button>
                        <button
                          type="button"
                          onClick={() => updateStatus(item.id, 'proof_requested')}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-amber-100 hover:bg-amber-200 text-amber-800 text-xs font-semibold transition"
                        >
                          <AlertCircle className="w-3.5 h-3.5" />
                          Ask Screenshot
                        </button>
                      </>
                    )}

                  {item.status === 'awaiting_confirmation' &&
                    item.to.name.toLowerCase() !== currentName && (
                      <span className="px-3 py-1.5 rounded-xl bg-amber-100 text-amber-800 text-xs font-semibold">
                        Waiting for confirmation
                      </span>
                    )}

                  {item.status === 'settled' && (
                    <span className="px-3.5 py-1.5 rounded-xl bg-emerald-100 text-[#059669] text-xs font-semibold">
                      Settled ✓
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Celebration Card */}
        <div className="bg-white rounded-2xl border border-slate-200/80 p-6 flex flex-col items-center justify-center text-center space-y-3">
          <div className="w-16 h-16 rounded-full bg-[#E8F8F0] text-[#059669] flex items-center justify-center">
            <CheckCircle2 className="w-8 h-8" />
          </div>
          <h3 className="text-base font-bold text-slate-900">
            {pendingCount === 0 ? 'All settled! 🎉' : 'All settled? Nice! 🎉'}
          </h3>
          <p className="text-xs text-slate-500 max-w-[200px]">
            Keep the good vibes going!
          </p>
        </div>
      </div>

      {/* Screenshot Preview Modal */}
      {previewUrl && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-4 space-y-3 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900">Payment Screenshot</h3>
              <button
                type="button"
                onClick={() => setPreviewUrl(null)}
                className="p-1 rounded-lg text-slate-400 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <img
              src={previewUrl}
              alt="Payment proof"
              className="w-full max-h-96 object-contain rounded-xl border border-slate-200"
            />
          </div>
        </div>
      )}
    </div>
  );
}
