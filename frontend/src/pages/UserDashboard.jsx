import { useEffect, useState } from "react";
import { Line, Doughnut, Bar } from "react-chartjs-2";
import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement,
  Title, Tooltip, Legend, ArcElement, BarElement,
} from "chart.js";
import { behaviorAPI } from "../services/api";
import StatCard   from "../components/StatCard";
import RiskBadge  from "../components/RiskBadge";
import { useAuth } from "../services/authContext";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, ArcElement, BarElement);

export default function UserDashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);

  const load = async () => {
    try {
      const res = await behaviorAPI.dashboard();
      setData(res.data);
    } catch (_) {}
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 30000);
    return () => clearInterval(t);
  }, []);

  if (!data) return <div className="text-slate-300 p-8">Loading…</div>;

  const history = data.history || [];
  const profile = data.profile || {};

  const lineData = {
    labels: history.map((h, i) => `T-${i}`).reverse(),
    datasets: [
      {
        label: "Trust Score",
        data: history.map((h) => h.trust_score ?? 0).reverse(),
        borderColor: "#6366f1",
        backgroundColor: "rgba(99,102,241,0.15)",
        tension: 0.3,
        fill: true,
      },
      {
        label: "Risk Score",
        data: history.map((h) => h.risk_score ?? 0).reverse(),
        borderColor: "#f43f5e",
        backgroundColor: "rgba(244,63,94,0.10)",
        tension: 0.3,
        fill: true,
      },
    ],
  };

  const typingChartData = {
    labels: ["Dwell", "Flight", "Speed", "Hold", "Rhythm"],
    datasets: [{
      label: "Your typing pattern",
      data: [
        profile.avg_dwell_time ?? 0,
        profile.avg_flight_time ?? 0,
        profile.avg_typing_speed ?? 0,
        profile.avg_key_hold_time ?? 0,
        profile.avg_typing_rhythm ?? 0,
      ],
      backgroundColor: "rgba(99,102,241,0.6)",
      borderColor: "#6366f1",
      borderWidth: 1,
    }],
  };

  const mouseChartData = {
    labels: ["Mouse Speed", "Accel", "Click Freq", "Scroll Freq", "Movement"],
    datasets: [{
      label: "Your mouse pattern",
      data: [
        profile.avg_mouse_speed ?? 0,
        profile.avg_mouse_accel ?? 0,
        profile.avg_click_freq ?? 0,
        profile.avg_scroll_freq ?? 0,
        profile.avg_movement_pat ?? 0,
      ],
      backgroundColor: "rgba(34,197,94,0.6)",
      borderColor: "#22c55e",
      borderWidth: 1,
    }],
  };

  const typingOK = profile.avg_dwell_time > 0;
  const mouseOK  = profile.avg_mouse_speed > 0;

  return (
    <div className="max-w-7xl mx-auto">
      <h1 className="text-3xl font-bold text-white mb-2">Welcome, {user?.username}</h1>
      <p className="text-slate-400 mb-6">Your live behavioral authentication dashboard</p>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <StatCard label="Trust Score"     value={`${data.trust_score?.toFixed(0) ?? 0}`} sub="0-100 scale"  accent="emerald" />
        <StatCard label="Avg Risk"        value={data.avg_risk ?? 0}                       sub="Recent events"  accent="amber" />
        <StatCard label="Typing Pattern"  value={typingOK ? "✓ Stored" : "—"}              sub="Baseline ready" accent="primary" />
        <StatCard label="Mouse Pattern"   value={mouseOK  ? "✓ Stored" : "—"}              sub="Baseline ready" accent="primary" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Trust vs Risk Over Time</h3>
          <Line data={lineData} options={{ responsive: true, plugins: { legend: { labels: { color: "#cbd5e1" } } }, scales: { x: { ticks: { color: "#94a3b8" } }, y: { ticks: { color: "#94a3b8" } } } }} />
        </div>

        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Authentication Status</h3>
          <div className="space-y-3">
            <div className="flex justify-between items-center p-3 bg-slate-900/40 rounded-lg">
              <span className="text-slate-300">Status</span>
              <span className={data.trust_score > 60 ? "badge-low" : data.trust_score > 30 ? "badge-medium" : "badge-high"}>
                {data.trust_score > 60 ? "Trusted" : data.trust_score > 30 ? "Monitored" : "At Risk"}
              </span>
            </div>
            <div className="flex justify-between items-center p-3 bg-slate-900/40 rounded-lg">
              <span className="text-slate-300">Typing Pattern</span>
              <span className={typingOK ? "badge-low" : "badge-medium"}>{typingOK ? "Stored" : "Not captured"}</span>
            </div>
            <div className="flex justify-between items-center p-3 bg-slate-900/40 rounded-lg">
              <span className="text-slate-300">Mouse Pattern</span>
              <span className={mouseOK ? "badge-low" : "badge-medium"}>{mouseOK ? "Stored" : "Not captured"}</span>
            </div>
            <div className="flex justify-between items-center p-3 bg-slate-900/40 rounded-lg">
              <span className="text-slate-300">Active Sessions</span>
              <span className="text-white">{data.active_sessions?.length ?? 0}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Your Typing Pattern</h3>
          <Bar data={typingChartData} options={{ responsive: true, plugins: { legend: { labels: { color: "#cbd5e1" } } }, scales: { x: { ticks: { color: "#94a3b8" } }, y: { ticks: { color: "#94a3b8" } } } }} />
        </div>
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Your Mouse Pattern</h3>
          <Bar data={mouseChartData} options={{ responsive: true, plugins: { legend: { labels: { color: "#cbd5e1" } } }, scales: { x: { ticks: { color: "#94a3b8" } }, y: { ticks: { color: "#94a3b8" } } } }} />
        </div>
      </div>

      <div className="card">
        <h3 className="text-lg font-semibold text-white mb-3">Login History</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-slate-400 border-b border-slate-700">
              <tr>
                <th className="py-2">Time</th>
                <th>Event</th>
                <th>Confidence</th>
                <th>Trust</th>
                <th>Risk</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {history.length === 0 ? (
                <tr><td colSpan={6} className="py-4 text-center text-slate-500">No history yet</td></tr>
              ) : history.map((h, i) => (
                <tr key={i} className="border-b border-slate-800">
                  <td className="py-2 text-slate-400">{new Date(h.timestamp).toLocaleString()}</td>
                  <td className="text-slate-200">{h.event_type}</td>
                  <td className="text-slate-200">{((h.confidence ?? 0) * 100).toFixed(1)}%</td>
                  <td className="text-slate-200">{(h.trust_score ?? 0).toFixed(0)}</td>
                  <td className="text-slate-200">{h.risk_score ?? 0}</td>
                  <td><RiskBadge level={h.risk_score <= 30 ? "Low" : h.risk_score <= 70 ? "Medium" : "High"} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}