import { useEffect, useRef, useState } from "react";
import { api, wsStreamUrl } from "../api";

export default function LiveStream({ token }) {
  const [rows, setRows] = useState([]);
  const seen = useRef(new Set());

  useEffect(() => {
    let ws;
    const pushTx = (t) => {
      if (!t.transaction_id || seen.current.has(t.transaction_id)) return;
      seen.current.add(t.transaction_id);
      setRows((r) => [t, ...r].slice(0, 80));
    };

    const pull = async () => {
      try {
        const { data } = await api.get("/transactions?limit=25");
        for (const t of [...data].reverse()) {
          pushTx({
            type: "transaction",
            transaction_id: t.transaction_id,
            card_id: t.card_id,
            merchant_id: t.merchant_id,
            amount: t.amount,
            risk_level: t.risk_level,
            final_risk_score: t.final_risk_score,
            _ts: Date.now(),
          });
        }
      } catch {
        /* ignore */
      }
    };

    pull();
    const poll = setInterval(pull, 4000);

    try {
      ws = new WebSocket(wsStreamUrl(token));
      ws.onmessage = (ev) => {
        const d = JSON.parse(ev.data);
        pushTx({ ...d, _ts: Date.now() });
      };
    } catch {
      /* ignore */
    }

    return () => {
      ws?.close();
      clearInterval(poll);
    };
  }, [token]);

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-5 shadow-xl">
      <h2 className="text-lg font-semibold text-white mb-1">Live stream</h2>
      <p className="text-xs text-slate-500 mb-4">
        WebSocket + DB polling fallback · fraud highlighted
      </p>
      <div className="max-h-80 overflow-y-auto space-y-2 font-mono text-xs">
        {rows.length === 0 && (
          <p className="text-slate-500">Waiting for transactions…</p>
        )}
        {rows.map((r) => {
          const fraudy = r.risk_level === "HIGH" || r.risk_level === "MEDIUM";
          return (
            <div
              key={r.transaction_id + (r._ts || "")}
              className={`rounded-lg px-3 py-2 border ${
                fraudy
                  ? "border-rose-500/50 bg-rose-950/40 text-rose-100"
                  : "border-slate-700 bg-slate-950/60 text-slate-300"
              }`}
            >
              <div className="flex justify-between gap-2">
                <span className="truncate">{r.transaction_id?.slice(0, 8)}…</span>
                <span className="shrink-0">{r.risk_level || "—"}</span>
              </div>
              <div className="text-[10px] text-slate-500 mt-1">
                {r.card_id} → {r.merchant_id} · amt {Number(r.amount).toFixed(2)}
                {r.final_risk_score != null &&
                  ` · score ${Number(r.final_risk_score).toFixed(3)}`}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
