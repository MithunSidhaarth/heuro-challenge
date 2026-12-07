#!/usr/bin/env python3
"""Render the parcel knowledge graph from kg_edge into PNG + JSON (no networkx)."""
import sqlite3, json, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

con = sqlite3.connect("data/processed/heuro.db"); c = con.cursor()
P = "P_118661_798"
edges = c.execute("""SELECT subject, predicate, object FROM kg_edge
                     WHERE subject=? OR object=?""", (P, P)).fetchall()
# keep the plot readable: aggregate the 31 climate edges into one node
agg, climate_n = [], 0
for s, p, o in edges:
    if p == "has_climate_observation": climate_n += 1; continue
    if p == "near" and "RailwayLine Eastern Dedicated Freight Corridor" in o:
        if any("EDFC" in x[2] for x in agg): continue
        o = "RailwayLine Eastern Dedicated Freight Corridor (EDFC)"
    if p == "owned_by":
        o = o.replace("OWN_00155_", "Owner ")
    agg.append((s, p, o))
if climate_n: agg.append((P, "has_climate_observation", f"NASA POWER daily x{climate_n} (Oct 2026)"))

nodes = sorted({n for e in agg for n in (e[0], e[2])})
N = len(nodes)
pos = {P: (0, 0)}
others = [n for n in nodes if n != P]
for i, n in enumerate(others):
    a = 2*math.pi*i/len(others)
    pos[n] = (1.55*math.cos(a), 1.15*math.sin(a))

fig, ax = plt.subplots(figsize=(17, 12))
for s, p, o in agg:
    x1, y1 = pos[s]; x2, y2 = pos[o]
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color="#888", lw=1.1, shrinkA=12, shrinkB=12,
                                connectionstyle="arc3,rad=0.08"))
    mx, my = (x1+x2)/2, (y1+y2)/2
    ax.text(mx, my+0.02, p, fontsize=7, color="#555", ha="center", rotation=0)
for n, (x, y) in pos.items():
    big = (n == P)
    ax.scatter([x], [y], s=2600 if big else 900, c="#d62828" if big else "#457b9d", zorder=3)
    label = n if len(n) <= 34 else n[:31] + "..."
    ax.text(x, y-0.085, label, fontsize=9 if big else 7.5, ha="center",
            fontweight="bold" if big else "normal")
ax.set_title("Knowledge graph: parcel P_118661_798 (Khasra 798, Khata 00155, Mataur 118661)", fontsize=13)
ax.axis("off"); plt.tight_layout()
plt.savefig("ontology/kg_parcel_P_118661_798.png", dpi=130)
json.dump([{"s": s, "p": p, "o": o} for s, p, o in agg], open("ontology/kg_parcel_P_118661_798.json", "w"), indent=1)
print(f"graph: {len(nodes)} nodes, {len(agg)} edges -> ontology/kg_parcel_P_118661_798.png/.json")
