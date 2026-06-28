import { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { authAPI } from "../services/api";
import { useAuth } from "../services/authContext";
import capture from "../services/behavioralCapture";

export default function Register() {
  const [username, setUsername] = useState("");
  const [email,    setEmail]    = useState("");
  const [password, setPassword] = useState("");
  const [error,    setError]    = useState(null);
  const [loading,  setLoading]  = useState(false);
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

    if (!capture.hasMinimumData()) {
      setError("Please interact with the page (move mouse, type) before registering to build a baseline.");
      return;
    }

    setLoading(true);
    try {
      const res = await authAPI.register({
        username, email, password,
        features: capture.getFeatures(),
      });
      login(res.data.token, {
        user_id:  res.data.user_id,
        username: res.data.username,
        is_admin: false,
      }, null);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.error || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-md card">
        <h2 className="text-2xl font-bold text-white mb-1">Create account</h2>
        <p className="text-slate-400 text-sm mb-6">
          We capture your typing and mouse behavior to create your baseline profile.
        </p>

        <form onSubmit={submit} className="space-y-4">
          <div>
            <label className="label-text">Username</label>
            <input type="text" value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="input-field" autoFocus required />
          </div>
          <div>
            <label className="label-text">Email</label>
            <input type="email" value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="input-field" required />
          </div>
          <div>
            <label className="label-text">Password</label>
            <input type="password" value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="input-field" required minLength={6} />
          </div>

          <div className="bg-slate-900/40 border border-slate-700 rounded-lg p-3 text-xs text-slate-400">
            <div className="font-semibold text-slate-300 mb-1">Baseline capture</div>
            {features ? (
              <div className="grid grid-cols-2 gap-x-2">
                <div>dwell: {features.dwell_time}ms</div>
                <div>flight: {features.flight_time}ms</div>
                <div>typing speed: {features.typing_speed}</div>
                <div>mouse speed: {features.mouse_speed}</div>
                <div>clicks/min: {features.click_frequency}</div>
                <div>scrolls/min: {features.scroll_frequency}</div>
              </div>
            ) : <div>Interact with the page to build baseline…</div>}
          </div>

          {error && (
            <div className="bg-rose-500/20 border border-rose-500/40 text-rose-200 px-3 py-2 rounded-lg text-sm">
              {error}
            </div>
          )}

          <button type="submit" disabled={loading} className="btn-primary w-full">
            {loading ? "Registering…" : "Register"}
          </button>
        </form>

        <p className="text-sm text-slate-400 mt-4 text-center">
          Already have an account? <Link to="/login" className="text-primary-500 hover:underline">Login</Link>
        </p>
      </div>
    </div>
  );
}