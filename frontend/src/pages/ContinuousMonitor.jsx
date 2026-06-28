import { useEffect, useState, useRef } from "react";
import { Line } from "react-chartjs-2";
import {
  Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement,
  Title, Tooltip, Legend,
} from "chart.js";
import { behaviorAPI, authAPI } from "../services/api";
import { useAuth } from "../services/authContext";
import capture from "../services/behavioralCapture";
import RiskBadge from "../components/RiskBadge";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

export default function ContinuousMonitor() {
  const { sessionId, user, logout } = useAuth();
  const [running, setRunning] = useState(false);
  const [history, setHistory] = useState([]);
  const [latest, setLatest] = useState(null);
  const [error, setError] = useState(null);
  const timerRef = useRef(null);

  useEffect(() => {
    capture.setUpdateCallback(() => {});
    capture.attach();
    return () => capture.detach();
  }, []);

  const tick = async () => {
    if (!capture.hasMinimumData()) return;
    try {
      const features = capture.getFeatures();
      const res = await behaviorAPI.continuousAuth(sessionId || "-", features);
      setLatest(res.data);
      setHistory((h) => [...h.slice(-29), res.data]);
      if (res.data.force_logout) {
        setRunning(false);
        setError(`Session terminated: ${res.data.risk_level} risk detected.`);
        setTimeout(() => logout(), 3000);
      }
    } catch (err) {
      setError(err.response?.data?.error || "Continuous auth failed");
    }
  };

  useEffect(() => {
    if (running) {
      timerRef.current = setInterval(tick, 20000);
      // run immediately too
      tick();
    } else if (timerRef.current) {
      clearInterval(timerRef.current);
    }
    return () => { if (timerRef.current) clearInterval(timerRef.current); };
  }, [running]);

  const chartData = {
    labels: history.map((_, i) => `${i * 20}s`),
    datasets: [
      {
        label: "Trust Score",
        data: history.map((h) => h.trust_score ?? 0),
        borderColor: "#6366f1",
        backgroundColor: "rgba(99,102,241,0.15)",
        tension: 0.3, fill: true,
      },
      {
        label: "Risk Score",
        data: history.map((h) => h.risk_score ?? 0),
        borderColor: "#f43f5e",
        backgroundColor: "rgba(244,63,94,0.10)",
        tension: 0.3, fill: true,
      },
    ],
  };

  return (
    <div className="max-w-5xl mx-auto">
      <h1 className="text-3xl font-bold text-white mb-2">Continuous Authentication Monitor</h1>
      <p className="text-slate-400 mb-6">Live behavioral sampling every 20 seconds</p>

      <div className="card mb-6">
        <div className="flex items-center justify-between">
          <div>
            <div className="text-slate-300 text-sm">Session: {user?.username}</div>
            <div className="text-xs text-slate-500">ID: {sessionId?.slice(0, 8) ?? "—"}…</div>
          </div>
          <div className="flex gap-3">
            {!running ? (
              <button onClick={() => { setRunning(true); setError(null); }} className="btn-primary">Start Monitoring</button>
            ) : (
              <button onClick={() => setRunning(false)} className="btn-secondary">Pause</button>
            )}
          </div>
        </div>
      </div>

      {error && (
        <div className="bg-rose-500/20 border border-rose-500/40 text-rose-200 px-4 py-3 rounded-lg mb-4">
          {error}
        </div>
      )}

      {latest && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <div className="card">
            <div className="text-xs uppercase text-slate-400">Trust Score</div>
            <div className="text-3xl font-bold text-emerald-400 mt-2">{(latest.trust_score ?? 0).toFixed(0)}</div>
          </div>
          <div className="card">
            <div className="text-xs uppercase text-slate-400">Risk Score</div>
            <div className="text-3xl font-bold text-rose-400 mt-2">{latest.risk_score ?? 0}</div>
            <div className="mt-2"><RiskBadge level={latest.risk_level} /></div>
          </div>
          <div className="card">
            <div className="text-xs uppercase text-slate-400">Confidence</div>
            <div className="text-3xl font-bold text-primary-500 mt-2">{((latest.confidence ?? 0) * 100).toFixed(1)}%</div>
          </div>
          <div className="card">
            <div className="text-xs uppercase text-slate-400">Similarity</div>
            <div className="text-3xl font-bold text-amber-400 mt-2">{((latest.similarity ?? 0) * 100).toFixed(1)}%</div>
          </div>
        </div>
      )}

      <div className="card">
        <h3 className="text-lg font-semibold text-white mb-3">Live Trust & Risk Stream</h3>
        {history.length === 0 ? (
          <div className="text-slate-500 text-sm py-12 text-center">
            Click "Start Monitoring" to begin continuous authentication.
          </div>
        ) : (
          <Line data={chartData} options={{ responsive: true, plugins: { legend: { labels: { color: "#cbd5e1" } } }, scales: { x: { ticks: { color: "#94a3b8" } }, y: { ticks: { color: "#94a3b8" }, min: 0, max: 100 } } }} />
        )}
      </div>

      {latest?.reasons && (
        <div className="card mt-6">
          <h3 className="text-lg font-semibold text-white mb-2">Latest Reasons</h3>
          <ul className="text-sm text-slate-300 list-disc list-inside space-y-1">
            {latest.reasons.map((r, i) => <li key={i}>{r}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
}