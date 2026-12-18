import { useEffect, useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  PlusCircle,
  ArrowLeftRight,
  User,
  LogOut,
  Search,
  Bell,
  Sun,
  Moon,
  ChevronLeft,
} from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import { api, avatarFor, formatINR, timeAgo } from '../api/client';
import Logo from './Logo';

const navItems = [
  { to: '/dashboard', label: 'Dashboard', mobileLabel: 'Home', icon: LayoutDashboard },
  { to: '/groups', label: 'My Groups', mobileLabel: 'Groups', icon: Users },
  { to: '/add-expense', label: 'Add Expense', mobileLabel: 'Add', icon: PlusCircle },
  { to: '/settlements', label: 'Settlements', mobileLabel: 'Settlements', icon: ArrowLeftRight },
  { to: '/profile', label: 'Profile', mobileLabel: 'Profile', icon: User },
];

export default function AppLayout() {
  const { darkMode, setDarkMode } = useTheme();
  const { user, logout } = useAuth();
  const [searchQuery, setSearchQuery] = useState('');
  const [showNotifications, setShowNotifications] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const navigate = useNavigate();

  useEffect(() => {
    let active = true;
    api
      .get('/dashboard')
      .then((data) => {
        if (!active) return;
        const items = (data?.recent_activities || []).slice(0, 4).map((act) => ({
          id: String(act.id),
          title: `${act.paid_by_name} added "${act.title}" (₹${formatINR(act.amount_paise)})`,
          subtitle: `${act.group_name} · ${timeAgo(act.created_at)}`,
          unread: true,
        }));
        setNotifications(items);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const unreadCount = notifications.filter((n) => n.unread).length;
  const markAllRead = () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, unread: false })));
  };

  const firstName = (user?.name || 'User').split(' ')[0];
  const avatarSrc = avatarFor(user?.name, user?.avatar_url);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#F5F2EB] via-[#F3EFE8] to-[#ECE7DD] dark:bg-none dark:bg-[#06100C] text-slate-900 dark:text-slate-100 flex transition-colors duration-200">
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex flex-col w-64 bg-[#EDE8DF] dark:bg-[#0A1A14] border-r border-[#DFD8CA] dark:border-emerald-900/40 fixed inset-y-0 left-0 z-30 transition-colors">
        <div className="h-16 px-5 flex items-center justify-between border-b border-[#DFD8CA] dark:border-emerald-900/40">
          <NavLink to="/dashboard">
            <Logo dark={darkMode} />
          </NavLink>
          <button
            type="button"
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition"
            title="Collapse sidebar"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-5 space-y-1.5">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-[#E6F7F0] dark:bg-emerald-500/15 text-[#059669] dark:text-emerald-300 font-semibold shadow-xs'
                    : 'text-slate-600 dark:text-emerald-100/70 hover:bg-slate-50 dark:hover:bg-emerald-900/30 hover:text-slate-900 dark:hover:text-white'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-slate-100 space-y-3">
          {/* Theme toggle pill */}
          <div className="flex items-center gap-1 bg-slate-100 dark:bg-[#081510] p-1 rounded-xl w-fit border border-transparent dark:border-emerald-900/50">
            <button
              type="button"
              onClick={() => setDarkMode(false)}
              className={`p-1.5 rounded-lg transition ${
                !darkMode ? 'bg-white text-amber-500 shadow-xs' : 'text-slate-400 hover:text-emerald-200'
              }`}
              title="Light mode"
            >
              <Sun className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={() => setDarkMode(true)}
              className={`p-1.5 rounded-lg transition ${
                darkMode ? 'bg-emerald-500/20 text-emerald-300 shadow-xs' : 'text-slate-400'
              }`}
              title="Dark mode"
            >
              <Moon className="w-4 h-4" />
            </button>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium text-slate-600 dark:text-emerald-100/70 hover:bg-rose-50 dark:hover:bg-rose-500/10 hover:text-rose-600 dark:hover:text-rose-400 transition"
          >
            <LogOut className="w-4 h-4" />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 md:pl-64 flex flex-col min-h-screen pb-20 md:pb-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-20 h-16 bg-[#F5F2EB]/85 dark:bg-[#06100C]/85 backdrop-blur-md border-b border-[#E6E1D6] dark:border-emerald-900/40 px-4 sm:px-8 flex items-center justify-between gap-4 transition-colors">
          <div className="md:hidden">
            <Logo size="sm" dark={darkMode} />
          </div>

          <div className="hidden sm:flex items-center flex-1 max-w-md relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search groups..."
              className="w-full pl-10 pr-14 py-2 bg-white dark:bg-[#0F261E] border border-slate-200/80 dark:border-emerald-800/40 rounded-xl text-sm text-slate-700 dark:text-emerald-50 placeholder:text-slate-400 dark:placeholder:text-emerald-200/40 focus:outline-none focus:ring-2 focus:ring-emerald-500/20 focus:border-emerald-500 transition"
            />
            <kbd className="hidden lg:inline-flex items-center gap-0.5 px-1.5 py-0.5 text-[10px] font-semibold text-slate-400 dark:text-emerald-200/50 bg-slate-100 dark:bg-emerald-950/60 border border-slate-200 dark:border-emerald-800/50 rounded-md absolute right-2.5">
              ⌘K
            </kbd>
          </div>

          <div className="flex items-center gap-3 ml-auto relative">
            <button
              type="button"
              onClick={() => setShowNotifications(!showNotifications)}
              className="relative p-2 rounded-xl bg-white dark:bg-[#0F261E] border border-slate-200/80 dark:border-emerald-800/40 text-slate-600 dark:text-emerald-200 hover:text-slate-900 dark:hover:text-white hover:bg-slate-50 dark:hover:bg-emerald-900/40 transition"
              title="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-emerald-500 ring-2 ring-white dark:ring-[#0F261E]" />
              )}
            </button>

            {showNotifications && (
              <div className="absolute right-0 top-12 w-80 bg-white dark:bg-[#0E231B] rounded-2xl border border-slate-200/80 dark:border-emerald-800/40 shadow-xl p-4 z-50 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-slate-900 dark:text-white">
                    Notifications
                  </span>
                  {unreadCount > 0 && (
                    <button
                      type="button"
                      onClick={markAllRead}
                      className="text-xs font-semibold text-[#059669] dark:text-emerald-400 hover:underline"
                    >
                      Mark all read
                    </button>
                  )}
                </div>

                <div className="divide-y divide-slate-100 dark:divide-emerald-900/40">
                  {notifications.length === 0 ? (
                    <p className="py-3 text-xs text-slate-400">No recent activity yet.</p>
                  ) : (
                    notifications.map((n) => (
                      <div key={n.id} className="py-2.5 flex items-start gap-2.5">
                        <span
                          className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${
                            n.unread ? 'bg-emerald-500' : 'bg-transparent'
                          }`}
                        />
                        <div>
                          <p className="text-xs font-semibold text-slate-800 dark:text-emerald-50">
                            {n.title}
                          </p>
                          <p className="text-[11px] text-slate-400 mt-0.5">
                            {n.subtitle}
                          </p>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}

            <button
              type="button"
              onClick={() => navigate('/profile')}
              className="flex items-center gap-2.5 p-1 pr-2 rounded-full bg-white dark:bg-[#0F261E] border border-slate-200/80 dark:border-emerald-800/40 hover:border-emerald-300 dark:hover:border-emerald-500/50 transition"
            >
              <img
                src={avatarSrc}
                alt={user?.name || 'User'}
                className="w-8 h-8 rounded-full object-cover"
              />
              <span className="hidden lg:inline text-sm font-medium text-slate-700 dark:text-emerald-50">
                {firstName}
              </span>
            </button>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 sm:p-8 max-w-6xl w-full mx-auto">
          <Outlet context={{ searchQuery }} />
        </main>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 bg-white border-t border-slate-200 z-30 px-2 py-1.5 flex items-center justify-around">
        {navItems.map(({ to, mobileLabel, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex flex-col items-center gap-1 px-3 py-1.5 rounded-xl text-[11px] font-medium transition ${
                isActive ? 'text-[#059669] font-semibold' : 'text-slate-500'
              }`
            }
          >
            <Icon className="w-5 h-5" />
            <span>{mobileLabel}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
