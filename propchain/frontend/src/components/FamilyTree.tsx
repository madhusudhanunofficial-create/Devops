import React, { useEffect, useMemo, useRef } from "react";
import * as d3 from "d3";

export type D3TreeNode = {
  name: string;
  status: "alive" | "deceased" | "disputed";
  color: "green" | "red" | "grey";
  /** Shown on the link from parent (e.g. son, daughter, wife). */
  relation_to_parent?: string;
  children?: D3TreeNode[];
};

type FlatNode = { id: string; name: string; status: string; color: string };
type FlatLink = { source: string; target: string; label: string };

function flatten(root: D3TreeNode): { nodes: FlatNode[]; links: FlatLink[] } {
  const nodes: FlatNode[] = [];
  const links: FlatLink[] = [];

  function linkLabel(relation: string | undefined) {
    const r = (relation || "").trim();
    if (!r) return "related";
    return r.charAt(0).toUpperCase() + r.slice(1);
  }

  function walk(n: D3TreeNode, parent?: D3TreeNode) {
    nodes.push({ id: n.name, name: n.name, status: n.status, color: n.color });
    if (parent) links.push({ source: parent.name, target: n.name, label: linkLabel(n.relation_to_parent) });
    (n.children ?? []).forEach((c) => walk(c, n));
  }
  walk(root);
  return { nodes, links };
}

export default function FamilyTree(props: { data: D3TreeNode; onNodeClick: (n: any) => void }) {
  const ref = useRef<SVGSVGElement | null>(null);

  const { nodes, links } = useMemo(() => flatten(props.data), [props.data]);

  useEffect(() => {
    const svg = d3.select(ref.current);
    svg.selectAll("*").remove();

    const width = 900;
    const height = 420;
    svg.attr("viewBox", `0 0 ${width} ${height}`);

    const nodeColor = (c: string) => (c === "green" ? "#4ade80" : c === "red" ? "#f87171" : "#9ca3af");

    const sim = d3
      .forceSimulation(nodes as any)
      .force(
        "link",
        d3
          .forceLink(links as any)
          .id((d: any) => d.id)
          .distance(100)
      )
      .force("charge", d3.forceManyBody().strength(-300))
      .force("center", d3.forceCenter(width / 2, height / 2));

    const g = svg.append("g");

    const link = g
      .append("g")
      .attr("stroke", "#94a3b8")
      .attr("stroke-opacity", 0.8)
      .selectAll("line")
      .data(links)
      .enter()
      .append("line")
      .attr("stroke-width", 1.5);

    const linkLabel = g
      .append("g")
      .selectAll("text")
      .data(links)
      .enter()
      .append("text")
      .attr("fill", "#64748b")
      .attr("font-size", 10)
      .text((d) => d.label);

    const node = g
      .append("g")
      .selectAll("circle")
      .data(nodes)
      .enter()
      .append("circle")
      .attr("r", 20)
      .attr("fill", (d) => nodeColor(d.color))
      .attr("stroke", "#0f172a")
      .attr("stroke-width", 1)
      .style("cursor", "pointer")
      .call(
        d3
          .drag<SVGCircleElement, any>()
          .on("start", (event, d) => {
            if (!event.active) sim.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
          })
          .on("drag", (event, d) => {
            d.fx = event.x;
            d.fy = event.y;
          })
          .on("end", (event, d) => {
            if (!event.active) sim.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          })
      )
      .on("click", (_, d) => props.onNodeClick(d));

    const label = g
      .append("g")
      .selectAll("text")
      .data(nodes)
      .enter()
      .append("text")
      .attr("text-anchor", "middle")
      .attr("dy", 35)
      .attr("font-size", 11)
      .attr("fill", "#0f172a")
      .text((d) => d.name);

    sim.on("tick", () => {
      link
        .attr("x1", (d: any) => (d.source as any).x)
        .attr("y1", (d: any) => (d.source as any).y)
        .attr("x2", (d: any) => (d.target as any).x)
        .attr("y2", (d: any) => (d.target as any).y);

      node.attr("cx", (d: any) => d.x).attr("cy", (d: any) => d.y);
      label.attr("x", (d: any) => d.x).attr("y", (d: any) => d.y);

      linkLabel
        .attr("x", (d: any) => (((d.source as any).x + (d.target as any).x) / 2) | 0)
        .attr("y", (d: any) => (((d.source as any).y + (d.target as any).y) / 2) | 0);
    });

    return () => {
      sim.stop();
    };
  }, [nodes, links, props]);

  return <svg ref={ref} className="w-full rounded-xl border border-slate-200 bg-white" />;
}

