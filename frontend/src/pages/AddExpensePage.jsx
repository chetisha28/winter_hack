import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Utensils, Users, Calculator, ArrowRight, Check } from 'lucide-react';
import { api, avatarFor } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function AddExpensePage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { user } = useAuth();

  const [groups, setGroups] = useState([]);
  const [groupId, setGroupId] = useState(searchParams.get('groupId') || '');
  const [title, setTitle] = useState('');
  const [amount, setAmount] = useState('');
  const [paidBy, setPaidBy] = useState('');
  const [splitType, setSplitType] = useState('equal');
  const [selectedMembers, setSelectedMembers] = useState([]);
  const [customShares, setCustomShares] = useState({});
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    api
      .get('/groups')
      .then((data) => {
        if (!active) return;
        const list = data || [];
        setGroups(list);
        if (list.length > 0) {
          const requestedId = searchParams.get('groupId');
          const initialGroup =
            list.find((g) => String(g.id) === String(requestedId)) || list[0];
          setGroupId(String(initialGroup.id));
        }
      })
      .catch((err) => {
        if (active) setError(err.message || 'Failed to load groups');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [searchParams]);

  const activeGroup = groups.find((g) => String(g.id) === String(groupId));
  const members = activeGroup?.members || [];

  useEffect(() => {
    if (!activeGroup) return;
    const memberIds = activeGroup.members.map((m) => m.id);
    setSelectedMembers(memberIds);
    const defaultPayer =
      memberIds.find((id) => id === user?.id) || memberIds[0] || '';
    setPaidBy(String(defaultPayer));
    setCustomShares({});
  }, [groupId, activeGroup?.id, user?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const toggleMember = (id) => {
    setSelectedMembers((prev) =>
      prev.includes(id) ? prev.filter((m) => m !== id) : [...prev, id]
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    const amountPaise = Math.round(Number(amount || 0) * 100);
    if (!groupId) {
      setError('Please select a group.');
      return;
    }
    if (amountPaise <= 0) {
      setError('Amount must be greater than zero.');
      return;
    }
    if (selectedMembers.length === 0) {
      setError('Select at least one member to split with.');
      return;
    }

    const payload = {
      title: title.trim(),
      amount_paise: amountPaise,
      paid_by_id: Number(paidBy),
      category: 'general',
      split_type: splitType,
    };

    if (splitType === 'equal') {
      payload.participant_ids = selectedMembers;
    } else {
      const splits = selectedMembers.map((uid) => ({
        user_id: uid,
        share_paise: Math.round(Number(customShares[uid] || 0) * 100),
      }));
      const totalCustom = splits.reduce((acc, s) => acc + s.share_paise, 0);
      if (totalCustom !== amountPaise) {
        setError('Custom shares must add up to the total expense amount.');
        return;
      }
      payload.splits = splits;
    }

    setSubmitting(true);
    try {
      await api.post(`/groups/${groupId}/expenses`, payload);
      setSaved(true);
      setTimeout(() => {
        navigate(`/groups/${groupId}`);
      }, 700);
    } catch (err) {
      setError(err.message || 'Failed to add expense');
    } finally {
      setSubmitting(false);
    }
  };

  if (!loading && groups.length === 0) {
    return (
      <div className="max-w-xl mx-auto bg-white rounded-3xl border border-slate-200/80 p-8 text-center space-y-3">
        <h1 className="text-xl font-bold text-slate-900">Create a group first</h1>
        <p className="text-sm text-slate-500">
          Expenses belong to a group. Create a group before adding your first expense.
        </p>
        <Link
          to="/groups"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#059669] text-white text-sm font-semibold"
        >
          Go to Groups
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto">
      <div className="bg-white rounded-3xl border border-slate-200/80 shadow-sm overflow-hidden grid md:grid-cols-5">
        {/* Left Illustration Panel */}
        <div className="md:col-span-2 bg-gradient-to-br from-[#E8F8F0] to-[#D1FAE5]/60 dark:from-[#0B221A] dark:to-[#113327] p-8 flex flex-col items-center justify-center text-center space-y-5">
          <div className="w-28 h-28 rounded-3xl bg-white shadow-md flex items-center justify-center text-[#059669]">
            <Calculator className="w-14 h-14" />
          </div>
          <div className="space-y-1.5">
            <h2 className="text-lg font-bold text-slate-900">Smart Split</h2>
            <p className="text-xs text-slate-600 leading-relaxed">
              Automatically calculate each member&apos;s share and keep everyone&apos;s
              balances up to date.
            </p>
          </div>
          {amount && selectedMembers.length > 0 && splitType === 'equal' && (
            <div className="w-full bg-white/90 dark:bg-[#081510]/80 rounded-2xl p-3.5 border border-emerald-100 dark:border-emerald-500/20 text-left">
              <p className="text-[11px] text-slate-500">Per person (Equal)</p>
              <p className="text-lg font-extrabold text-[#059669]">
                ₹{(Number(amount || 0) / selectedMembers.length).toFixed(2)}
              </p>
            </div>
          )}
        </div>

        {/* Right Form Panel */}
        <form onSubmit={handleSubmit} className="md:col-span-3 p-6 sm:p-8 space-y-5">
          <div>
            <h1 className="text-xl font-bold text-slate-900">Add an Expense</h1>
            <p className="text-xs text-slate-500 mt-0.5">
              Split it with your group members
            </p>
          </div>

          {error && (
            <div className="rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700">
              {error}
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Group
            </label>
            <select
              value={groupId}
              onChange={(e) => setGroupId(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
              required
            >
              {groups.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Expense Title
            </label>
            <div className="relative">
              <Utensils className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Dinner at Restaurant"
                className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Amount
            </label>
            <div className="relative">
              <span className="text-slate-500 font-semibold text-sm absolute left-3.5 top-2.5">
                ₹
              </span>
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="1200"
                className="w-full pl-9 pr-4 py-2.5 rounded-xl border border-slate-200 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Paid By
            </label>
            <select
              value={paidBy}
              onChange={(e) => setPaidBy(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
            >
              {members.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">
              Split Type
            </label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setSplitType('equal')}
                className={`p-3 rounded-xl border text-left transition ${
                  splitType === 'equal'
                    ? 'border-[#059669] bg-[#E8F8F0] text-[#059669]'
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center gap-2 font-semibold text-xs">
                  <Users className="w-4 h-4" />
                  Equal Split
                </div>
                <p className="text-[11px] opacity-80 mt-0.5">Divide equally</p>
              </button>

              <button
                type="button"
                onClick={() => setSplitType('custom')}
                className={`p-3 rounded-xl border text-left transition ${
                  splitType === 'custom'
                    ? 'border-[#059669] bg-[#E8F8F0] text-[#059669]'
                    : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center gap-2 font-semibold text-xs">
                  <Calculator className="w-4 h-4" />
                  Custom Split
                </div>
                <p className="text-[11px] opacity-80 mt-0.5">Set individual shares</p>
              </button>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-2">
              Split Among
            </label>
            <div className="flex flex-wrap gap-2">
              {members.map((m) => {
                const active = selectedMembers.includes(m.id);
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => toggleMember(m.id)}
                    className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border transition ${
                      active
                        ? 'bg-[#E8F8F0] border-emerald-300 text-[#059669]'
                        : 'bg-slate-50 border-slate-200 text-slate-500'
                    }`}
                  >
                    <img
                      src={avatarFor(m.name, m.avatar_url)}
                      alt={m.name}
                      className="w-5 h-5 rounded-full object-cover"
                    />
                    {m.name}
                  </button>
                );
              })}
            </div>
          </div>

          {splitType === 'custom' && selectedMembers.length > 0 && (
            <div className="space-y-2 rounded-xl bg-slate-50 p-3 border border-slate-200/80">
              <p className="text-xs font-semibold text-slate-700">
                Individual Shares (₹)
              </p>
              {members
                .filter((m) => selectedMembers.includes(m.id))
                .map((m) => (
                  <div key={m.id} className="flex items-center justify-between gap-3">
                    <span className="text-xs text-slate-700">{m.name}</span>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      value={customShares[m.id] ?? ''}
                      onChange={(e) =>
                        setCustomShares((prev) => ({
                          ...prev,
                          [m.id]: e.target.value,
                        }))
                      }
                      placeholder="0.00"
                      className="w-28 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white text-xs text-right"
                      required
                    />
                  </div>
                ))}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 rounded-xl bg-[#059669] hover:bg-[#047857] disabled:opacity-60 text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-md shadow-emerald-600/20 transition"
          >
            {saved ? (
              <>
                <Check className="w-4 h-4" />
                Expense Added!
              </>
            ) : submitting ? (
              'Saving...'
            ) : (
              <>
                Add Expense
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
