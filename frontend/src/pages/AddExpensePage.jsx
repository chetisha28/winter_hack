import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Utensils, Users, Calculator, ArrowRight, Check } from 'lucide-react';
import { membersList } from '../data/mockData';

export default function AddExpensePage() {
  const navigate = useNavigate();
  const [title, setTitle] = useState('Dinner at Restaurant');
  const [amount, setAmount] = useState('1200');
  const [paidBy, setPaidBy] = useState(membersList[0].id);
  const [splitType, setSplitType] = useState('equal');
  const [selectedMembers, setSelectedMembers] = useState([
    membersList[0].id,
    membersList[1].id,
    membersList[2].id,
  ]);
  const [saved, setSaved] = useState(false);

  const toggleMember = (id) => {
    setSelectedMembers((prev) =>
      prev.includes(id) ? prev.filter((m) => m !== id) : [...prev, id]
    );
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    setSaved(true);
    setTimeout(() => {
      navigate('/dashboard');
    }, 800);
  };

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
          {amount && selectedMembers.length > 0 && (
            <div className="w-full bg-white/90 dark:bg-[#081510]/80 rounded-2xl p-3.5 border border-emerald-100 dark:border-emerald-500/20 text-left">
              <p className="text-[11px] text-slate-500">Per person (Equal)</p>
              <p className="text-lg font-extrabold text-[#059669]">
                ₹{Math.round(Number(amount || 0) / selectedMembers.length)}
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
              {membersList.map((m) => (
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
              {membersList.slice(0, 3).map((m) => {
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
                      src={m.avatar}
                      alt={m.name}
                      className="w-5 h-5 rounded-full object-cover"
                    />
                    {m.name}
                  </button>
                );
              })}
            </div>
          </div>

          <button
            type="submit"
            className="w-full py-3 rounded-xl bg-[#059669] hover:bg-[#047857] text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-md shadow-emerald-600/20 transition"
          >
            {saved ? (
              <>
                <Check className="w-4 h-4" />
                Expense Added!
              </>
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
