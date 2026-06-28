import { useEffect, useState } from "react";
import { Bar, Doughnut, Line } from "react-chartjs-2";
import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement,
  Title, Tooltip, Legend, ArcElement, BarElement,
} from "chart.js";
import { behaviorAPI } from "../services/api";
import StatCard  from "../components/StatCard";
import RiskBadge from "../components/RiskBadge";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend, ArcElement, BarElement);

export default function AdminDashboard() {
  const [data, setData] = useState(null);
  const [logs, setLogs] = useState(null);

  const load = async () => {
    try {
      const [d, l] = await Promise.all([
        behaviorAPI.dashboard(),
        behaviorAPI.logs(100),
      ]);
      setData(d.data);
      setLogs(l.data);
    } catch (_) {}
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);

  if (!data) return <div className="text-slate-300 p-8">Loading…</div>;
  const stats = data.stats || {};

  const loginSuccessData = {
    labels: ["Successful", "Failed"],
    datasets: [{
      data: [stats.successful_logins ?? 0, Math.max(0, (stats.total_logins ?? 0) - (stats.successful_logins ?? 0))],
      backgroundColor: ["#22c55e", "#f43f5e"],
      borderWidth: 0,
    }],
  };

  const sessions = data.active_sessions || [];
  const sessionTrustData = {
    labels: sessions.map((s) => s.username || `user-${s.user_id}`),
    datasets: [{
      label: "Trust Score",
      data: sessions.map((s) => s.trust_score ?? 0),
      backgroundColor: sessions.map((s) =>
        (s.trust_score ?? 0) > 70 ? "rgba(34,197,94,0.7)" :
        (s.trust_score ?? 0) > 40 ? "rgba(245,158,11,0.7)" : "rgba(244,63,94,0.7)"),
      borderColor:     "#0f172a",
      borderWidth: 1,
    }],
  };

  const events = data.recent_risk_events || [];
  const riskEventsData = {
    labels: events.map((e, i) => `E${i + 1}`).reverse(),
    datasets: [{
      label: "Risk Score",
      data: events.map((e) => e.risk_score ?? 0).reverse(),
      borderColor: "#f43f5e",
      backgroundColor: "rgba(244,63,94,0.15)",
      tension: 0.3,
      fill: true,
    }],
  };

  return (
    <div className="max-w-7xl mx-auto">
      <h1 className="text-3xl font-bold text-white mb-2">Admin Dashboard</h1>
      <p className="text-slate-400 mb-6">Real-time behavioral authentication analytics</p>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-6">
        <StatCard label="Total Users"        value={stats.total_users ?? 0}       sub="Registered"          accent="primary" />
        <StatCard label="Active Sessions"    value={stats.active_sessions ?? 0}   sub="Live now"            accent="emerald" />
        <StatCard label="High Risk Alerts"   value={stats.high_risk_alerts ?? 0} sub="All time"            accent="rose" />
        <StatCard label="Login Success"      value={`${stats.login_success_rate ?? 0}%`} sub={`${stats.successful_logins ?? 0}/${stats.total_logins ?? 0}`} accent="emerald" />
        <StatCard label="Avg Confidence"     value={`${((stats.avg_confidence ?? 0) * 100).toFixed(1)}%`} sub="Model confidence" accent="primary" />
        <StatCard label="Trust Today"        value={`${(stats.login_success_rate ?? 0).toFixed(0)}%`} sub="System health"  accent="amber" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Login Success Rate</h3>
          <Doughnut data={loginSuccessData} options={{ plugins: { legend: { labels: { color: "#cbd5e1" } } } }} />
        </div>
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Session Trust Scores</h3>
          <Bar data={sessionTrustData} options={{ indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { ticks: { color: "#94a3b8" } }, y: { ticks: { color: "#94a3b8" } } } }} />
        </div>
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Risk Event Trend</h3>
          {events.length === 0 ? (
            <div className="text-slate-500 text-sm">No risk events yet</div>
          ) : (
            <Line data={riskEventsData} options={{ plugins: { legend: { labels: { color: "#cbd5e1" } } }, scales: { x: { ticks: { color: "#94a3b8" } }, y: { ticks: { color: "#94a3b8" } } } }} />
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Active Sessions</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-slate-400 border-b border-slate-700">
                <tr><th className="py-2">User</th><th>Trust</th><th>Started</th><th>Status</th></tr>
              </thead>
              <tbody>
                {sessions.length === 0 ? (
                  <tr><td colSpan={4} className="py-4 text-center text-slate-500">No active sessions</td></tr>
                ) : sessions.map((s, i) => (
                  <tr key={i} className="border-b border-slate-800">
                    <td className="py-2 text-slate-200">{s.username}</td>
                    <td className="text-slate-200">{(s.trust_score ?? 0).toFixed(0)}</td>
                    <td className="text-slate-400">{new Date(s.started_at).toLocaleTimeString()}</td>
                    <td><span className={s.status === "active" ? "badge-low" : "badge-medium"}>{s.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <h3 className="text-lg font-semibold text-white mb-3">Recent Risk Events</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-slate-400 border-b border-slate-700">
                <tr><th className="py-2">User</th><th>Risk</th><th>Action</th><th>Time</th></tr>
              </thead>
              <tbody>
                {events.length === 0 ? (
                  <tr><td colSpan={4} className="py-4 text-center text-slate-500">No risk events</td></tr>
                ) : events.map((e, i) => (
                  <tr key={i} className="border-b border-slate-800">
                    <td className="py-2 text-slate-200">{e.username || `user-${e.user_id}`}</td>
                    <td><RiskBadge level={e.risk_level} /></td>
                    <td className="text-slate-300">{e.action_taken}</td>
                    <td className="text-slate-400">{new Date(e.timestamp).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="card">
        <h3 className="text-lg font-semibold text-white mb-3">Authentication Logs</h3>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-sm">
            <thead className="text-left text-slate-400 border-b border-slate-700 sticky top-0 bg-slate-800">
              <tr>
                <th className="py-2">Time</th>
                <th>User</th>
                <th>Event</th>
                <th>Confidence</th>
                <th>Trust</th>
                <th>Risk</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {logs?.authentication_logs?.length ? logs.authentication_logs.map((l, i) => (
                <tr key={i} className="border-b border-slate-800">
                  <td className="py-2 text-slate-400">{new Date(l.timestamp).toLocaleString()}</td>
                  <td className="text-slate-200">{l.username || `user-${l.user_id}`}</td>
                  <td className="text-slate-200">{l.event_type}</td>
                  <td className="text-slate-200">{((l.confidence ?? 0) * 100).toFixed(1)}%</td>
                  <td className="text-slate-200">{(l.trust_score ?? 0).toFixed(0)}</td>
                  <td className="text-slate-200">{l.risk_score ?? 0}</td>
                  <td><RiskBadge level={(l.risk_score ?? 0) <= 30 ? "Low" : (l.risk_score ?? 0) <= 70 ? "Medium" : "High"} /></td>
                </tr>
              )) : (
                <tr><td colSpan={7} className="py-4 text-center text-slate-500">No logs yet</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}