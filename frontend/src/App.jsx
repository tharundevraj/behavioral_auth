import { Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./services/authContext";

import Navbar           from "./components/Navbar";
import Login            from "./pages/Login";
import Register         from "./pages/Register";
import UserDashboard    from "./pages/UserDashboard";
import AdminDashboard   from "./pages/AdminDashboard";
import ContinuousMonitor from "./pages/ContinuousMonitor";

function ProtectedRoute({ children, adminOnly = false }) {
  const { token, user } = useAuth();
  if (!token) return <Navigate to="/login" replace />;
  if (adminOnly && !user?.is_admin) return <Navigate to="/dashboard" replace />;
  return children;
}

function AppRoutes() {
  const { token, user } = useAuth();
  return (
    <div className="min-h-screen">
      {token && <Navbar />}
      <div className={token ? "pt-4 px-6 pb-12" : ""}>
        <Routes>
          <Route path="/login"    element={token ? <Navigate to={user?.is_admin ? "/admin" : "/dashboard"} /> : <Login />} />
          <Route path="/register" element={token ? <Navigate to="/dashboard" /> : <Register />} />
          <Route path="/dashboard" element={
            <ProtectedRoute><UserDashboard /></ProtectedRoute>
          } />
          <Route path="/monitor" element={
            <ProtectedRoute><ContinuousMonitor /></ProtectedRoute>
          } />
          <Route path="/admin" element={
            <ProtectedRoute adminOnly><AdminDashboard /></ProtectedRoute>
          } />
          <Route path="*" element={<Navigate to={token ? "/dashboard" : "/login"} replace />} />
        </Routes>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  );
}