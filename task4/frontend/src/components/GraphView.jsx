import * as d3 from "d3";
import { useEffect, useRef, useState } from "react";
import { api } from "../api";

export default function GraphView() {
  const ref = useRef(null);
  const [meta, setMeta] = useState(null);

  useEffect(() => {
    let cancelled = false;
    api
      .get("/fraud-graph")
      .then((res) => {
        if (cancelled) return;
        setMeta(res.data.metrics);
        const { nodes, edges } = res.data;
        const el = ref.current;
        if (!el || !nodes.length) {
          if (el) el.innerHTML = "<p class='p-4 text-slate-500 text-sm'>No graph data yet.</p>";
          return;
        }
        el.innerHTML = "";
        const w = el.clientWidth || 400;
        const h = 320;
        const svg = d3
          .select(el)
          .append("svg")
          .attr("width", w)
          .attr("height", h)
          .attr("class", "text-[10px]");

        const sim = d3
          .forceSimulation(nodes)
          .force(
            "link",
            d3
              .forceLink(edges)
              .id((d) => d.id)
              .distance(40)
          )
          .force("charge", d3.forceManyBody().strength(-120))
          .force("center", d3.forceCenter(w / 2, h / 2));

        const link = svg
          .append("g")
          .attr("stroke", "#475569")
          .selectAll("line")
          .data(edges)
          .join("line")
          .attr("stroke-opacity", 0.6)
          .attr("stroke-width", (d) => Math.min(4, 0.5 + d.weight / 50));

        const node = svg
          .append("g")
          .selectAll("circle")
          .data(nodes)
          .join("circle")
          .attr("r", (d) => 6 + Math.min(10, d.degree))
          .attr("fill", (d) => (d.suspicious ? "#f87171" : "#6366f1"))
          .call(
            d3
              .drag()
              .on("start", (ev, d) => {
                if (!ev.active) sim.alphaTarget(0.3).restart();
                d.fx = d.x;
                d.fy = d.y;
              })
              .on("drag", (ev, d) => {
                d.fx = ev.x;
                d.fy = ev.y;
              })
              .on("end", (ev, d) => {
                if (!ev.active) sim.alphaTarget(0);
                d.fx = null;
                d.fy = null;
              })
          );

        node.append("title").text((d) => `${d.id}\nrisk ${d.risk.toFixed(2)}`);

        sim.on("tick", () => {
          link
            .attr("x1", (d) => d.source.x)
            .attr("y1", (d) => d.source.y)
            .attr("x2", (d) => d.target.x)
            .attr("y2", (d) => d.target.y);
          node.attr("cx", (d) => d.x).attr("cy", (d) => d.y);
        });
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <section className="rounded-2xl border border-slate-800 bg-slate-900/40 p-5 shadow-xl">
      <h2 className="text-lg font-semibold text-white mb-1">Fraud graph</h2>
      <p className="text-xs text-slate-500 mb-2">
        D3 force layout · red = suspicious ({meta ? `${meta.num_nodes} nodes` : "…"})
      </p>
      <div ref={ref} className="w-full min-h-[320px] rounded-xl bg-slate-950/50 border border-slate-800" />
    </section>
  );
}
