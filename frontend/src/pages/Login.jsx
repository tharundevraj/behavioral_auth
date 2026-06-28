import { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { authAPI } from "../services/api";
import { useAuth } from "../services/authContext";
import capture from "../services/behavioralCapture";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [features, setFeatures] = useState(null);

  const navigate = useNavigate();
  const { login } = useAuth();

  useEffect(() => {
    capture.setUpdateCallback(setFeatures);
    capture.attach();
    return () => capture.detach();
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const live = capture.hasMinimumData() ? capture.getFeatures() : null;
      const res = await authAPI.login({
        username,
        password,
        features: live,
      });
      login(res.data.token, {
        user_id:  res.data.user_id,
        username: res.data.username,
        is_admin: res.data.is_admin,
      }, res.data.session_id);
      navigate(res.data.is_admin ? "/admin" : "/dashboard");
    } catch (err) {
      const data = err.response?.data;
      if (data?.risk_level) {
        setError(`Login denied: ${data.risk_level} risk (score ${data.risk_score}). ${data.reasons?.join("; ")}`);
      } else {
        setError(data?.error || "Login failed");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-md card">
        <h2 className="text-2xl font-bold text-white mb-1">Welcome back</h2>
        <p className="text-slate-400 text-sm mb-6">
          Type naturally — your keystroke and mouse patterns authenticate you.
        </p>

        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="label-text">Username</label>
            <input
              type="text" value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="input-field"
              autoFocus required
            />
          </div>
          <div>
            <label className="label-text">Password</label>
            <input
              type="password" value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="input-field" required
            />
          </div>

          <div className="bg-slate-900/40 border border-slate-700 rounded-lg p-3 text-xs text-slate-400">
            <div className="font-semibold text-slate-300 mb-1">Behavioral capture status</div>
            {features ? (
              <div className="grid grid-cols-2 gap-x-2">
                <div>dwell: {features.dwell_time}ms</div>
                <div>flight: {features.flight_time}ms</div>
                <div>typing speed: {features.typing_speed}</div>
                <div>mouse speed: {features.mouse_speed}</div>
              </div>
            ) : <div>Move mouse / type to capture biometrics…</div>}
          </div>

          {error && (
            <div className="bg-rose-500/20 border border-rose-500/40 text-rose-200 px-3 py-2 rounded-lg text-sm">
              {error}
            </div>
          )}

          <button type="submit" disabled={loading} className="btn-primary w-full">
            {loading ? "Authenticating…" : "Login"}
          </button>
        </form>

        <p className="text-sm text-slate-400 mt-4 text-center">
          No account? <Link to="/register" className="text-primary-500 hover:underline">Register</Link>
        </p>
      </div>
    </div>
  );
}