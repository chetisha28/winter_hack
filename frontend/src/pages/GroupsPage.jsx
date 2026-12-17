import { useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import { Plus, ArrowRight, Users, X } from 'lucide-react';
import { groupsData } from '../data/mockData';

export default function GroupsPage() {
  const { searchQuery = '' } = useOutletContext() || {};
  const [groups, setGroups] = useState(groupsData);
  const [showModal, setShowModal] = useState(false);
  const [newGroupName, setNewGroupName] = useState('');

  const filtered = groups.filter((g) =>
    g.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleCreateGroup = (e) => {
    e.preventDefault();
    if (!newGroupName.trim()) return;
    const created = {
      ...groupsData[0],
      id: newGroupName.toLowerCase().replace(/\s+/g, '-') + '-' + Date.now(),
      name: newGroupName.trim(),
      membersCount: 1,
      expensesCount: 0,
      totalExpenses: 0,
      balance: 0,
      activities: [],
    };
    setGroups([created, ...groups]);
    setNewGroupName('');
    setShowModal(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Groups</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Manage all your shared expense groups
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowModal(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-sm font-semibold shadow-sm shadow-emerald-600/20 transition"
        >
          <Plus className="w-4 h-4" />
          New Group
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        {filtered.map((group) => {
          const isPositive = group.balance >= 0;
          return (
            <Link
              key={group.id}
              to={`/groups/${group.id}`}
              className="group bg-white rounded-2xl border border-slate-200/80 overflow-hidden shadow-xs hover:shadow-md hover:border-emerald-200 transition-all"
            >
              <div className="h-36 overflow-hidden">
                <img
                  src={group.coverImage}
                  alt={group.name}
                  className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                />
              </div>
              <div className="p-4 space-y-3">
                <div>
                  <h3 className="font-bold text-slate-900 text-base">
                    {group.name}
                  </h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {group.membersCount} members · {group.expensesCount} expenses
                  </p>
                </div>

                <p
                  className={`text-xs font-semibold ${
                    isPositive ? 'text-[#059669]' : 'text-rose-600'
                  }`}
                >
                  {isPositive
                    ? `You're owed ₹${group.balance}`
                    : `You owe ₹${Math.abs(group.balance)}`}
                </p>

                <div className="flex items-center justify-between pt-1">
                  <div className="flex -space-x-2">
                    {group.members.map((m) => (
                      <img
                        key={m.id}
                        src={m.avatar}
                        alt={m.name}
                        className="w-7 h-7 rounded-full object-cover border-2 border-white"
                      />
                    ))}
                  </div>
                  <ArrowRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600 transition" />
                </div>
              </div>
            </Link>
          );
        })}
      </div>

      {/* Create Group Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
                  <Users className="w-5 h-5" />
                </div>
                <h2 className="text-lg font-bold text-slate-900">Create New Group</h2>
              </div>
              <button
                type="button"
                onClick={() => setShowModal(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateGroup} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1.5">
                  Group Name
                </label>
                <input
                  type="text"
                  value={newGroupName}
                  onChange={(e) => setNewGroupName(e.target.value)}
                  placeholder="e.g. Manali Trip"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500"
                  required
                />
              </div>

              <div className="flex justify-end gap-2.5">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 rounded-xl text-sm font-medium text-slate-600 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl bg-[#059669] hover:bg-[#047857] text-white text-sm font-semibold"
                >
                  Create Group
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
