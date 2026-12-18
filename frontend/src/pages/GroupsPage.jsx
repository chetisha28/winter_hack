import { useEffect, useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import { Plus, ArrowRight, Users, X } from 'lucide-react';
import { api, avatarFor, formatINR } from '../api/client';

const DEFAULT_GROUP_COVER =
  'https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?w=800&auto=format&fit=crop&q=80';

export default function GroupsPage() {
  const { searchQuery = '' } = useOutletContext() || {};
  const [groups, setGroups] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [newGroupName, setNewGroupName] = useState('');
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .get('/groups')
      .then((data) => {
        if (active) setGroups(data || []);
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
  }, []);

  const filtered = groups.filter((g) =>
    g.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleCreateGroup = async (e) => {
    e.preventDefault();
    if (!newGroupName.trim()) return;
    setError('');
    setCreating(true);
    try {
      const created = await api.post('/groups', { name: newGroupName.trim() });
      setGroups((prev) => [created, ...prev]);
      setNewGroupName('');
      setShowModal(false);
    } catch (err) {
      setError(err.message || 'Failed to create group');
    } finally {
      setCreating(false);
    }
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

      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {!loading && filtered.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200/80 p-8 text-center text-sm text-slate-500">
          No groups found. Click &quot;New Group&quot; to get started.
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {filtered.map((group) => {
            const isPositive = group.my_balance_paise >= 0;
            return (
              <Link
                key={group.id}
                to={`/groups/${group.id}`}
                className="group bg-white rounded-2xl border border-slate-200/80 overflow-hidden shadow-xs hover:shadow-md hover:border-emerald-200 transition-all"
              >
                <div className="h-36 overflow-hidden">
                  <img
                    src={group.cover_image || DEFAULT_GROUP_COVER}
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
                      {group.members_count} members · {group.expenses_count} expenses
                    </p>
                  </div>

                  <p
                    className={`text-xs font-semibold ${
                      isPositive ? 'text-[#059669]' : 'text-rose-600'
                    }`}
                  >
                    {isPositive
                      ? `You're owed ₹${formatINR(group.my_balance_paise)}`
                      : `You owe ₹${formatINR(Math.abs(group.my_balance_paise))}`}
                  </p>

                  <div className="flex items-center justify-between pt-1">
                    <div className="flex -space-x-2">
                      {group.members.slice(0, 4).map((m) => (
                        <img
                          key={m.id}
                          src={avatarFor(m.name, m.avatar_url)}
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
      )}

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
                  disabled={creating}
                  className="px-4 py-2 rounded-xl bg-[#059669] hover:bg-[#047857] disabled:opacity-60 text-white text-sm font-semibold"
                >
                  {creating ? 'Creating...' : 'Create Group'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
