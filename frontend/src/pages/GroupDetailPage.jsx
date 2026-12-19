import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  UserPlus,
  UserMinus,
  LogOut,
  Plus,
  Receipt,
  TrendingUp,
  Utensils,
  Car,
  X,
  ShieldCheck,
} from 'lucide-react';
import { api, avatarFor, formatINR, timeAgo } from '../api/client';
import { useAuth } from '../context/AuthContext';

const DEFAULT_GROUP_COVER =
  'https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&auto=format&fit=crop&q=80';

export default function GroupDetailPage() {
  const { groupId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');
  const [group, setGroup] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionError, setActionError] = useState('');
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteError, setInviteError] = useState('');
  const [inviting, setInviting] = useState(false);
  const [showLeaveModal, setShowLeaveModal] = useState(false);
  const [leaveError, setLeaveError] = useState('');
  const [leaving, setLeaving] = useState(false);
  const [removingId, setRemovingId] = useState(null);

  const loadGroup = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.get(`/groups/${groupId}`);
      setGroup(data);
    } catch (err) {
      setError(err.message || 'Failed to load group details');
    } finally {
      setLoading(false);
    }
  }, [groupId]);

  useEffect(() => {
    loadGroup();
  }, [loadGroup]);

  const handleInvite = async (e) => {
    e.preventDefault();
    setInviteError('');
    setInviting(true);
    try {
      await api.post(`/groups/${groupId}/members`, { email: inviteEmail.trim() });
      setInviteEmail('');
      setShowInviteModal(false);
      await loadGroup();
    } catch (err) {
      setInviteError(err.message || 'Failed to add member');
    } finally {
      setInviting(false);
    }
  };

  const handleLeaveGroup = async () => {
    setLeaveError('');
    setActionError('');
    setLeaving(true);
    try {
      await api.post(`/groups/${groupId}/leave`, {});
      setShowLeaveModal(false);
      navigate('/groups');
    } catch (err) {
      const msg = err.message || 'Please clear your dues first before leaving the group.';
      setLeaveError(msg);
      setActionError(msg);
    } finally {
      setLeaving(false);
    }
  };

  const handleRemoveMember = async (member) => {
    setActionError('');
    setRemovingId(member.id);
    try {
      await api.delete(`/groups/${groupId}/members/${member.id}`);
      await loadGroup();
    } catch (err) {
      setActionError(err.message || 'Failed to remove member from group');
    } finally {
      setRemovingId(null);
    }
  };

  if (loading) {
    return <p className="text-sm text-slate-500">Loading group details...</p>;
  }

  if (error || !group) {
    return (
      <div className="space-y-4">
        <Link
          to="/groups"
          className="inline-flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-slate-900 transition"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Groups
        </Link>
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
          {error || 'Group not found'}
        </div>
      </div>
    );
  }

  const expenses = group.expenses || [];
  const members = group.members || [];
  const isAdmin = group.is_admin || group.created_by_id === user?.id;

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
          src={group.cover_image || DEFAULT_GROUP_COVER}
          alt={group.name}
          className="w-full h-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-slate-950/80 via-slate-900/35 to-transparent" />

        <div className="absolute inset-x-0 bottom-0 p-5 sm:p-6 flex flex-wrap items-end justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <img
              src={avatarFor(members[0]?.name || group.name, members[0]?.avatar_url)}
              alt={group.name}
              className="w-12 h-12 rounded-2xl object-cover border-2 border-white shadow-md"
            />
            <div className="text-white">
              <h1 className="text-xl sm:text-2xl font-bold">{group.name}</h1>
              <p className="text-xs text-slate-200">
                {group.members_count} members · {group.expenses_count} expenses
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => {
                setLeaveError('');
                setShowLeaveModal(true);
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-rose-500/90 hover:bg-rose-600 text-white text-xs font-semibold shadow-sm transition"
            >
              <LogOut className="w-3.5 h-3.5" />
              Leave Group
            </button>
            <button
              type="button"
              onClick={() => {
                setInviteError('');
                setShowInviteModal(true);
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/95 hover:bg-white text-slate-800 text-xs font-semibold shadow-sm transition"
            >
              <UserPlus className="w-3.5 h-3.5" />
              Invite Members
            </button>
            <Link
              to={`/add-expense?groupId=${group.id}`}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-xs font-semibold shadow-sm transition"
            >
              <Plus className="w-3.5 h-3.5" />
              Add Expense
            </Link>
          </div>
        </div>
      </div>

      {actionError && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700 flex flex-wrap items-center justify-between gap-2">
          <span>{actionError}</span>
          <Link
            to="/settlements"
            className="font-semibold underline hover:text-rose-900"
          >
            Go to Settlements →
          </Link>
        </div>
      )}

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
                  ₹{formatINR(group.total_expenses_paise)}
                </p>
              </div>
            </div>

            <div className="rounded-2xl bg-[#E8F8F0] border border-emerald-100 p-5 flex items-center gap-4">
              <div className="w-11 h-11 rounded-xl bg-white text-[#059669] flex items-center justify-center shadow-xs">
                <TrendingUp className="w-5 h-5" />
              </div>
              <div>
                <p className="text-xs font-medium text-slate-600">Your Balance</p>
                <p
                  className={`text-2xl font-extrabold ${
                    group.my_balance_paise >= 0 ? 'text-[#059669]' : 'text-rose-600'
                  }`}
                >
                  {group.my_balance_paise >= 0
                    ? `+₹${formatINR(group.my_balance_paise)}`
                    : `-₹${formatINR(Math.abs(group.my_balance_paise))}`}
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
              {expenses.length === 0 ? (
                <p className="py-4 text-xs text-slate-500">No expenses added yet.</p>
              ) : (
                expenses.map((item) => (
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
                          ₹{formatINR(item.amount_paise)} · by {item.paid_by_name}
                        </p>
                      </div>
                    </div>
                    <span className="text-xs text-slate-400">
                      {timeAgo(item.created_at)}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'expenses' && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 divide-y divide-slate-100">
          {expenses.length === 0 ? (
            <p className="py-4 text-xs text-slate-500">No expenses added yet.</p>
          ) : (
            expenses.map((item) => (
              <div
                key={item.id}
                className="py-3.5 flex items-center justify-between"
              >
                <div>
                  <p className="text-sm font-semibold text-slate-900">{item.title}</p>
                  <p className="text-xs text-slate-500">
                    Paid by {item.paid_by_name} · {item.split_type} split
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-sm font-bold text-slate-900">
                    ₹{formatINR(item.amount_paise)}
                  </p>
                  <p className="text-xs text-slate-400">{timeAgo(item.created_at)}</p>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {activeTab === 'members' && (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-5 grid sm:grid-cols-2 gap-4">
          {members.map((m) => {
            const memberIsAdmin = m.id === group.created_by_id;
            const canRemove = isAdmin && m.id !== user?.id;
            return (
              <div
                key={m.id}
                className="flex items-center justify-between gap-3 p-3 rounded-xl border border-slate-100"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <img
                    src={avatarFor(m.name, m.avatar_url)}
                    alt={m.name}
                    className="w-10 h-10 rounded-full object-cover shrink-0"
                  />
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-semibold text-slate-900 truncate">
                        {m.name}
                      </p>
                      {memberIsAdmin && (
                        <span className="inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-[#059669]">
                          <ShieldCheck className="w-3 h-3" />
                          Admin
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-500 truncate">{m.email}</p>
                  </div>
                </div>

                {canRemove && (
                  <button
                    type="button"
                    disabled={removingId === m.id}
                    onClick={() => handleRemoveMember(m)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-rose-50 hover:bg-rose-100 disabled:opacity-60 text-rose-600 text-xs font-semibold shrink-0 transition"
                    title={`Remove ${m.name} from group`}
                  >
                    <UserMinus className="w-3.5 h-3.5" />
                    {removingId === m.id ? 'Removing...' : 'Remove'}
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Invite Member Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
                  <UserPlus className="w-5 h-5" />
                </div>
                <h2 className="text-lg font-bold text-slate-900">Add Group Member</h2>
              </div>
              <button
                type="button"
                onClick={() => setShowInviteModal(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {inviteError && (
              <div className="rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700">
                {inviteError}
              </div>
            )}

            <form onSubmit={handleInvite} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1.5">
                  Member Email (must be registered)
                </label>
                <input
                  type="email"
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  placeholder="friend@example.com"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                  required
                />
              </div>

              <div className="flex justify-end gap-2.5">
                <button
                  type="button"
                  onClick={() => setShowInviteModal(false)}
                  className="px-4 py-2 rounded-xl text-sm font-medium text-slate-600 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={inviting}
                  className="px-4 py-2 rounded-xl bg-[#059669] hover:bg-[#047857] disabled:opacity-60 text-white text-sm font-semibold"
                >
                  {inviting ? 'Adding...' : 'Add Member'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Leave Group Confirmation Modal */}
      {showLeaveModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-xl bg-rose-50 text-rose-600 flex items-center justify-center">
                  <LogOut className="w-5 h-5" />
                </div>
                <h2 className="text-lg font-bold text-slate-900">Leave Group</h2>
              </div>
              <button
                type="button"
                onClick={() => setShowLeaveModal(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-sm text-slate-600">
              Are you sure you want to leave <span className="font-semibold text-slate-900">{group.name}</span>?
              You can only leave once all your dues in this group are cleared.
            </p>

            {leaveError && (
              <div className="rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700 space-y-1">
                <p>{leaveError}</p>
                <Link
                  to="/settlements"
                  className="inline-block font-semibold underline hover:text-rose-900"
                >
                  Clear dues on Settlements →
                </Link>
              </div>
            )}

            <div className="flex justify-end gap-2.5">
              <button
                type="button"
                onClick={() => setShowLeaveModal(false)}
                className="px-4 py-2 rounded-xl text-sm font-medium text-slate-600 hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={leaving}
                onClick={handleLeaveGroup}
                className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 disabled:opacity-60 text-white text-sm font-semibold"
              >
                {leaving ? 'Checking dues...' : 'Leave Group'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
