import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Play,
  ShieldCheck,
  Zap,
  Sparkles,
  TrendingUp,
  Users,
  Receipt,
  ArrowLeftRight,
  ChevronDown,
} from 'lucide-react';
import Logo from '../components/Logo';

export default function LandingPage() {
  const [openFaq, setOpenFaq] = useState(0);

  const faqs = [
    {
      q: 'Is SplitMate free to use?',
      a: 'Yes! SplitMate is completely free for creating groups, tracking shared expenses, and settling balances with friends.',
    },
    {
      q: 'Can I split expenses unequally or by custom shares?',
      a: 'Absolutely. You can choose Equal Split to divide bills evenly, or Custom Split to assign exact amounts per person.',
    },
    {
      q: 'How does Smart Settlement minimize transfers?',
      a: 'Instead of everyone paying everyone else, SplitMate calculates net balances and suggests the fewest possible transfers to settle the whole group.',
    },
    {
      q: 'Is my financial data secure?',
      a: 'Yes. Your account and group records are encrypted and never shared with third parties.',
    },
  ];

  return (
    <div className="min-h-screen bg-[#06241B] text-white relative overflow-x-clip flex flex-col">
      {/* Ambient emerald glow */}
      <div className="pointer-events-none absolute -top-40 -right-40 w-[600px] h-[600px] rounded-full bg-emerald-500/15 blur-[130px]" />
      <div className="pointer-events-none absolute bottom-0 left-1/4 w-[450px] h-[450px] rounded-full bg-teal-500/10 blur-[120px]" />

      {/* Navbar */}
      <header className="sticky top-0 z-50 w-full bg-[#06241B]/85 backdrop-blur-md border-b border-white/10">
        <div className="max-w-7xl w-full mx-auto px-6 py-4 flex items-center justify-between">
          <Link to="/">
            <Logo dark />
          </Link>

          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-emerald-100/80">
            <a href="#home" className="text-white border-b-2 border-emerald-400 pb-1">
              Home
            </a>
            <a href="#features" className="hover:text-white transition">
              Features
            </a>
            <a href="#how-it-works" className="hover:text-white transition">
              How it Works
            </a>
            <a href="#faq" className="hover:text-white transition">
              FAQ
            </a>
          </nav>

          <div className="flex items-center gap-3">
            <Link
              to="/login"
              className="px-4 py-2 rounded-full text-sm font-medium text-emerald-100 border border-emerald-500/30 hover:bg-emerald-500/10 transition"
            >
              Login
            </Link>
            <Link
              to="/login?mode=signup"
              className="px-5 py-2 rounded-full text-sm font-semibold bg-[#22C55E] hover:bg-[#16A34A] text-[#042419] shadow-lg shadow-emerald-500/25 transition"
            >
              Get Started
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main
        id="home"
        className="relative z-10 min-h-[calc(100vh-4.5rem)] max-w-7xl w-full mx-auto px-6 py-10 lg:py-16 grid lg:grid-cols-2 gap-12 items-center scroll-mt-24"
      >
        {/* Left Copy */}
        <div className="space-y-6">
          <h1 className="text-4xl sm:text-5xl lg:text-[3.5rem] font-extrabold leading-[1.1] tracking-tight">
            Every expense accounted for.{' '}
            <span className="text-[#34D399] block mt-1">
              Every settlement simplified.
            </span>
          </h1>

          <p className="text-base sm:text-lg text-emerald-100/75 max-w-lg leading-relaxed">
            Manage shared expenses, track balances and settle up with friends
            effortlessly.
          </p>

          <div className="flex flex-wrap items-center gap-4 pt-2">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-full bg-[#34D399] hover:bg-[#10B981] text-[#042419] font-semibold text-sm shadow-xl shadow-emerald-500/25 transition"
            >
              Get Started Free
              <ArrowRight className="w-4 h-4" />
            </Link>

            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2.5 px-5 py-3.5 rounded-full bg-white/5 hover:bg-white/10 border border-white/15 text-sm font-medium text-white transition"
            >
              <span className="w-6 h-6 rounded-full bg-emerald-400/20 flex items-center justify-center">
                <Play className="w-3 h-3 text-emerald-300 fill-emerald-300" />
              </span>
              Watch Demo
            </Link>
          </div>
        </div>

        {/* Right Phone Mockup */}
        <div className="relative flex justify-center items-center py-6">
          {/* Floating member avatars */}
          <img
            src="https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=160&auto=format&fit=crop&q=80"
            alt="Member"
            className="hidden sm:block w-14 h-14 rounded-full object-cover border-2 border-emerald-400 shadow-lg absolute top-6 left-8 lg:left-6 animate-pulse"
          />
          <img
            src="https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=160&auto=format&fit=crop&q=80"
            alt="Member"
            className="hidden sm:block w-14 h-14 rounded-full object-cover border-2 border-emerald-400 shadow-lg absolute top-16 right-4 lg:right-2"
          />
          <img
            src="https://images.unsplash.com/photo-1599566150163-29194dcaad36?w=160&auto=format&fit=crop&q=80"
            alt="Member"
            className="hidden sm:block w-12 h-12 rounded-full object-cover border-2 border-teal-300 shadow-lg absolute bottom-20 left-4"
          />

          {/* Phone Frame */}
          <div className="w-[290px] sm:w-[310px] rounded-[2.5rem] bg-slate-900 p-3 shadow-2xl shadow-black/50 border border-white/15 rotate-[-3deg] hover:rotate-0 transition-transform duration-500">
            <div className="bg-white rounded-[2rem] p-5 text-slate-900 space-y-5">
              {/* Notch */}
              <div className="w-20 h-4 bg-slate-900 rounded-full mx-auto" />

              <div className="text-center space-y-1">
                <p className="text-xs font-medium text-slate-500">Your Balance</p>
                <p className="text-3xl font-extrabold text-[#10B981]">+₹750</p>
              </div>

              {/* Mini Bar Chart */}
              <div className="h-28 flex items-end justify-between gap-2 px-2 pt-4">
                {[35, 50, 42, 68, 82, 95].map((h, i) => (
                  <div
                    key={i}
                    className="flex-1 rounded-t-lg bg-gradient-to-t from-[#10B981] to-[#6EE7B7]"
                    style={{ height: `${h}%` }}
                  />
                ))}
              </div>

              <div className="flex items-center justify-between text-[11px] text-slate-400 px-1">
                <span>Mon</span>
                <span>Tue</span>
                <span>Wed</span>
                <span>Thu</span>
                <span>Fri</span>
                <span>Sat</span>
              </div>

              <Link
                to="/add-expense"
                className="block w-full py-2.5 rounded-xl bg-[#059669] text-white text-center text-xs font-semibold shadow-md shadow-emerald-500/20"
              >
                Add Expense
              </Link>
            </div>
          </div>

          {/* Floating Wallet Card */}
          <div className="hidden sm:flex items-center gap-3 bg-white/10 backdrop-blur-md border border-white/15 rounded-2xl px-4 py-3 absolute bottom-4 right-2 shadow-xl">
            <div className="w-9 h-9 rounded-xl bg-emerald-400/20 flex items-center justify-center text-emerald-300">
              <TrendingUp className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-semibold text-white">Smart Split</p>
              <p className="text-[11px] text-emerald-200/80">2 transfers saved</p>
            </div>
          </div>
        </div>
      </main>

      {/* Bottom Feature Strip */}
      <section className="relative z-10 border-t border-white/10 bg-black/20 backdrop-blur-sm">
        <div className="max-w-7xl mx-auto px-6 py-6 grid sm:grid-cols-3 gap-6">
          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-400/25 flex items-center justify-center text-emerald-300 shrink-0">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-white">100% Secure</p>
              <p className="text-xs text-emerald-100/60">Your data is safe</p>
            </div>
          </div>

          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-400/25 flex items-center justify-center text-emerald-300 shrink-0">
              <Zap className="w-5 h-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-white">Fast & Easy</p>
              <p className="text-xs text-emerald-100/60">In just clicks</p>
            </div>
          </div>

          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-400/25 flex items-center justify-center text-emerald-300 shrink-0">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <p className="text-sm font-semibold text-white">Smart Settlement</p>
              <p className="text-xs text-emerald-100/60">Minimize transfers</p>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="relative z-10 min-h-[calc(100vh-4.5rem)] flex flex-col justify-center max-w-7xl w-full mx-auto px-6 py-16 space-y-12 scroll-mt-24">
        <div className="text-center max-w-2xl mx-auto space-y-3">
          <span className="text-xs font-semibold uppercase tracking-widest text-emerald-400">
            Features
          </span>
          <h2 className="text-3xl sm:text-4xl font-bold">
            Everything you need to split smarter
          </h2>
          <p className="text-sm text-emerald-100/70">
            Built for trips, roommates, and everyday hangouts — no spreadsheets required.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {[
            {
              icon: Users,
              title: 'Group Expense Tracking',
              desc: 'Create dedicated groups for trips, hostels, or friends and keep every bill organized.',
            },
            {
              icon: ArrowLeftRight,
              title: 'Smart Settlement',
              desc: 'Automatically simplifies debts so your group settles up in the fewest transfers.',
            },
            {
              icon: Receipt,
              title: 'Equal & Custom Splits',
              desc: 'Divide bills equally in one tap or set exact custom shares for each member.',
            },
            {
              icon: TrendingUp,
              title: 'Real-Time Balances',
              desc: 'Always know who owes whom with clear, instant balance summaries.',
            },
            {
              icon: Zap,
              title: 'Instant Notifications',
              desc: 'Get notified whenever a new expense is added or a settlement is completed.',
            },
            {
              icon: ShieldCheck,
              title: 'Private & Secure',
              desc: 'Your group data stays protected with secure authentication and encryption.',
            },
          ].map(({ icon: Icon, title, desc }) => (
            <div
              key={title}
              className="rounded-2xl bg-white/5 border border-white/10 p-6 hover:border-emerald-400/40 hover:bg-white/[0.07] transition space-y-3"
            >
              <div className="w-11 h-11 rounded-xl bg-emerald-500/15 border border-emerald-400/25 flex items-center justify-center text-emerald-300">
                <Icon className="w-5 h-5" />
              </div>
              <h3 className="text-base font-bold text-white">{title}</h3>
              <p className="text-sm text-emerald-100/65 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it Works Section */}
      <section id="how-it-works" className="relative z-10 min-h-[calc(100vh-4.5rem)] flex flex-col justify-center border-y border-white/10 bg-black/20 scroll-mt-24">
        <div className="max-w-7xl mx-auto px-6 py-20 space-y-12">
          <div className="text-center max-w-2xl mx-auto space-y-3">
            <span className="text-xs font-semibold uppercase tracking-widest text-emerald-400">
              How it Works
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold">
              Settle up in 3 simple steps
            </h2>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {[
              {
                step: '01',
                title: 'Create a Group',
                desc: 'Start a group for your Goa trip, hostel room, or weekend outing and invite friends.',
              },
              {
                step: '02',
                title: 'Add Shared Expenses',
                desc: 'Log who paid and choose Equal or Custom split — SplitMate does all the math.',
              },
              {
                step: '03',
                title: 'Settle in One Click',
                desc: 'View suggested minimal transfers and mark balances as paid effortlessly.',
              },
            ].map((item) => (
              <div
                key={item.step}
                className="rounded-2xl bg-[#0B3025] border border-emerald-500/20 p-6 space-y-3"
              >
                <span className="inline-block text-xs font-extrabold px-2.5 py-1 rounded-lg bg-emerald-400/15 text-emerald-300">
                  Step {item.step}
                </span>
                <h3 className="text-lg font-bold text-white">{item.title}</h3>
                <p className="text-sm text-emerald-100/70 leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section id="faq" className="relative z-10 min-h-[calc(100vh-4.5rem)] flex flex-col justify-center max-w-3xl w-full mx-auto px-6 py-16 space-y-10 scroll-mt-24">
        <div className="text-center space-y-3">
          <span className="text-xs font-semibold uppercase tracking-widest text-emerald-400">
            FAQ
          </span>
          <h2 className="text-3xl sm:text-4xl font-bold">
            Frequently Asked Questions
          </h2>
        </div>

        <div className="space-y-3">
          {faqs.map((item, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div
                key={item.q}
                className="rounded-2xl bg-white/5 border border-white/10 overflow-hidden"
              >
                <button
                  type="button"
                  onClick={() => setOpenFaq(isOpen ? -1 : idx)}
                  className="w-full px-6 py-4 flex items-center justify-between text-left gap-4"
                >
                  <span className="text-sm sm:text-base font-semibold text-white">
                    {item.q}
                  </span>
                  <ChevronDown
                    className={`w-4 h-4 text-emerald-300 shrink-0 transition-transform ${isOpen ? 'rotate-180' : ''
                      }`}
                  />
                </button>
                {isOpen && (
                  <div className="px-6 pb-4 text-sm text-emerald-100/70 leading-relaxed">
                    {item.a}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-white/10 py-6 text-center text-xs text-emerald-100/50">
        © 2026 SplitMate. Share. Track. Settle.
      </footer>
    </div>
  );
}
