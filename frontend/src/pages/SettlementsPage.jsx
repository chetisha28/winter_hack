import { useState } from 'react';
import { TrendingUp, TrendingDown, Clock, CheckCircle2, ArrowRight } from 'lucide-react';
import { settlementsData } from '../data/mockData';

export default function SettlementsPage() {
  const [transfers, setTransfers] = useState(settlementsData);

  const handlePay = (id) => {
    setTransfers((prev) =>
      prev.map((t) => (t.id === id ? { ...t, status: 'paid' } : t))
    );
  };

  const pendingCount = transfers.filter((t) => t.status === 'pending').length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settlements</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Settle outstanding balances with minimal transfers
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
            <p className="text-xl font-extrabold text-slate-900">₹500</p>
          </div>
        </div>

        <div className="rounded-2xl bg-[#FFF1F2] border border-rose-100 dark:border-rose-500/20 p-4 flex items-center gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-white text-rose-600 flex items-center justify-center">
            <TrendingDown className="w-5 h-5" />
          </div>
          <div>
            <p className="text-xs font-medium text-slate-600">You Owe</p>
            <p className="text-xl font-extrabold text-slate-900">₹300</p>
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
                className="p-4 rounded-2xl border border-slate-100 bg-slate-50/50 flex flex-wrap items-center justify-between gap-4"
              >
                <div className="flex items-center gap-3">
                  <img
                    src={item.from.avatar}
                    alt={item.from.name}
                    className="w-10 h-10 rounded-full object-cover"
                  />
                  <div className="flex items-center gap-2 text-sm font-semibold text-slate-800">
                    <span>{item.from.name}</span>
                    <ArrowRight className="w-4 h-4 text-slate-400" />
                    <span>{item.to.name}</span>
                  </div>
                </div>

                <div className="flex items-center gap-4 ml-auto">
                  <span className="text-base font-extrabold text-slate-900">
                    ₹{item.amount}
                  </span>
                  {item.status === 'paid' ? (
                    <span className="px-3.5 py-1.5 rounded-xl bg-emerald-50 text-[#059669] text-xs font-semibold">
                      Paid ✓
                    </span>
                  ) : (
                    <button
                      type="button"
                      onClick={() => handlePay(item.id)}
                      className="px-4 py-1.5 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-xs font-semibold transition"
                    >
                      Pay
                    </button>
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
