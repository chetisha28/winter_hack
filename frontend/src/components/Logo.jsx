export default function Logo({ dark = false, size = 'md' }) {
  const iconSize = size === 'sm' ? 'w-7 h-7' : 'w-8 h-8';
  const textSize = size === 'sm' ? 'text-lg' : 'text-xl';

  return (
    <div className="flex items-center gap-2.5 select-none">
      <div
        className={`${iconSize} rounded-xl bg-gradient-to-br from-[#22C55E] to-[#0D9488] flex items-center justify-center shadow-sm shadow-emerald-500/20`}
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className="w-4 h-4 text-white"
          stroke="currentColor"
          strokeWidth="2.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M12 3v18" />
          <path d="M7 8c-2.5 0-4 1.5-4 4s1.5 4 4 4" />
          <path d="M17 8c2.5 0 4 1.5 4 4s-1.5 4-4 4" />
        </svg>
      </div>
      <span
        className={`${textSize} font-bold tracking-tight ${
          dark ? 'text-white' : 'text-slate-900'
        }`}
      >
        Split<span className="text-[#10B981]">Mate</span>
      </span>
    </div>
  );
}
