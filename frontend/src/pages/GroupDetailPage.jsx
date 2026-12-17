import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  UserPlus,
  Plus,
  Receipt,
  TrendingUp,
  Utensils,
  Car,
} from 'lucide-react';
import { groupsData } from '../data/mockData';

export default function GroupDetailPage() {
  const { groupId } = useParams();
  const [activeTab, setActiveTab] = useState('overview');

  const group =
    groupsData.find((g) => g.id === groupId) || groupsData[0];

  return (
    <div className="space-y-6">
      <Link
        to="/groups"
        className="inline-flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-slate-900 transition"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Groups
      </Link>

      {/* Cover Banner */}
      <div className="relative rounded-3xl overflow-hidden h-44 sm:h-52 shadow-sm">
        <img
          src={group.coverImage}
          alt={group.name}
          className="w-full h-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-slate-950/80 via-slate-900/35 to-transparent" />

        <div className="absolute inset-x-0 bottom-0 p-5 sm:p-6 flex flex-wrap items-end justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <img
              src={group.members[0]?.avatar}
              alt={group.name}
              className="w-12 h-12 rounded-2xl object-cover border-2 border-white shadow-md"
            />
            <div className="text-white">
              <h1 className="text-xl sm:text-2xl font-bold">{group.name}</h1>
              <p className="text-xs text-slate-200">
                {group.membersCount} members · {group.expensesCount} expenses
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/95 hover:bg-white text-slate-800 text-xs font-semibold shadow-sm transition"
            >
              <UserPlus className="w-3.5 h-3.5" />
              Invite Members
            </button>
            <Link
              to="/add-expense"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-xs font-semibold shadow-sm transition"
            >
              <Plus className="w-3.5 h-3.5" />
              Add Expense
            </Link>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-6 border-b border-slate-200">
        {['overview', 'expenses', 'members'].map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`pb-3 text-sm font-semibold capitalize border-b-2 transition ${
              activeTab === tab
                ? 'border-[#059669] text-[#059669]'
                : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {activeTab === 'overview' && (
        <div className="grid lg:grid-cols-3 gap-5">
          {/* Left Stats */}
          <div className="space-y-4">
            <div className="rounded-2xl bg-[#E8F8F0] border border-emerald-100 p-5 flex items-center gap-4">
              <div className="w-11 h-11 rounded-xl bg-white text-[#059669] flex items-center justify-center shadow-xs">
                <Receipt className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs font-medium text-slate-600">Total Expenses</p>
                <p className="text-2xl font-extrabold text-slate-900">
                  ₹{group.totalExpenses.toLocaleString('en-IN')}
                </p>
              </div>
            </div>

            <div className="rounded-2xl bg-[#E8F8F0] border border-emerald-100 p-5 flex items-center gap-4">
              <div className="w-11 h-11 rounded-xl bg-white text-[#059669] flex items-center justify-center shadow-xs">
                <TrendingUp className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs font-medium text-slate-600">Your Balance</p>
                <p className="text-2xl font-extrabold text-[#059669]">
                  {group.balance >= 0
                    ? `+₹${group.balance}`
                    : `-₹${Math.abs(group.balance)}`}
                </p>
              </div>
            </div>
          </div>

          {/* Recent Activities */}
          <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/80 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900">
                Recent Activities
              </h2>
              <button
                type="button"
                onClick={() => setActiveTab('expenses')}
                className="text-xs font-semibold text-[#059669] hover:underline"
              >
                See all →
              </button>
            </div>

            <div className="divide-y divide-slate-100">
              {group.activities.map((item) => (
                <div
                  key={item.id}
                  className="py-3.5 flex items-center justify-between gap-4"
                >
                  <div className="flex items-center gap-3.5">
                    <div className="w-10 h-10 rounded-xl bg-slate-100 text-slate-600 flex items-center justify-center">
                      {item.category === 'transport' ? (
                        <Car className="w-4 h-4" />
                      ) : (
                        <Utensils className="w-4 h-4" />
                      )}
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-slate-900">
                        {item.title}
                      </p>
                      <p className="text-xs text-slate-500">
                        ₹{item.amount.toLocaleString('en-IN')} · by {item.paidBy}
                      </p>
                    </div>
                  </div>
                  <span className="text-xs text-slate-400">{item.time}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'expenses' && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 divide-y divide-slate-100">
          {group.activities.map((item) => (
            <div
              key={item.id}
              className="py-3.5 flex items-center justify-between"
            >
              <div>
                <p className="text-sm font-semibold text-slate-900">{item.title}</p>
                <p className="text-xs text-slate-500">Paid by {item.paidBy}</p>
              </div>
              <div className="text-right">
                <p className="text-sm font-bold text-slate-900">
                  ₹{item.amount.toLocaleString('en-IN')}
                </p>
                <p className="text-xs text-slate-400">{item.time}</p>
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'members' && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 grid sm:grid-cols-2 gap-4">
          {group.members.map((m) => (
            <div
              key={m.id}
              className="flex items-center gap-3 p-3 rounded-xl border border-slate-100"
            >
              <img
                src={m.avatar}
                alt={m.name}
                className="w-10 h-10 rounded-full object-cover"
              />
              <div>
                <p className="text-sm font-semibold text-slate-900">{m.fullName}</p>
                <p className="text-xs text-slate-500">{m.email}</p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
