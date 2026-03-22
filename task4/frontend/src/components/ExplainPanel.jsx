import { useState } from "react";
import { api } from "../api";

export default function ExplainPanel() {
  const [tid, setTid] = useState("");
  const [shap, setShap] = useState(null);
  const [ai, setAi] = useState(null);
  const [loading, setLoading] = useState(false);

  async function loadExplain() {
    if (!tid.trim()) return;
    setLoading(true);
    setShap(null);
    setAi(null);
    try {
      const exRes = await api.get(`/explain/${encodeURIComponent(tid.trim())}`);
      setShap(exRes.data);
    } catch (ex) {
      setShap({
        error: ex.response?.data?.detail || String(ex.message || ex),
      });
      setLoading(false);
      return;
    }
    try {
      const aiRes = await api.post("/ai/insight", { transaction_id: tid.trim() });
      setAi(aiRes.data);
    } catch {
      setAi({
        summary: "AI narrative unavailable (check OPENAI_API_KEY or network).",
        provider: "fallback",
        transaction_id: tid.trim(),
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-5 shadow-xl">
      <h2 className="text-lg font-semibold text-white mb-1">Explainability</h2>
      <p className="text-xs text-slate-500 mb-4">
        SHAP (RandomForest) + optional OpenAI narrative via{" "}
        <code className="text-indigo-300">/ai/insight</code>
      </p>
      <div className="flex gap-2 mb-4">
        <input
          className="flex-1 rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-sm font-mono"
          placeholder="transaction_id (UUID)"
          value={tid}
          onChange={(e) => setTid(e.target.value)}
        />
        <button
          type="button"
          onClick={loadExplain}
          disabled={loading}
          className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium disabled:opacity-50"
        >
          {loading ? "…" : "Load"}
        </button>
      </div>
      {shap?.error && (
        <p className="text-rose-400 text-sm">{String(shap.error)}</p>
      )}
      {shap && !shap.error && (
        <div className="space-y-3 text-sm">
          <p className="text-slate-400">
            Fraud probability{" "}
            <span className="text-white font-mono">
              {Number(shap.fraud_probability).toFixed(4)}
            </span>
          </p>
          <ul className="space-y-1 font-mono text-xs">
            {(shap.top_features || []).map((f) => (
              <li
                key={f.feature}
                className="flex justify-between border-b border-slate-800/80 py-1"
              >
                <span className="text-slate-300">{f.feature}</span>
                <span
                  className={
                    f.value >= 0 ? "text-rose-300" : "text-emerald-300"
                  }
                >
                  {f.value >= 0 ? "+" : ""}
                  {Number(f.value).toFixed(4)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {ai && (
        <div className="mt-4 rounded-xl border border-indigo-500/30 bg-indigo-950/20 p-4 text-sm text-slate-200 whitespace-pre-wrap">
          <p className="text-xs text-indigo-300 mb-2">
            AI summary ({ai.provider || "template"})
          </p>
          {ai.summary}
        </div>
      )}
    </section>
  );
}
