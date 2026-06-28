export default function StatCard({ label, value, sub, accent = "primary" }) {
  const accentMap = {
    primary:   "from-primary-500/20 to-primary-700/10 border-primary-700/30",
    emerald:   "from-emerald-500/20 to-emerald-700/10 border-emerald-700/30",
    amber:     "from-amber-500/20 to-amber-700/10 border-amber-700/30",
    rose:      "from-rose-500/20 to-rose-700/10 border-rose-700/30",
  };
  return (
    <div className={`bg-gradient-to-br ${accentMap[accent]} border rounded-xl p-5`}>
      <div className="text-xs uppercase tracking-wider text-slate-300">{label}</div>
      <div className="text-3xl font-bold text-white mt-2">{value}</div>
      {sub && <div className="text-xs text-slate-400 mt-1">{sub}</div>}
    </div>
  );
}