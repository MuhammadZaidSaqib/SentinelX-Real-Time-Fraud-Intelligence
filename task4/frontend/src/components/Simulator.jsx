import { useState } from "react";
import { api } from "../api";

const defaults = {
  Time: 0,
  V1: 0,
  V2: 0,
  V3: 0,
  V4: 0,
  V5: 0,
  V6: 0,
  V7: 0,
  V8: 0,
  Amount: 50,
};

export default function Simulator() {
  const [cardId, setCardId] = useState("card_sim_1");
  const [merchantId, setMerchantId] = useState("merch_sim_9");
  const [fields, setFields] = useState(defaults);
  const [result, setResult] = useState(null);

  function setF(k, v) {
    setFields((f) => ({ ...f, [k]: parseFloat(v) || 0 }));
  }

  async function submit(e) {
    e.preventDefault();
    setResult(null);
    try {
      const features = {};
      for (let i = 1; i <= 28; i++) features[`V${i}`] = 0;
      features.Time = defaults.Time;
      features.Amount = defaults.Amount;
      Object.assign(features, fields);
      const { data } = await api.post("/predict", {
        card_id: cardId,
        merchant_id: merchantId,
        features,
      });
      setResult(data);
    } catch (ex) {
      setResult({ error: ex.response?.data?.detail || String(ex.message) });
    }
  }

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-5 shadow-xl">
      <h2 className="text-lg font-semibold text-white mb-1">Transaction simulator</h2>
      <p className="text-xs text-slate-500 mb-4">
        POST /predict — tweak V1–V5 and Amount to spike risk
      </p>
      <form onSubmit={submit} className="space-y-3 text-sm">
        <div className="grid grid-cols-2 gap-2">
          <input
            className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-2"
            value={cardId}
            onChange={(e) => setCardId(e.target.value)}
            placeholder="card_id"
          />
          <input
            className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-2"
            value={merchantId}
            onChange={(e) => setMerchantId(e.target.value)}
            placeholder="merchant_id"
          />
        </div>
        <div className="grid grid-cols-3 gap-2">
          {["V1", "V2", "V3", "V4", "V5", "Amount"].map((k) => (
            <label key={k} className="text-xs text-slate-400">
              {k}
              <input
                type="number"
                step="any"
                className="mt-1 w-full rounded bg-slate-950 border border-slate-700 px-2 py-1 text-white"
                value={fields[k] ?? 0}
                onChange={(e) => setF(k, e.target.value)}
              />
            </label>
          ))}
        </div>
        <button
          type="submit"
          className="w-full rounded-lg bg-emerald-600 hover:bg-emerald-500 py-2 font-medium"
        >
          Score transaction
        </button>
      </form>
      {result && (
        <pre className="mt-4 text-xs font-mono bg-slate-950/80 rounded-lg p-3 overflow-x-auto text-emerald-100">
          {JSON.stringify(result, null, 2)}
        </pre>
      )}
    </section>
  );
}
