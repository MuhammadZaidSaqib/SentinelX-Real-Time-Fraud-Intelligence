import { useEffect, useState } from "react";
import { api, loadStoredToken, setAuthToken } from "./api";
import LiveStream from "./components/LiveStream";
import Charts from "./components/Charts";
import GraphView from "./components/GraphView";
import ExplainPanel from "./components/ExplainPanel";
import Simulator from "./components/Simulator";

export default function App() {
  const [token, setToken] = useState(() => loadStoredToken());
  const [user, setUser] = useState("");
  const [pass, setPass] = useState("");
  const [err, setErr] = useState("");
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api
      .get("/health")
      .then((r) => setHealth(r.data))
      .catch(() => setHealth({ status: "down" }));
  }, []);

  async function login(e) {
    e.preventDefault();
    setErr("");
    try {
      const r2 = await api.post("/auth/login", { username: user, password: pass });
      const t = r2.data.access_token;
      setAuthToken(t);
      setToken(t);
    } catch (ex) {
      setErr(ex.response?.data?.detail || "Login failed");
    }
  }

  function logout() {
    setAuthToken(null);
    setToken(null);
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-indigo-950">
      <header className="border-b border-slate-800/80 bg-slate-950/60 backdrop-blur sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 py-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-white">
              Fraud Intelligence
            </h1>
            <p className="text-sm text-slate-400">
              Streaming · Ensemble + Autoencoder · Graph · SHAP · AI narrative
            </p>
          </div>
          <div className="flex items-center gap-3 text-sm">
            {health && (
              <span
                className={`rounded-full px-3 py-1 font-mono text-xs ${
                  health.status === "ok"
                    ? "bg-emerald-500/15 text-emerald-300"
                    : "bg-rose-500/15 text-rose-300"
                }`}
              >
                API {health.status}
                {health.models_loaded ? " · models" : ""}
              </span>
            )}
            {!token ? (
              <form onSubmit={login} className="flex flex-wrap gap-2 items-center">
                <input
                  className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-1.5 text-sm"
                  placeholder="user"
                  value={user}
                  onChange={(e) => setUser(e.target.value)}
                />
                <input
                  type="password"
                  className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-1.5 text-sm"
                  placeholder="password"
                  value={pass}
                  onChange={(e) => setPass(e.target.value)}
                />
                <button
                  type="submit"
                  className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-1.5 text-sm font-medium"
                >
                  Sign in
                </button>
                {err && <span className="text-rose-400 text-xs">{err}</span>}
              </form>
            ) : (
              <button
                type="button"
                onClick={logout}
                className="rounded-lg border border-slate-600 px-3 py-1.5 text-slate-300 hover:bg-slate-800"
              >
                Sign out
              </button>
            )}
          </div>
        </div>
        <p className="max-w-7xl mx-auto px-4 pb-3 text-xs text-slate-500">
          Demo: <span className="font-mono text-slate-400">admin / admin123</span>
        </p>
      </header>

      {!token ? (
        <div className="max-w-xl mx-auto mt-24 px-4 text-center text-slate-400">
          Authenticate to open the live dashboard, charts, graph view, and AI
          explanations.
        </div>
      ) : (
        <main className="max-w-7xl mx-auto px-4 py-8 grid gap-8">
          <div className="grid lg:grid-cols-2 gap-8">
            <LiveStream token={token} />
            <Simulator />
          </div>
          <Charts />
          <div className="grid lg:grid-cols-2 gap-8">
            <GraphView />
            <ExplainPanel />
          </div>
        </main>
      )}
    </div>
  );
}
