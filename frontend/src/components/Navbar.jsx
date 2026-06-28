import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../services/authContext";
import { authAPI } from "../services/api";

export default function Navbar() {
  const { user, logout, sessionId } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    try {
      if (sessionId) await authAPI.logout(sessionId);
    } catch (_) {}
    logout();
    navigate("/login");
  };

  return (
    <nav className="bg-slate-800/80 backdrop-blur border-b border-slate-700 px-6 py-3 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 bg-gradient-to-br from-primary-500 to-primary-700 rounded-lg flex items-center justify-center text-white font-bold">B</div>
        <div>
          <div className="text-white font-semibold">Behavioral Biometric Auth</div>
          <div className="text-xs text-slate-400">Keystroke & Mouse Dynamics</div>
        </div>
      </div>
      <div className="flex items-center gap-4">
        {user?.is_admin ? (
          <Link to="/admin" className="text-slate-300 hover:text-white">Admin</Link>
        ) : null}
        <Link to="/dashboard" className="text-slate-300 hover:text-white">Dashboard</Link>
        <Link to="/monitor"    className="text-slate-300 hover:text-white">Monitor</Link>
        <span className="text-slate-400 text-sm">{user?.username}</span>
        <button onClick={handleLogout} className="btn-secondary text-sm">Logout</button>
      </div>
    </nav>
  );
}