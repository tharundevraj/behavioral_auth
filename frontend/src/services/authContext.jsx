import { createContext, useContext, useEffect, useState } from "react";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken]     = useState(localStorage.getItem("token"));
  const [user,  setUser]      = useState(() => {
    const raw = localStorage.getItem("user");
    return raw ? JSON.parse(raw) : null;
  });
  const [sessionId, setSessionId] = useState(localStorage.getItem("session_id"));

  useEffect(() => {
    if (token)  localStorage.setItem("token", token);
    else        localStorage.removeItem("token");
  }, [token]);

  useEffect(() => {
    if (user)   localStorage.setItem("user", JSON.stringify(user));
    else        localStorage.removeItem("user");
  }, [user]);

  useEffect(() => {
    if (sessionId) localStorage.setItem("session_id", sessionId);
    else           localStorage.removeItem("session_id");
  }, [sessionId]);

  const login = (tokenValue, userObj, sid) => {
    setToken(tokenValue);
    setUser(userObj);
    setSessionId(sid);
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    setSessionId(null);
    localStorage.clear();
  };

  return (
    <AuthContext.Provider value={{ token, user, sessionId, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);