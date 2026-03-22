import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api";

const COLORS = {
  LOW: "#34d399",
  MEDIUM: "#fbbf24",
  HIGH: "#f87171",
};

export default function Charts() {
  const [tx, setTx] = useState([]);

  useEffect(() => {
    const load = () => {
      api
        .get("/transactions?limit=200")
        .then((r) => setTx(r.data))
        .catch(() => {});
    };
    load();
    const id = setInterval(load, 8000);
    return () => clearInterval(id);
  }, []);

  const riskCounts = ["LOW", "MEDIUM", "HIGH"].map((k) => ({
    name: k,
    count: tx.filter((t) => t.risk_level === k).length,
  }));

  const fraudVsNormal = [
    { name: "Normal", value: tx.filter((t) => t.risk_level === "LOW").length },
    {
      name: "Suspicious",
      value: tx.filter((t) => t.risk_level && t.risk_level !== "LOW").length,
    },
  ];

  const series = [...tx]
    .reverse()
    .slice(-40)
    .map((t, i) => ({
      i,
      score: t.final_risk_score ?? 0,
      fraud: t.fraud_probability ?? 0,
    }));

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-5 shadow-xl">
      <h2 className="text-lg font-semibold text-white mb-4">Fraud analytics</h2>
      <div className="grid md:grid-cols-3 gap-6">
        <div className="h-64">
          <p className="text-xs text-slate-500 mb-2">Fraud vs normal</p>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={fraudVsNormal}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
              <YAxis stroke="#94a3b8" fontSize={11} />
              <Tooltip
                contentStyle={{ background: "#0f172a", border: "1px solid #334155" }}
              />
              <Bar dataKey="value" fill="#6366f1" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="h-64">
          <p className="text-xs text-slate-500 mb-2">Risk distribution</p>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={riskCounts}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
              <YAxis stroke="#94a3b8" fontSize={11} />
              <Tooltip
                contentStyle={{ background: "#0f172a", border: "1px solid #334155" }}
              />
              <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                {riskCounts.map((e) => (
                  <Cell key={e.name} fill={COLORS[e.name] || "#64748b"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="h-64">
          <p className="text-xs text-slate-500 mb-2">Recent risk trend</p>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={series}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="i" hide />
              <YAxis stroke="#94a3b8" fontSize={11} domain={[0, 1]} />
              <Tooltip
                contentStyle={{ background: "#0f172a", border: "1px solid #334155" }}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="score"
                stroke="#a78bfa"
                strokeWidth={2}
                dot={false}
                name="Final risk"
              />
              <Line
                type="monotone"
                dataKey="fraud"
                stroke="#38bdf8"
                strokeWidth={2}
                dot={false}
                name="ML prob"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </section>
  );
}
