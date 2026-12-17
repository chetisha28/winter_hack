import { Link, useOutletContext } from 'react-router-dom';
import {
  Users,
  Wallet,
  TrendingUp,
  ArrowRight,
  Plus,
  ArrowLeftRight,
  Utensils,
  Car,
} from 'lucide-react';
import { currentUser, groupsData, settlementsData } from '../data/mockData';

export default function DashboardPage() {
  const { searchQuery = '' } = useOutletContext() || {};

  const filteredGroups = groupsData.filter((g) =>
    g.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const recentActivities = groupsData.flatMap((g) =>
    g.activities.slice(0, 2).map((a) => ({ ...a, groupName: g.name }))
  ).slice(0, 4);

  return (
    <div className="space-y-8">
      {/* Header Row with Quick Actions */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            Good morning, {currentUser.firstName}
          </h1>
          <p className="text-sm text-slate-500 dark:text-emerald-200/60 mt-1">
            Here&apos;s your expense &amp; settlement overview
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Link
            to="/settlements"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white dark:bg-[#0F261E] border border-slate-200/80 dark:border-emerald-800/40 text-slate-700 dark:text-emerald-100 text-xs sm:text-sm font-semibold hover:bg-slate-50 dark:hover:bg-emerald-900/30 transition shadow-2xs"
          >
            <ArrowLeftRight className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
            Settle Up
          </Link>
          <Link
            to="/add-expense"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-xs sm:text-sm font-semibold shadow-sm shadow-emerald-600/20 transition"
          >
            <Plus className="w-4 h-4" />
            Add Expense
          </Link>
        </div>
      </div>

      {/* Refined KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 sm:gap-5">
        <div className="rounded-2xl bg-white dark:bg-[#0F261E] border border-slate-200/80 dark:border-emerald-800/40 p-5 shadow-2xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-emerald-200/60">
              Active Groups
            </span>
            <div className="w-9 h-9 rounded-xl bg-emerald-50 dark:bg-emerald-500/15 text-[#059669] dark:text-emerald-300 flex items-center justify-center">
              <Users className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-baseline justify-between">
            <p className="text-3xl font-extrabold tracking-tight tabular-nums text-slate-900 dark:text-white">
              3
            </p>
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-500/15 text-[#059669] dark:text-emerald-300">
              All active
            </span>
          </div>
        </div>

        <div className="rounded-2xl bg-white dark:bg-[#0F261E] border border-slate-200/80 dark:border-emerald-800/40 p-5 shadow-2xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-emerald-200/60">
              Total Paid
            </span>
            <div className="w-9 h-9 rounded-xl bg-blue-50 dark:bg-blue-500/15 text-blue-600 dark:text-blue-300 flex items-center justify-center">
              <Wallet className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-baseline justify-between">
            <p className="text-3xl font-extrabold tracking-tight tabular-nums text-slate-900 dark:text-white">
              ₹8,450
            </p>
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-blue-50 dark:bg-blue-500/15 text-blue-600 dark:text-blue-300">
              This month
            </span>
          </div>
        </div>

        <div className="rounded-2xl bg-white dark:bg-[#0F261E] border border-slate-200/80 dark:border-emerald-800/40 p-5 shadow-2xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-emerald-200/60">
              Your Balance
            </span>
            <div className="w-9 h-9 rounded-xl bg-emerald-50 dark:bg-emerald-500/15 text-[#059669] dark:text-emerald-300 flex items-center justify-center">
              <TrendingUp className="w-4 h-4" />
            </div>
          </div>
          <div className="flex items-baseline justify-between">
            <p className="text-3xl font-extrabold tracking-tight tabular-nums text-[#059669] dark:text-emerald-400">
              +₹1,250
            </p>
            <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-500/15 text-[#059669] dark:text-emerald-300">
              You&apos;re owed
            </span>
          </div>
        </div>
      </div>

      {/* Main 2-Column Grid: Groups + Recent Activity */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Your Groups (2/3) */}
        <section className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Your Groups
            </h2>
            <Link
              to="/groups"
              className="inline-flex items-center gap-1 text-xs font-semibold text-[#059669] dark:text-emerald-400 hover:underline"
            >
              View all
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            {filteredGroups.map((group) => {
              const isPositive = group.balance >= 0;
              return (
                <Link
                  key={group.id}
                  to={`/groups/${group.id}`}
                  className="group bg-white dark:bg-[#0F261E] rounded-2xl border border-slate-200/80 dark:border-emerald-800/40 overflow-hidden shadow-2xs hover:shadow-md hover:border-emerald-300 dark:hover:border-emerald-500/40 transition-all"
                >
                  <div className="h-28 overflow-hidden relative">
                    <img
                      src={group.coverImage}
                      alt={group.name}
                      className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                    />
                    <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" />
                    <span
                      className={`absolute bottom-2.5 right-2.5 text-[11px] font-semibold px-2.5 py-1 rounded-full backdrop-blur-md ${
                        isPositive
                          ? 'bg-emerald-500/90 text-white'
                          : 'bg-rose-500/90 text-white'
                      }`}
                    >
                      {isPositive
                        ? `+₹${group.balance}`
                        : `-₹${Math.abs(group.balance)}`}
                    </span>
                  </div>

                  <div className="p-4 flex items-center justify-between gap-3">
                    <div>
                      <h3 className="font-bold text-slate-900 dark:text-white text-sm">
                        {group.name}
                      </h3>
                      <p className="text-xs text-slate-500 dark:text-emerald-200/60 mt-0.5">
                        {group.membersCount} members · {group.expensesCount} expenses
                      </p>
                    </div>

                    <div className="flex -space-x-2 shrink-0">
                      {group.members.map((m) => (
                        <img
                          key={m.id}
                          src={m.avatar}
                          alt={m.name}
                          className="w-7 h-7 rounded-full object-cover border-2 border-white dark:border-[#0F261E]"
                        />
                      ))}
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        </section>

        {/* Right Column: Recent Activity + Pending Settlements */}
        <aside className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900 dark:text-white">
              Recent Activity
            </h2>
            <Link
              to="/settlements"
              className="text-xs font-semibold text-[#059669] dark:text-emerald-400 hover:underline"
            >
              {settlementsData.length} pending
            </Link>
          </div>

          <div className="bg-white dark:bg-[#0F261E] rounded-2xl border border-slate-200/80 dark:border-emerald-800/40 p-4 divide-y divide-slate-100 dark:divide-emerald-900/40 shadow-2xs">
            {recentActivities.map((item) => (
              <div
                key={item.id}
                className="py-3 first:pt-0 last:pb-0 flex items-center justify-between gap-3"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-9 h-9 rounded-xl bg-slate-100 dark:bg-emerald-950/60 text-slate-600 dark:text-emerald-300 flex items-center justify-center shrink-0">
                    {item.category === 'transport' ? (
                      <Car className="w-4 h-4" />
                    ) : (
                      <Utensils className="w-4 h-4" />
                    )}
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-slate-900 dark:text-white truncate">
                      {item.title}
                    </p>
                    <p className="text-[11px] text-slate-500 dark:text-emerald-200/60 truncate">
                      {item.groupName} · {item.paidBy}
                    </p>
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-xs font-bold tabular-nums text-slate-900 dark:text-white">
                    ₹{item.amount}
                  </p>
                  <p className="text-[10px] text-slate-400">{item.time}</p>
                </div>
              </div>
            ))}
          </div>
        </aside>
      </div>
    </div>
  );
}
