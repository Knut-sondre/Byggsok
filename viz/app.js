/**
 * Byggsok Visual Knowledge Graph
 *
 * Interactive force-directed graph visualization of hypergraph.json
 * using D3.js force simulation with Canvas rendering.
 */

// ── Configuration ──────────────────────────────────────────────────

const NODE_COLORS = {
  law_section_pbl:   "#3b82f6",
  law_section_sak10: "#10b981",
  law_section_tek17: "#f59e0b",
  document:          "#8b5cf6",
  chapter:           "#6366f1",
  theme:             "#ec4899",
  concept:           "#14b8a6",
  court_ruling:      "#ef4444",
  circular:          "#d97706",
  law_text:          "#0ea5e9",
  regulation_text:   "#22d3ee",
  preparatory_work:  "#a78bfa",
  lov:               "#1d4ed8",
  forskrift:         "#059669",
};

const NODE_RADII = {
  lov:              10,
  forskrift:         9,
  chapter:           7,
  theme:             7,
  law_text:          6,
  regulation_text:   5,
  law_section:       4,
  concept:           4,
  court_ruling:      4,
  circular:          4,
  preparatory_work:  4,
  document:          2,
};

const EDGE_COLORS = {
  tolker:         "rgba(124, 58, 237, 0.25)",
  utfyller:       "rgba(14, 165, 233, 0.25)",
  veileder:       "rgba(16, 185, 129, 0.25)",
  "forarbeid-til":"rgba(245, 158, 11, 0.25)",
  "endret-ved":   "rgba(239, 68, 68, 0.25)",
  anvender:       "rgba(34, 211, 238, 0.25)",
  hjemmel:        "rgba(132, 204, 22, 0.25)",
  relatert:       "rgba(100, 116, 139, 0.15)",
  tema:           "rgba(236, 72, 153, 0.15)",
  begrep:         "rgba(20, 184, 166, 0.15)",
  chapter:        "rgba(71, 85, 105, 0.12)",
};

const EDGE_COLORS_HIGHLIGHT = {
  tolker:         "rgba(124, 58, 237, 0.8)",
  utfyller:       "rgba(14, 165, 233, 0.8)",
  veileder:       "rgba(16, 185, 129, 0.8)",
  "forarbeid-til":"rgba(245, 158, 11, 0.8)",
  "endret-ved":   "rgba(239, 68, 68, 0.8)",
  anvender:       "rgba(34, 211, 238, 0.8)",
  hjemmel:        "rgba(132, 204, 22, 0.8)",
  relatert:       "rgba(100, 116, 139, 0.6)",
  tema:           "rgba(236, 72, 153, 0.6)",
  begrep:         "rgba(20, 184, 166, 0.6)",
  chapter:        "rgba(71, 85, 105, 0.5)",
};

const TYPE_LABELS = {
  law_section:      "Paragraf",
  document:         "Dokument",
  chapter:          "Kapittel",
  theme:            "Tema",
  concept:          "Begrep",
  court_ruling:     "Rettspraksis",
  circular:         "Rundskriv",
  law_text:         "Lovtekst",
  regulation_text:  "Forskrifttekst",
  preparatory_work: "Forarbeid",
  lov:              "Lov",
  forskrift:        "Forskrift",
};

const LAW_LABELS = {
  pbl:   "PBL",
  sak10: "SAK10",
  tek17: "TEK17",
};

const RELATION_LABELS = {
  tolker:          "Tolker",
  utfyller:        "Utfyller",
  veileder:        "Veileder",
  "forarbeid-til": "Forarbeid",
  anvender:        "Anvender",
  hjemmel:         "Hjemmel",
  tema:            "Tema",
  begrep:          "Begrep",
  chapter:         "Kapittel",
};

// ── State ──────────────────────────────────────────────────────────

let nodes = [];
let links = [];
let nodeById = new Map();
let simulation = null;
let transform = d3.zoomIdentity;
let selectedNode = null;
let hoveredNode = null;
let neighborMap = new Map(); // nodeId → Set of neighbor nodeIds
let edgeMap = new Map();     // nodeId → array of link indices

const activeFilters = {
  laws: new Set(["pbl", "sak10", "tek17"]),
  types: new Set(Object.keys(TYPE_LABELS)),
  relations: new Set(Object.keys(RELATION_LABELS)),
};

// ── Helpers ────────────────────────────────────────────────────────

function getNodeColor(node) {
  if (node.type === "law_section") {
    return NODE_COLORS["law_section_" + (node.law || "pbl")] || NODE_COLORS.law_section_pbl;
  }
  return NODE_COLORS[node.type] || "#64748b";
}

function getNodeRadius(node) {
  return NODE_RADII[node.type] || 3;
}

function getNodeLabel(node) {
  if (node.type === "law_section") return node.label || node.id;
  if (node.title) return node.title;
  if (node.label) return node.label;
  if (node.short_title) return node.short_title;
  return node.id;
}

function getNodeDisplayType(node) {
  const base = TYPE_LABELS[node.type] || node.type;
  if (node.type === "law_section" && node.law) {
    return base + " (" + LAW_LABELS[node.law] + ")";
  }
  return base;
}

function isNodeVisible(node) {
  if (!activeFilters.types.has(node.type)) return false;
  if (node.law && !activeFilters.laws.has(node.law)) return false;
  return true;
}

function isLinkVisible(link) {
  const rel = link._relation;
  if (rel && !activeFilters.relations.has(rel)) return false;
  const s = typeof link.source === "object" ? link.source : nodeById.get(link.source);
  const t = typeof link.target === "object" ? link.target : nodeById.get(link.target);
  if (!s || !t) return false;
  return isNodeVisible(s) && isNodeVisible(t);
}

// Build adjacency index for fast neighbor lookup
function buildAdjacency() {
  neighborMap.clear();
  edgeMap.clear();
  for (let i = 0; i < links.length; i++) {
    const link = links[i];
    const sId = typeof link.source === "object" ? link.source.id : link.source;
    const tId = typeof link.target === "object" ? link.target.id : link.target;

    if (!neighborMap.has(sId)) neighborMap.set(sId, new Set());
    if (!neighborMap.has(tId)) neighborMap.set(tId, new Set());
    neighborMap.get(sId).add(tId);
    neighborMap.get(tId).add(sId);

    if (!edgeMap.has(sId)) edgeMap.set(sId, []);
    if (!edgeMap.has(tId)) edgeMap.set(tId, []);
    edgeMap.get(sId).push(i);
    edgeMap.get(tId).push(i);
  }
}

// ── Load & Build ───────────────────────────────────────────────────

async function loadHypergraph() {
  updateLoading("Henter hypergraph.json...");
  const resp = await fetch("../hypergraph.json");
  if (!resp.ok) throw new Error("Kunne ikke laste hypergraph.json: " + resp.status);
  return await resp.json();
}

function buildGraph(rawData) {
  updateLoading("Bygger graf fra hypergraf...");

  const nodeSet = new Set();
  nodes = [];
  links = [];

  // Create nodes
  for (const raw of rawData.nodes) {
    const node = {
      id: raw.id,
      type: raw.type,
      law: raw.law || null,
      label: getNodeLabel(raw),
      radius: getNodeRadius(raw),
      color: getNodeColor(raw),
      _data: raw,
    };

    // Initial position: cluster by law
    if (node.type === "law_section" || node.type === "chapter") {
      const law = node.law || "pbl";
      const angle = law === "pbl" ? 0 : law === "sak10" ? (2 * Math.PI / 3) : (4 * Math.PI / 3);
      const r = 100 + Math.random() * 300;
      node.x = Math.cos(angle) * r + (Math.random() - 0.5) * 80;
      node.y = Math.sin(angle) * r + (Math.random() - 0.5) * 80;
    } else if (node.type === "theme" || node.type === "concept") {
      const angle = Math.random() * 2 * Math.PI;
      const r = 400 + Math.random() * 100;
      node.x = Math.cos(angle) * r;
      node.y = Math.sin(angle) * r;
    } else {
      node.x = (Math.random() - 0.5) * 600;
      node.y = (Math.random() - 0.5) * 600;
    }

    nodes.push(node);
    nodeSet.add(node.id);
    nodeById.set(node.id, node);
  }

  // Create edges from hyperedges
  for (const he of rawData.hyperedges) {
    const docId = he.document;
    if (!nodeSet.has(docId)) continue;

    if (he.sections) {
      for (const sec of he.sections) {
        if (!nodeSet.has(sec.id)) continue;
        links.push({
          source: docId,
          target: sec.id,
          _relation: sec.relation || "relatert",
        });
      }
    }
    if (he.themes) {
      for (const themeId of he.themes) {
        if (!nodeSet.has(themeId)) continue;
        links.push({ source: docId, target: themeId, _relation: "tema" });
      }
    }
    if (he.concepts) {
      for (const conceptId of he.concepts) {
        if (!nodeSet.has(conceptId)) continue;
        links.push({ source: docId, target: conceptId, _relation: "begrep" });
      }
    }
  }

  // Chapter → section edges
  for (const raw of rawData.nodes) {
    if (raw.type === "chapter" && raw.sections) {
      for (const secId of raw.sections) {
        if (!nodeSet.has(secId)) continue;
        links.push({ source: raw.id, target: secId, _relation: "chapter" });
      }
    }
  }

  buildAdjacency();

  updateLoading("Graf bygget: " + nodes.length + " noder, " + links.length + " kanter.");
  return links.length;
}

// ── D3 Force Simulation ────────────────────────────────────────────

function initSimulation() {
  updateLoading("Starter force-directed layout...");

  simulation = d3.forceSimulation(nodes)
    .force("link", d3.forceLink(links)
      .id(d => d.id)
      .distance(d => {
        // Shorter links for chapter→section, longer for loose concepts
        if (d._relation === "chapter") return 30;
        if (d._relation === "tolker" || d._relation === "utfyller") return 60;
        return 80;
      })
      .strength(d => {
        if (d._relation === "chapter") return 0.8;
        if (d._relation === "tolker" || d._relation === "utfyller") return 0.3;
        return 0.1;
      })
    )
    .force("charge", d3.forceManyBody()
      .strength(d => {
        // Larger nodes repel more
        if (d.type === "chapter" || d.type === "theme") return -120;
        if (d.type === "law_section") return -40;
        if (d.type === "document") return -15;
        return -30;
      })
    )
    .force("center", d3.forceCenter(0, 0).strength(0.05))
    .force("collide", d3.forceCollide()
      .radius(d => d.radius + 2)
      .strength(0.5)
    )
    // Cluster by law using x/y positioning forces
    .force("x", d3.forceX()
      .x(d => {
        if (d.law === "pbl") return -200;
        if (d.law === "sak10") return 200;
        if (d.law === "tek17") return 0;
        return 0;
      })
      .strength(d => d.law ? 0.03 : 0)
    )
    .force("y", d3.forceY()
      .y(d => {
        if (d.law === "pbl") return 0;
        if (d.law === "sak10") return -200;
        if (d.law === "tek17") return 200;
        return 0;
      })
      .strength(d => d.law ? 0.03 : 0)
    )
    .alphaDecay(0.02)
    .velocityDecay(0.4);

  // Let simulation run and render each tick
  simulation.on("tick", render);

  // After stabilization, rebuild adjacency (links are now objects)
  simulation.on("end", () => {
    buildAdjacency();
    updateLoading("");
    document.getElementById("loading").classList.add("hidden");
  });

  // Cool down faster: run 200 ticks immediately
  updateLoading("Beregner layout...");
  simulation.alpha(1).restart();
}

// ── Canvas Rendering ───────────────────────────────────────────────

let canvas, ctx;
let width, height, dpr;

function initCanvas() {
  canvas = document.getElementById("graph-canvas");
  ctx = canvas.getContext("2d");
  dpr = window.devicePixelRatio || 1;

  function resize() {
    const rect = canvas.parentElement.getBoundingClientRect();
    width = rect.width;
    height = rect.height;
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    canvas.style.width = width + "px";
    canvas.style.height = height + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    render();
  }

  resize();
  window.addEventListener("resize", resize);

  // Zoom & pan
  const zoom = d3.zoom()
    .scaleExtent([0.05, 10])
    .on("zoom", (event) => {
      transform = event.transform;
      render();
    });

  d3.select(canvas).call(zoom);

  // Mouse interaction
  canvas.addEventListener("mousemove", onMouseMove);
  canvas.addEventListener("click", onClick);

  // Initial transform: center
  const initialTransform = d3.zoomIdentity.translate(width / 2, height / 2).scale(0.8);
  d3.select(canvas).call(zoom.transform, initialTransform);
  transform = initialTransform;
}

function render() {
  if (!ctx) return;

  ctx.save();
  ctx.clearRect(0, 0, width, height);
  ctx.translate(transform.x, transform.y);
  ctx.scale(transform.k, transform.k);

  const active = hoveredNode || selectedNode;
  const activeNeighbors = active ? (neighborMap.get(active.id) || new Set()) : null;

  // Draw edges
  for (const link of links) {
    if (!isLinkVisible(link)) continue;

    const s = link.source;
    const t = link.target;

    // Dim edges not connected to active node
    if (active) {
      const sId = s.id;
      const tId = t.id;
      if (sId !== active.id && tId !== active.id) continue;
      ctx.strokeStyle = EDGE_COLORS_HIGHLIGHT[link._relation] || "rgba(148, 163, 184, 0.6)";
    } else {
      ctx.strokeStyle = EDGE_COLORS[link._relation] || "rgba(71, 85, 105, 0.12)";
    }

    ctx.lineWidth = active ? 0.8 : 0.4;
    ctx.beginPath();
    ctx.moveTo(s.x, s.y);
    ctx.lineTo(t.x, t.y);
    ctx.stroke();
  }

  // Draw nodes
  for (const node of nodes) {
    if (!isNodeVisible(node)) continue;

    let alpha = 1;
    let r = node.radius;
    let showLabel = false;

    if (active) {
      if (node === active) {
        r = node.radius * 1.5;
        showLabel = true;
      } else if (activeNeighbors && activeNeighbors.has(node.id)) {
        alpha = 0.9;
        showLabel = transform.k > 0.8;
      } else {
        alpha = 0.08;
      }
    } else {
      // Show labels at higher zoom
      showLabel = transform.k > 1.5 || (transform.k > 0.8 && node.radius >= 6);
    }

    ctx.globalAlpha = alpha;
    ctx.fillStyle = node.color;
    ctx.beginPath();
    ctx.arc(node.x, node.y, r, 0, 2 * Math.PI);
    ctx.fill();

    // Label
    if (showLabel && node.label) {
      ctx.fillStyle = "#e2e8f0";
      ctx.font = (node.radius >= 6 ? "bold " : "") + "10px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillText(node.label, node.x, node.y + r + 3);
    }

    ctx.globalAlpha = 1;
  }

  ctx.restore();
}

// ── Mouse Interaction ──────────────────────────────────────────────

function screenToWorld(sx, sy) {
  return [
    (sx - transform.x) / transform.k,
    (sy - transform.y) / transform.k,
  ];
}

function findNodeAt(sx, sy) {
  const [wx, wy] = screenToWorld(sx, sy);
  const hitRadius = 8 / transform.k; // Scale-adjusted hit area

  let closest = null;
  let closestDist = Infinity;

  for (const node of nodes) {
    if (!isNodeVisible(node)) continue;
    const dx = node.x - wx;
    const dy = node.y - wy;
    const dist = Math.sqrt(dx * dx + dy * dy);
    const threshold = Math.max(node.radius, hitRadius);
    if (dist < threshold && dist < closestDist) {
      closest = node;
      closestDist = dist;
    }
  }
  return closest;
}

function onMouseMove(e) {
  const rect = canvas.getBoundingClientRect();
  const node = findNodeAt(e.clientX - rect.left, e.clientY - rect.top);

  if (node !== hoveredNode) {
    hoveredNode = node;
    canvas.style.cursor = node ? "pointer" : "default";
    render();
  }
}

function onClick(e) {
  const rect = canvas.getBoundingClientRect();
  const node = findNodeAt(e.clientX - rect.left, e.clientY - rect.top);

  if (node) {
    selectedNode = node;
    showDetail(node);
    render();
  } else {
    selectedNode = null;
    hideDetail();
    render();
  }
}

// ── UI: Filters ────────────────────────────────────────────────────

function initFilters() {
  const lawContainer = document.getElementById("law-filters");
  const lawCounts = { pbl: 0, sak10: 0, tek17: 0 };
  for (const node of nodes) {
    if (node.law && lawCounts[node.law] !== undefined) {
      lawCounts[node.law]++;
    }
  }

  for (const [law, label] of Object.entries(LAW_LABELS)) {
    const chip = document.createElement("button");
    chip.className = "chip active";
    chip.innerHTML =
      '<span class="dot" style="background:' + NODE_COLORS["law_section_" + law] + '"></span>' +
      label + ' <span class="count">' + (lawCounts[law] || 0) + "</span>";
    chip.addEventListener("click", () => {
      if (activeFilters.laws.has(law)) {
        activeFilters.laws.delete(law);
        chip.classList.remove("active");
      } else {
        activeFilters.laws.add(law);
        chip.classList.add("active");
      }
      updateVisibleCount();
      render();
    });
    lawContainer.appendChild(chip);
  }

  const typeContainer = document.getElementById("type-filters");
  const typeCounts = {};
  for (const node of nodes) {
    typeCounts[node.type] = (typeCounts[node.type] || 0) + 1;
  }

  for (const [type, label] of Object.entries(TYPE_LABELS)) {
    const count = typeCounts[type] || 0;
    if (count === 0) continue;
    const chip = document.createElement("button");
    chip.className = "chip active";
    const color = type === "law_section" ? "#3b82f6" : (NODE_COLORS[type] || "#64748b");
    chip.innerHTML =
      '<span class="dot" style="background:' + color + '"></span>' +
      label + ' <span class="count">' + count + "</span>";
    chip.addEventListener("click", () => {
      if (activeFilters.types.has(type)) {
        activeFilters.types.delete(type);
        chip.classList.remove("active");
      } else {
        activeFilters.types.add(type);
        chip.classList.add("active");
      }
      updateVisibleCount();
      render();
    });
    typeContainer.appendChild(chip);
  }

  const relationContainer = document.getElementById("relation-filters");
  const relCounts = {};
  for (const link of links) {
    if (link._relation) relCounts[link._relation] = (relCounts[link._relation] || 0) + 1;
  }

  for (const [rel, label] of Object.entries(RELATION_LABELS)) {
    const count = relCounts[rel] || 0;
    if (count === 0) continue;
    const chip = document.createElement("button");
    chip.className = "chip active";
    const color = EDGE_COLORS_HIGHLIGHT[rel] || "#64748b";
    chip.innerHTML =
      '<span class="dot" style="background:' + color.replace(/[\d.]+\)$/, "1)") + '"></span>' +
      label + ' <span class="count">' + count + "</span>";
    chip.addEventListener("click", () => {
      if (activeFilters.relations.has(rel)) {
        activeFilters.relations.delete(rel);
        chip.classList.remove("active");
      } else {
        activeFilters.relations.add(rel);
        chip.classList.add("active");
      }
      updateVisibleCount();
      render();
    });
    relationContainer.appendChild(chip);
  }
}

// ── UI: Search ─────────────────────────────────────────────────────

function initSearch() {
  const input = document.getElementById("search-input");
  const results = document.getElementById("search-results");

  input.addEventListener("input", () => {
    const query = input.value.trim().toLowerCase();
    if (query.length < 2) {
      results.classList.remove("visible");
      results.innerHTML = "";
      return;
    }

    const matches = [];
    for (const node of nodes) {
      const label = (node.label || "").toLowerCase();
      const id = node.id.toLowerCase();
      if (label.includes(query) || id.includes(query)) {
        matches.push(node);
      }
    }

    matches.sort((a, b) => {
      const aLabel = (a.label || "").toLowerCase();
      const bLabel = (b.label || "").toLowerCase();
      const aPrefix = aLabel.startsWith(query) ? 0 : 1;
      const bPrefix = bLabel.startsWith(query) ? 0 : 1;
      if (aPrefix !== bPrefix) return aPrefix - bPrefix;
      // Prioritize non-document types
      const aScore = a.type === "document" ? 1 : 0;
      const bScore = b.type === "document" ? 1 : 0;
      if (aScore !== bScore) return aScore - bScore;
      return aLabel.localeCompare(bLabel);
    });

    results.innerHTML = "";
    for (const match of matches.slice(0, 20)) {
      const item = document.createElement("div");
      item.className = "search-result";
      const typeLabel = TYPE_LABELS[match.type] || match.type;
      item.innerHTML =
        '<span class="badge" style="background:' + match.color + '22; color:' + match.color + '">' +
        typeLabel + "</span>" +
        '<span>' + escapeHtml(match.label || match.id) + "</span>";
      item.addEventListener("click", () => {
        focusNode(match);
        results.classList.remove("visible");
        input.value = match.label || match.id;
      });
      results.appendChild(item);
    }
    results.classList.add("visible");
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest("#search-container")) {
      results.classList.remove("visible");
    }
  });
}

function focusNode(node) {
  selectedNode = node;
  showDetail(node);

  // Animate camera to node
  const targetTransform = d3.zoomIdentity
    .translate(width / 2, height / 2)
    .scale(2.5)
    .translate(-node.x, -node.y);

  d3.select(canvas)
    .transition()
    .duration(500)
    .call(
      d3.zoom().scaleExtent([0.05, 10]).on("zoom", (event) => {
        transform = event.transform;
        render();
      }).transform,
      targetTransform
    );
}

// ── UI: Detail Panel ───────────────────────────────────────────────

function showDetail(node) {
  const panel = document.getElementById("detail-panel");
  const content = document.getElementById("detail-content");
  const data = node._data;
  if (!data) return;

  let html = "";

  const color = node.color;
  html += '<div class="detail-type"><span class="dot" style="background:' + color + '"></span>' +
    getNodeDisplayType(data) + "</div>";
  html += "<h2>" + escapeHtml(getNodeLabel(data)) + "</h2>";

  // ID
  html += '<div class="detail-section"><h4>ID</h4><p style="font-family:monospace;font-size:12px;color:var(--text-muted)">' +
    escapeHtml(data.id) + "</p></div>";

  if (data.summary) {
    html += '<div class="detail-section"><h4>Sammendrag</h4><p>' +
      escapeHtml(data.summary) + "</p></div>";
  } else if (data.text_snippet) {
    const snippet = data.text_snippet.substring(0, 300) + (data.text_snippet.length > 300 ? "..." : "");
    html += '<div class="detail-section"><h4>Utdrag</h4><p style="font-size:12px;color:var(--text-muted)">' +
      escapeHtml(snippet) + "</p></div>";
  }

  if (data.description) {
    html += '<div class="detail-section"><h4>Beskrivelse</h4><p>' +
      escapeHtml(data.description) + "</p></div>";
  }

  if (data.source) {
    html += '<div class="detail-section"><h4>Kilde</h4><p><a href="' +
      escapeHtml(data.source) + '" target="_blank" rel="noopener">' +
      escapeHtml(data.source_name || "Lenke") + " &rarr;</a></p></div>";
  }

  if (data.date) {
    html += '<div class="detail-section"><h4>Dato</h4><p>' +
      escapeHtml(data.date) + "</p></div>";
  }

  if (data.status) {
    html += '<div class="detail-section"><h4>Status</h4><p>' +
      escapeHtml(data.status) + "</p></div>";
  }

  // Connections
  const neighbors = neighborMap.get(node.id);
  if (neighbors && neighbors.size > 0) {
    html += '<div class="detail-section"><h4>Forbindelser (' + neighbors.size + ')</h4>';
    html += '<ul class="detail-connections">';

    // Group by relation
    const grouped = {};
    for (const nId of neighbors) {
      const n = nodeById.get(nId);
      if (!n) continue;

      // Find relation type from links
      let rel = "relatert";
      const indices = edgeMap.get(node.id) || [];
      for (const idx of indices) {
        const link = links[idx];
        const sId = typeof link.source === "object" ? link.source.id : link.source;
        const tId = typeof link.target === "object" ? link.target.id : link.target;
        if ((sId === node.id && tId === nId) || (tId === node.id && sId === nId)) {
          rel = link._relation || "relatert";
          break;
        }
      }

      if (!grouped[rel]) grouped[rel] = [];
      grouped[rel].push(n);
    }

    for (const [rel, items] of Object.entries(grouped)) {
      for (const item of items.slice(0, 15)) {
        html += '<li data-node="' + escapeHtml(item.id) + '">' +
          '<span class="relation-tag">' + (RELATION_LABELS[rel] || rel) + "</span>" +
          escapeHtml(item.label || item.id) +
          "</li>";
      }
      if (items.length > 15) {
        html += '<li style="color:var(--text-muted)">... og ' + (items.length - 15) + " til</li>";
      }
    }

    html += "</ul></div>";
  }

  content.innerHTML = html;
  panel.classList.add("visible");

  content.querySelectorAll("[data-node]").forEach((el) => {
    el.addEventListener("click", () => {
      const target = nodeById.get(el.dataset.node);
      if (target) focusNode(target);
    });
  });
}

function hideDetail() {
  document.getElementById("detail-panel").classList.remove("visible");
}

// ── UI: Legend ──────────────────────────────────────────────────────

function initLegend() {
  const container = document.getElementById("legend-items");
  const items = [
    ["PBL paragraf", NODE_COLORS.law_section_pbl],
    ["SAK10 paragraf", NODE_COLORS.law_section_sak10],
    ["TEK17 paragraf", NODE_COLORS.law_section_tek17],
    ["Dokument", NODE_COLORS.document],
    ["Kapittel", NODE_COLORS.chapter],
    ["Tema", NODE_COLORS.theme],
    ["Begrep", NODE_COLORS.concept],
    ["Rettspraksis", NODE_COLORS.court_ruling],
    ["Rundskriv", NODE_COLORS.circular],
  ];

  container.innerHTML = items.map(([label, color]) =>
    '<div class="legend-item"><span class="legend-dot" style="background:' + color + '"></span>' +
    label + "</div>"
  ).join("");
}

// ── UI: Stats & Toolbar ────────────────────────────────────────────

function updateStats(edgeCount) {
  document.getElementById("stats-nodes").textContent = nodes.length + " noder";
  document.getElementById("stats-edges").textContent = edgeCount + " kanter";
  updateVisibleCount();
}

function updateVisibleCount() {
  let visible = 0;
  for (const node of nodes) {
    if (isNodeVisible(node)) visible++;
  }
  document.getElementById("stats-visible").textContent = visible + " synlige";
}

function initToolbar() {
  const zoomBehavior = d3.zoom()
    .scaleExtent([0.05, 10])
    .on("zoom", (event) => {
      transform = event.transform;
      render();
    });

  d3.select(canvas).call(zoomBehavior);

  document.getElementById("btn-zoom-in").addEventListener("click", () => {
    d3.select(canvas).transition().duration(200).call(zoomBehavior.scaleBy, 1.5);
  });

  document.getElementById("btn-zoom-out").addEventListener("click", () => {
    d3.select(canvas).transition().duration(200).call(zoomBehavior.scaleBy, 0.67);
  });

  document.getElementById("btn-reset").addEventListener("click", () => {
    selectedNode = null;
    hoveredNode = null;
    hideDetail();
    const resetTransform = d3.zoomIdentity.translate(width / 2, height / 2).scale(0.8);
    d3.select(canvas).transition().duration(300).call(zoomBehavior.transform, resetTransform);
  });

  document.getElementById("btn-layout").addEventListener("click", () => {
    if (simulation) {
      simulation.alpha(0.8).restart();
    }
  });

  document.getElementById("close-detail").addEventListener("click", () => {
    selectedNode = null;
    hideDetail();
    render();
  });
}

// ── Utilities ──────────────────────────────────────────────────────

function updateLoading(msg) {
  const el = document.getElementById("loading-status");
  if (el) el.textContent = msg;
}

function escapeHtml(text) {
  if (!text) return "";
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// ── Main ───────────────────────────────────────────────────────────

async function main() {
  try {
    const rawData = await loadHypergraph();
    const edgeCount = buildGraph(rawData);

    initCanvas();
    initSimulation();
    initFilters();
    initSearch();
    initLegend();
    initToolbar();
    updateStats(edgeCount);

    // Hide loading after simulation warms up (it keeps running in background)
    setTimeout(() => {
      document.getElementById("loading").classList.add("hidden");
    }, 3000);

  } catch (err) {
    console.error(err);
    updateLoading("Feil: " + err.message);
  }
}

main();
