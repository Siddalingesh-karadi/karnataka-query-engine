(() => {
  const POS = {
    bidar: [485, 55],
    kalaburagi: [435, 130],
    vijayapura: [290, 145],
    yadgir: [450, 210],
    belagavi: [125, 225],
    bagalkot: [250, 225],
    raichur: [420, 285],
    dharwad: [155, 315],
    gadag: [240, 305],
    koppal: [330, 315],
    ballari: [425, 375],
    vijayanagara: [330, 395],
    uttara_kannada: [85, 390],
    haveri: [195, 390],
    davanagere: [265, 455],
    shivamogga: [155, 470],
    chitradurga: [365, 470],
    udupi: [85, 535],
    chikkamagaluru: [205, 545],
    tumakuru: [380, 550],
    chikkaballapura: [500, 520],
    kolar: [570, 585],
    bengaluru_rural: [480, 595],
    bengaluru_urban: [520, 665],
    bengaluru_south: [405, 655],
    dakshina_kannada: [105, 625],
    hassan: [245, 615],
    mandya: [335, 665],
    kodagu: [165, 700],
    mysuru: [255, 730],
    chamarajanagar: [365, 755],
  };

  const HEX_R = 40;
  const HEX_TILES = {
    bidar: [4, 0],
    vijayapura: [3, 1],
    kalaburagi: [4, 1],
    belagavi: [1, 2],
    bagalkot: [2, 2],
    raichur: [3, 2],
    yadgir: [4, 2],
    uttara_kannada: [0, 3],
    dharwad: [1, 3],
    gadag: [2, 3],
    koppal: [3, 3],
    ballari: [4, 3],
    udupi: [0, 4],
    haveri: [1, 4],
    davanagere: [2, 4],
    vijayanagara: [3, 4],
    shivamogga: [1, 5],
    chikkamagaluru: [2, 5],
    chitradurga: [3, 5],
    tumakuru: [4, 5],
    chikkaballapura: [5, 5],
    dakshina_kannada: [1, 6],
    hassan: [2, 6],
    mandya: [3, 6],
    bengaluru_south: [4, 6],
    bengaluru_rural: [5, 6],
    kolar: [6, 6],
    kodagu: [1, 7],
    mysuru: [2, 7],
    chamarajanagar: [3, 7],
    bengaluru_urban: [4, 7],
  };

  function getPos(id) {
    if (state.mapMode === "mosaic") {
      const [col, row] = HEX_TILES[id];
      return [
        105 + col * 73 + (row % 2 ? 36.5 : 0),
        155 + row * 64,
      ];
    }
    return POS[id];
  }

  function hexPoints(cx, cy, radius) {
    const pts = [];
    for (let k = 0; k < 6; k++) {
      const ang = (Math.PI / 6) + (k * Math.PI) / 3;
      pts.push(`${(cx + radius * Math.cos(ang)).toFixed(1)},${(cy + radius * Math.sin(ang)).toFixed(1)}`);
    }
    return pts.join(" ");
  }

  function tileLabelLines(district) {
    const special = {
      uttara_kannada: ["Uttara", "Kannada"],
      dakshina_kannada: ["Dakshina", "Kannada"],
      bengaluru_south: ["Bengaluru", "South"],
      bengaluru_rural: ["Bengaluru", "Rural"],
      bengaluru_urban: ["Bengaluru", "Urban"],
      chikkaballapura: ["Chikka-", "ballapura"],
      chikkamagaluru: ["Chikka-", "magaluru"],
      chamarajanagar: ["Chamara-", "janagar"],
      vijayanagara: ["Vijaya-", "nagara"],
      chitradurga: ["Chitra-", "durga"],
      vijayapura: ["Vijaya-", "pura"],
      davanagere: ["Davana-", "gere"],
      kalaburagi: ["Kala-", "buragi"],
      shivamogga: ["Shiva-", "mogga"],
    };
    return special[district.id] || [district.label];
  }

  const RULE_TEMPLATES = {
    adjacent: {
      args: [
        { label: "First District", type: "district", defaultVar: "X" },
        { label: "Second District", type: "district", defaultVar: "Y" },
      ],
      defaults: ["shivamogga", "__VAR__"],
    },
    route: {
      args: [
        { label: "Start District", type: "district", strict: true },
        { label: "End District", type: "district", strict: true },
        { label: "Route Variable", type: "var", defaultVar: "P" },
      ],
      defaults: ["bidar", "chamarajanagar", "P"],
    },
    common_neighbour: {
      args: [
        { label: "District 1", type: "district", defaultVar: "X" },
        { label: "District 2", type: "district", defaultVar: "Y" },
        { label: "Shared Neighbour", type: "district", defaultVar: "Z" },
      ],
      defaults: ["udupi", "haveri", "__VAR__"],
    },
    two_hops: {
      args: [
        { label: "From District", type: "district", defaultVar: "X" },
        { label: "To District", type: "district", defaultVar: "Y" },
      ],
      defaults: ["udupi", "hassan"],
    },
    same_division: {
      args: [
        { label: "District 1", type: "district", defaultVar: "X" },
        { label: "District 2", type: "district", defaultVar: "Y" },
      ],
      defaults: ["mysuru", "__VAR__"],
    },
    inter_division_border: {
      args: [
        { label: "District 1", type: "district", defaultVar: "X" },
        { label: "District 2", type: "district", defaultVar: "Y" },
      ],
      defaults: ["udupi", "__VAR__"],
    },
    coastal_district: {
      args: [{ label: "District", type: "district", defaultVar: "X" }],
      defaults: ["__VAR__"],
    },
    landlocked: {
      args: [{ label: "District", type: "district", defaultVar: "X" }],
      defaults: ["__VAR__"],
    },
    in_division: {
      args: [
        { label: "District", type: "district", defaultVar: "D" },
        { label: "Division", type: "division", defaultVar: "Div" },
      ],
      defaults: ["__VAR__", "belagavi"],
    },
  };

  const EXAMPLES = [
    "route(bidar, chamarajanagar, P)",
    "adjacent(shivamogga, X)",
    "adjacent(hassan, X), coastal_district(X)",
    "common_neighbour(udupi, haveri, Z)",
    "two_hops(udupi, hassan)",
    "inter_division_border(udupi, Y)",
    "landlocked(bengaluru_south)",
  ];

  const $ = (id) => document.getElementById(id);
  const SVG_NS = "http://www.w3.org/2000/svg";

  const state = {
    graph: null,
    mapMode: "network",
    districts: [],
    districtById: {},
    divisions: [],
    adjacency: {},
    nodes: {},
    edges: {},
    lastHighlights: null,
    selectedDistrict: null,
    view: { scale: 1, tx: 0, ty: 0 },
    route: { paths: [], activeIdx: 0, step: 0, timer: null },
    proof: { tree: null, flatSteps: [], stepIdx: -1, timer: null, allExpanded: true },
    history: [],
  };

  function svgEl(tag, attrs = {}, parent = null) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      el.setAttribute(k, v);
    }
    if (parent) parent.appendChild(el);
    return el;
  }

  // ---------- THEME ----------
  function initTheme() {
    const saved = localStorage.getItem("kqe_theme");
    const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    applyTheme(saved || (prefersDark ? "dark" : "light"));

    $("theme-toggle").addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
      localStorage.setItem("kqe_theme", next);
    });
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    const isDark = theme === "dark";
    $("theme-toggle").setAttribute("aria-pressed", String(isDark));
    $("theme-icon").textContent = isDark ? "\u2600" : "\u263E";
    $("theme-label").textContent = isDark ? "Light mode" : "Dark mode";
  }

  // ---------- ZOOM & PAN ----------
  function applyTransform() {
    const { scale, tx, ty } = state.view;
    $("viewport-group").setAttribute("transform", `translate(${tx.toFixed(1)} ${ty.toFixed(1)}) scale(${scale.toFixed(3)})`);
    $("zoom-readout").textContent = `${Math.round(scale * 100)}%`;
  }

  function zoomBy(factor, cx = 320, cy = 400) {
    const nextScale = Math.min(2.8, Math.max(0.7, state.view.scale * factor));
    const ratio = nextScale / state.view.scale;
    state.view.tx = cx - (cx - state.view.tx) * ratio;
    state.view.ty = cy - (cy - state.view.ty) * ratio;
    state.view.scale = nextScale;
    applyTransform();
  }

  function resetView() {
    state.view = { scale: 1, tx: 0, ty: 0 };
    applyTransform();
  }

  function initMapPanZoom() {
    const svg = $("map");
    $("zoom-in").addEventListener("click", () => zoomBy(1.2));
    $("zoom-out").addEventListener("click", () => zoomBy(1 / 1.2));
    $("zoom-reset").addEventListener("click", resetView);

    svg.addEventListener("wheel", (e) => {
      e.preventDefault();
      const rect = svg.getBoundingClientRect();
      const cx = ((e.clientX - rect.left) / rect.width) * 640;
      const cy = ((e.clientY - rect.top) / rect.height) * 800;
      zoomBy(e.deltaY < 0 ? 1.12 : 1 / 1.12, cx, cy);
    }, { passive: false });

    let dragging = false;
    let moved = false;
    let startX = 0;
    let startY = 0;
    let startTx = 0;
    let startTy = 0;

    svg.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".node-group")) return;
      dragging = true;
      moved = false;
      startX = e.clientX;
      startY = e.clientY;
      startTx = state.view.tx;
      startTy = state.view.ty;
      svg.classList.add("panning");
      svg.setPointerCapture(e.pointerId);
    });

    svg.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      const rect = svg.getBoundingClientRect();
      const dx = ((e.clientX - startX) / rect.width) * 640;
      const dy = ((e.clientY - startY) / rect.height) * 800;
      if (Math.abs(dx) > 2 || Math.abs(dy) > 2) moved = true;
      if (moved) {
        state.view.tx = startTx + dx;
        state.view.ty = startTy + dy;
        applyTransform();
      }
    });

    function endPan(e) {
      if (!dragging) return;
      dragging = false;
      svg.classList.remove("panning");
      try { svg.releasePointerCapture(e.pointerId); } catch (_) {}
    }

    svg.addEventListener("pointerup", endPan);
    svg.addEventListener("pointercancel", endPan);
  }

  // ---------- MAP RENDERING & INTERACTION ----------
  function edgeKey(a, b) {
    return [a, b].sort().join("--");
  }

  function shortLabel(district) {
    if (district.id === "bengaluru_south") return "B'luru South";
    if (district.id === "bengaluru_rural") return "B'luru Rural";
    if (district.id === "bengaluru_urban") return "B'luru Urban";
    if (district.id === "chikkaballapura") return "Chikkaballapur";
    if (district.id === "chikkamagaluru") return "Chikkamagaluru";
    if (district.id === "dakshina_kannada") return "D. Kannada";
    if (district.id === "uttara_kannada") return "U. Kannada";
    return district.label;
  }

  function showTooltip(district, evt) {
    const tip = $("map-tooltip");
    const stageRect = $("map-stage").getBoundingClientRect();
    const neighbours = (state.adjacency[district.id] || []).length;
    tip.innerHTML = `<strong>${district.label}</strong><br>${capitalise(district.division)} division &middot; ${district.coastal ? "Coastal" : "Landlocked"}<br>${neighbours} bordering district(s)`;
    tip.hidden = false;

    const x = Math.min(stageRect.width - 210, Math.max(8, evt.clientX - stageRect.left + 12));
    const y = Math.min(stageRect.height - 76, Math.max(8, evt.clientY - stageRect.top - 14));
    tip.style.left = `${x}px`;
    tip.style.top = `${y}px`;
  }

  function hideTooltip() {
    $("map-tooltip").hidden = true;
  }

  function capitalise(s) {
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  function renderInspector(district) {
    state.selectedDistrict = district.id;
    const neighbours = (state.adjacency[district.id] || [])
      .map((id) => state.districtById[id]?.label || id)
      .sort()
      .join(", ");

    $("inspector").innerHTML = `
      <div>
        <strong>${district.label}</strong> (<code>${district.id}</code>)
        &middot; ${capitalise(district.division)} division
        &middot; ${district.coastal ? "Coastal" : "Landlocked"}
        <div class="muted">Borders: ${neighbours}</div>
      </div>
      <div class="inspector-actions">
        <button type="button" class="btn btn-sm btn-primary" data-act="neighbours">Neighbours</button>
        <button type="button" class="btn btn-sm" data-act="route-start">Route from here</button>
        <button type="button" class="btn btn-sm" data-act="route-end">Route to here</button>
      </div>
    `;

    $("inspector").querySelector('[data-act="neighbours"]').addEventListener("click", () => {
      setBuilderAndRun("adjacent", [district.id, "__VAR__"]);
    });
    $("inspector").querySelector('[data-act="route-start"]').addEventListener("click", () => {
      const end = district.id === "chamarajanagar" ? "bidar" : "chamarajanagar";
      setBuilderValues("route", [district.id, end, "P"]);
    });
    $("inspector").querySelector('[data-act="route-end"]').addEventListener("click", () => {
      const start = district.id === "bidar" ? "mysuru" : "bidar";
      setBuilderValues("route", [start, district.id, "P"]);
    });
  }

  function renderMap(graph) {
    state.graph = graph;
    state.districts = graph.districts;
    state.divisions = graph.divisions;
    state.districtById = Object.fromEntries(graph.districts.map((d) => [d.id, d]));
    state.adjacency = {};
    state.nodes = {};
    state.edges = {};
    for (const d of graph.districts) state.adjacency[d.id] = [];

    const edgesLayer = $("edges-layer");
    const nodesLayer = $("nodes-layer");
    edgesLayer.innerHTML = "";
    nodesLayer.innerHTML = "";

    for (const [a, b] of graph.borders) {
      state.adjacency[a].push(b);
      state.adjacency[b].push(a);
      if (state.mapMode === "network") {
        const [x1, y1] = getPos(a);
        const [x2, y2] = getPos(b);
        state.edges[edgeKey(a, b)] = svgEl("line", {
          x1, y1, x2, y2,
          class: "edge",
          "data-edge": edgeKey(a, b),
        }, edgesLayer);
      }
    }

    for (const d of graph.districts) {
      const [x, y] = getPos(d.id);
      const g = svgEl("g", {
        class: "node-group",
        "data-id": d.id,
        "data-division": d.division,
        tabindex: "0",
        role: "button",
        "aria-label": `${d.label}, ${d.division} division, ${d.coastal ? "coastal" : "landlocked"}. Click to query neighbours.`,
      }, nodesLayer);

      if (state.mapMode === "mosaic") {
        svgEl("polygon", {
          points: hexPoints(x, y, HEX_R - 1.5),
          class: "tile-poly",
        }, g);
        if (d.coastal) {
          svgEl("polygon", {
            points: hexPoints(x, y, HEX_R - 6.5),
            class: "tile-coastal-ring",
          }, g);
        }
        const lines = tileLabelLines(d);
        const label = svgEl("text", {
          x,
          y: lines.length > 1 ? y - 2 : y + 3.5,
          class: "tile-label",
        }, g);
        if (lines.length === 1) {
          label.textContent = lines[0];
        } else {
          lines.forEach((txt, idx) => {
            const span = svgEl("tspan", { x, dy: idx === 0 ? "0" : "11.5" }, label);
            span.textContent = txt;
          });
        }
      } else {
        if (d.coastal) {
          svgEl("circle", { cx: x, cy: y, r: 14, class: "node-coastal-ring" }, g);
        }
        svgEl("circle", { cx: x, cy: y, r: 9.5, class: "node-circle" }, g);
        const label = svgEl("text", { x, y: y + 22, class: "node-label" }, g);
        label.textContent = shortLabel(d);
      }

      g.addEventListener("mouseenter", (evt) => showTooltip(d, evt));
      g.addEventListener("mousemove", (evt) => showTooltip(d, evt));
      g.addEventListener("mouseleave", hideTooltip);
      g.addEventListener("click", () => {
        renderInspector(d);
        setBuilderAndRun("adjacent", [d.id, "__VAR__"]);
      });
      g.addEventListener("keydown", (evt) => {
        if (evt.key === "Enter" || evt.key === " ") {
          evt.preventDefault();
          renderInspector(d);
          setBuilderAndRun("adjacent", [d.id, "__VAR__"]);
        }
      });

      state.nodes[d.id] = g;
    }

    // Populate uncertain border notes
    const notesEl = $("uncertain-notes");
    if (graph.uncertain_borders && graph.uncertain_borders.length) {
      const items = graph.uncertain_borders
        .map((u) => `<li><code>${u.a}</code> &harr; <code>${u.b}</code>: ${u.note}</li>`)
        .join("");
      notesEl.innerHTML = `<strong>Borders flagged for official map verification:</strong><ul>${items}</ul>`;
    }
  }

  function updateMapModeButtons() {
    const isMosaic = state.mapMode === "mosaic";
    $("mode-network").classList.toggle("active", !isMosaic);
    $("mode-network").setAttribute("aria-pressed", String(!isMosaic));
    $("mode-mosaic").classList.toggle("active", isMosaic);
    $("mode-mosaic").setAttribute("aria-pressed", String(isMosaic));
  }

  function switchMapMode(mode) {
    if (mode !== "network" && mode !== "mosaic") return;
    if (state.mapMode === mode) return;
    state.mapMode = mode;
    try { localStorage.setItem("kqe_map_mode", mode); } catch (_) {}
    updateMapModeButtons();
    if (!state.graph) return;

    const savedStep = state.route.step;
    const savedActiveIdx = state.route.activeIdx;
    const wasPlayingRoute = Boolean(state.route.timer);

    renderMap(state.graph);
    if (state.lastHighlights) {
      applyQueryHighlights(state.lastHighlights, { preserveRouteStep: true, savedStep, savedActiveIdx, wasPlayingRoute });
    }
    if (state.proof.stepIdx >= 0) {
      highlightProofStep(state.proof.stepIdx);
    }
  }

  function initMapModeSwitcher() {
    try {
      const saved = localStorage.getItem("kqe_map_mode");
      if (saved === "mosaic" || saved === "network") state.mapMode = saved;
    } catch (_) {}
    updateMapModeButtons();
    $("mode-network").addEventListener("click", () => switchMapMode("network"));
    $("mode-mosaic").addEventListener("click", () => switchMapMode("mosaic"));
  }

  // ---------- MAP HIGHLIGHTS & ROUTE ANIMATION ----------
  function clearMapHighlights() {
    stopRouteTimer();
    $("route-layer").innerHTML = "";
    $("route-player").hidden = true;
    for (const node of Object.values(state.nodes)) {
      node.classList.remove("hit", "query-src", "route-active", "proof-focus", "dimmed");
    }
    for (const edge of Object.values(state.edges)) {
      edge.classList.remove("hit", "dimmed");
    }
  }

  function applyQueryHighlights(highlights, opts = {}) {
    state.lastHighlights = highlights || null;
    clearMapHighlights();
    if (!highlights) return;

    const qSet = new Set(highlights.query_districts || []);
    const aSet = new Set(highlights.answer_districts || []);
    const routes = highlights.routes || [];

    const hasHighlights = qSet.size > 0 || aSet.size > 0 || routes.length > 0;
    if (hasHighlights) {
      for (const node of Object.values(state.nodes)) node.classList.add("dimmed");
      for (const edge of Object.values(state.edges)) edge.classList.add("dimmed");
    }

    for (const id of qSet) {
      if (state.nodes[id]) {
        state.nodes[id].classList.remove("dimmed");
        state.nodes[id].classList.add("query-src");
      }
    }
    for (const id of aSet) {
      if (state.nodes[id]) {
        state.nodes[id].classList.remove("dimmed");
        state.nodes[id].classList.add("hit");
      }
    }

    // Highlight connecting edges between query sources and answer districts
    for (const qId of qSet) {
      for (const aId of aSet) {
        const e = state.edges[edgeKey(qId, aId)];
        if (e) {
          e.classList.remove("dimmed");
          e.classList.add("hit");
        }
      }
    }

    if (routes.length > 0) {
      startRouteVisualization(routes, opts);
    }
  }

  function stopRouteTimer() {
    if (state.route.timer) {
      clearInterval(state.route.timer);
      state.route.timer = null;
    }
    $("route-play").textContent = "Play route";
  }

  function startRouteVisualization(paths, opts = {}) {
    state.route.paths = paths;
    state.route.activeIdx = opts.preserveRouteStep ? (opts.savedActiveIdx || 0) : 0;
    state.route.step = opts.preserveRouteStep ? (opts.savedStep || 0) : 0;

    const selector = $("route-selector");
    selector.innerHTML = "";
    if (paths.length > 1) {
      paths.slice(0, 6).forEach((p, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "chip" + (idx === state.route.activeIdx ? " active" : "");
        btn.textContent = `Route ${idx + 1} (${p.length - 1} hops)`;
        btn.addEventListener("click", () => {
          state.route.activeIdx = idx;
          state.route.step = 0;
          selector.querySelectorAll(".chip").forEach((c, i) => c.classList.toggle("active", i === idx));
          drawRouteStep();
        });
        selector.appendChild(btn);
      });
    }

    $("route-player").hidden = false;
    drawRouteStep();
    if (!opts.preserveRouteStep || opts.wasPlayingRoute) {
      playRoute();
    }
  }

  function drawRouteStep() {
    const path = state.route.paths[state.route.activeIdx];
    if (!path || path.length === 0) return;

    const layer = $("route-layer");
    layer.innerHTML = "";

    for (const node of Object.values(state.nodes)) {
      node.classList.remove("route-active", "hit", "query-src");
      node.classList.add("dimmed");
    }

    const upto = Math.min(state.route.step, path.length - 1);
    for (let i = 0; i <= upto; i++) {
      const id = path[i];
      if (state.nodes[id]) {
        state.nodes[id].classList.remove("dimmed");
        state.nodes[id].classList.add(i === upto ? "route-active" : "hit");
      }
      if (i > 0) {
        const prev = path[i - 1];
        const [x1, y1] = getPos(prev);
        const [x2, y2] = getPos(id);
        svgEl("line", {
          x1, y1, x2, y2,
          class: "route-edge",
          "marker-end": "url(#route-arrow)",
        }, layer);
      }
    }

    const currentLabel = state.districtById[path[upto]]?.label || path[upto];
    const totalHops = path.length - 1;
    $("route-status").textContent = `Step ${upto + 1} of ${path.length} (${totalHops} hop${totalHops === 1 ? "" : "s"}): ${currentLabel}`;
  }

  function playRoute() {
    stopRouteTimer();
    const path = state.route.paths[state.route.activeIdx];
    if (!path) return;
    if (state.route.step >= path.length - 1) state.route.step = 0;
    drawRouteStep();
    $("route-play").textContent = "Pause route";
    state.route.timer = setInterval(() => {
      const activePath = state.route.paths[state.route.activeIdx];
      if (!activePath || state.route.step >= activePath.length - 1) {
        stopRouteTimer();
        return;
      }
      state.route.step += 1;
      drawRouteStep();
    }, 550);
  }

  function initRouteControls() {
    $("route-play").addEventListener("click", () => {
      if (state.route.timer) stopRouteTimer();
      else playRoute();
    });
    $("route-prev").addEventListener("click", () => {
      stopRouteTimer();
      if (state.route.step > 0) {
        state.route.step -= 1;
        drawRouteStep();
      }
    });
    $("route-next").addEventListener("click", () => {
      stopRouteTimer();
      const path = state.route.paths[state.route.activeIdx];
      if (path && state.route.step < path.length - 1) {
        state.route.step += 1;
        drawRouteStep();
      }
    });
  }

  // ---------- GUIDED QUERY BUILDER ----------
  function populateSelect(selectEl, spec) {
    selectEl.innerHTML = "";
    if (spec.type === "var") {
      const opt = document.createElement("option");
      opt.value = spec.defaultVar;
      opt.textContent = `${spec.defaultVar} (Result variable)`;
      selectEl.appendChild(opt);
      return;
    }

    if (!spec.strict && spec.defaultVar) {
      const anyOpt = document.createElement("option");
      anyOpt.value = "__VAR__";
      anyOpt.textContent = `Any (${spec.defaultVar})`;
      selectEl.appendChild(anyOpt);
    }

    if (spec.type === "division") {
      for (const div of state.divisions) {
        const opt = document.createElement("option");
        opt.value = div;
        opt.textContent = `${capitalise(div)} division`;
        selectEl.appendChild(opt);
      }
      return;
    }

    for (const d of state.districts) {
      const opt = document.createElement("option");
      opt.value = d.id;
      opt.textContent = d.label;
      selectEl.appendChild(opt);
    }
  }

  function syncQueryFromBuilder() {
    const rule = $("builder-rule").value;
    const tpl = RULE_TEMPLATES[rule];
    const wraps = [$("arg1-wrap"), $("arg2-wrap"), $("arg3-wrap")];
    const selects = [$("builder-arg1"), $("builder-arg2"), $("builder-arg3")];

    const values = tpl.args.map((spec, idx) => {
      const val = selects[idx].value;
      if (val === "__VAR__") return spec.defaultVar;
      return val;
    });

    // Avoid identical variable names if user chooses "Any" on two slots without explicit var
    $("q").value = `${rule}(${values.join(", ")})`;
    wraps.forEach((w, idx) => { w.hidden = idx >= tpl.args.length; });
  }

  function configureBuilder(rule, overrideValues = null) {
    $("builder-rule").value = rule;
    const tpl = RULE_TEMPLATES[rule];
    const wraps = [$("arg1-wrap"), $("arg2-wrap"), $("arg3-wrap")];
    const labels = [$("arg1-label"), $("arg2-label"), $("arg3-label")];
    const selects = [$("builder-arg1"), $("builder-arg2"), $("builder-arg3")];

    tpl.args.forEach((spec, idx) => {
      wraps[idx].hidden = false;
      labels[idx].textContent = spec.label;
      populateSelect(selects[idx], spec);
      const val = overrideValues && overrideValues[idx] !== undefined ? overrideValues[idx] : tpl.defaults[idx];
      if (val) selects[idx].value = val;
    });

    for (let i = tpl.args.length; i < 3; i++) {
      wraps[i].hidden = true;
    }
    syncQueryFromBuilder();
  }

  function setBuilderValues(rule, values) {
    configureBuilder(rule, values);
    $("q").focus();
  }

  function setBuilderAndRun(rule, values) {
    configureBuilder(rule, values);
    runQuery($("q").value);
  }

  function initBuilder() {
    $("builder-rule").addEventListener("change", () => configureBuilder($("builder-rule").value));
    [$("builder-arg1"), $("builder-arg2"), $("builder-arg3")].forEach((sel) => {
      sel.addEventListener("change", syncQueryFromBuilder);
    });
  }

  // ---------- PROOF TREE & STEP PLAYBACK ----------
  function flattenProof(node, list = []) {
    if (!node) return list;
    list.push(node);
    for (const child of node.children || []) {
      flattenProof(child, list);
    }
    return list;
  }

  function stopProofTimer() {
    if (state.proof.timer) {
      clearInterval(state.proof.timer);
      state.proof.timer = null;
    }
    $("proof-play").disabled = state.proof.flatSteps.length === 0;
    $("proof-pause").disabled = true;
  }

  function renderProofNode(node) {
    const container = document.createElement("div");
    container.className = "proof-node";
    container.dataset.nodeId = String(node.id);

    const row = document.createElement("div");
    row.className = "proof-row";
    row.dataset.stepId = String(node.id);

    const hasChildren = node.children && node.children.length > 0;
    let childrenEl = null;

    if (hasChildren) {
      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "proof-toggle";
      toggle.setAttribute("aria-expanded", "true");
      toggle.setAttribute("aria-label", "Toggle child proof steps");
      toggle.textContent = "\u25BE";
      toggle.addEventListener("click", () => {
        const open = toggle.getAttribute("aria-expanded") === "true";
        toggle.setAttribute("aria-expanded", String(!open));
        toggle.textContent = open ? "\u25B8" : "\u25BE";
        if (childrenEl) childrenEl.hidden = open;
      });
      row.appendChild(toggle);
    } else {
      const spacer = document.createElement("span");
      spacer.className = "proof-spacer";
      row.appendChild(spacer);
    }

    const pill = document.createElement("span");
    pill.className = `status-pill ${node.status}`;
    pill.textContent = node.status === "success" ? "ok" : "fail";
    row.appendChild(pill);

    const body = document.createElement("div");
    body.className = "proof-body";

    const goalLine = document.createElement("div");
    goalLine.className = "proof-goal";
    goalLine.textContent = node.goal;
    body.appendChild(goalLine);

    const metaParts = [];
    if (node.clause && node.clause !== "query") metaParts.push(node.clause);
    if (node.bindings && Object.keys(node.bindings).length > 0) {
      const bStr = Object.entries(node.bindings).map(([k, v]) => `${k}=${v}`).join(", ");
      metaParts.push(`{${bStr}}`);
    }
    if (node.note) metaParts.push(node.note);

    if (metaParts.length > 0) {
      const meta = document.createElement("div");
      meta.className = "proof-meta";
      meta.textContent = metaParts.join(" — ");
      body.appendChild(meta);
    }

    row.appendChild(body);
    container.appendChild(row);

    if (hasChildren) {
      childrenEl = document.createElement("div");
      childrenEl.className = "proof-children";
      for (const child of node.children) {
        childrenEl.appendChild(renderProofNode(child));
      }
      container.appendChild(childrenEl);
    }

    return container;
  }

  function setProofTree(tree, truncated) {
    stopProofTimer();
    state.proof.tree = tree;
    state.proof.flatSteps = tree ? flattenProof(tree, []) : [];
    state.proof.stepIdx = -1;
    state.proof.allExpanded = true;
    $("proof-toggle-all").textContent = "Collapse all";

    const rootEl = $("proof-tree");
    rootEl.innerHTML = "";
    if (!tree) {
      rootEl.innerHTML = '<p class="muted">No proof tree available for this input.</p>';
      $("proof-step-label").textContent = "Ready";
      $("proof-progress").style.width = "0%";
      $("proof-play").disabled = true;
      $("proof-next").disabled = true;
      $("proof-reset").disabled = true;
      return;
    }

    rootEl.appendChild(renderProofNode(tree));
    if (truncated) {
      const warn = document.createElement("p");
      warn.className = "muted";
      warn.textContent = "Proof tree truncated at 450 nodes for display speed.";
      rootEl.appendChild(warn);
    }

    $("proof-play").disabled = false;
    $("proof-next").disabled = false;
    $("proof-reset").disabled = false;
    $("proof-step-label").textContent = `Step 0 / ${state.proof.flatSteps.length}`;
    $("proof-progress").style.width = "0%";
  }

  function highlightProofStep(idx) {
    const steps = state.proof.flatSteps;
    if (idx < 0 || idx >= steps.length) return;
    state.proof.stepIdx = idx;

    $("proof-tree").querySelectorAll(".active-step").forEach((el) => el.classList.remove("active-step"));
    const node = steps[idx];
    const row = $("proof-tree").querySelector(`[data-step-id="${node.id}"]`);
    if (row) {
      // Expand any collapsed ancestors so the active step is visible
      let parent = row.parentElement;
      while (parent && parent.id !== "proof-tree") {
        if (parent.classList.contains("proof-children") && parent.hidden) {
          parent.hidden = false;
          const toggle = parent.parentElement?.querySelector(":scope > .proof-row > .proof-toggle");
          if (toggle) {
            toggle.setAttribute("aria-expanded", "true");
            toggle.textContent = "\u25BE";
          }
        }
        parent = parent.parentElement;
      }
      row.classList.add("active-step");
      row.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }

    // Focus matching districts on the map during proof playback
    for (const el of Object.values(state.nodes)) el.classList.remove("proof-focus");
    const mentioned = new Set();
    const text = `${node.goal} ${Object.values(node.bindings || {}).join(" ")}`;
    for (const token of text.match(/[a-z_]+/g) || []) {
      if (state.nodes[token]) mentioned.add(token);
    }
    for (const id of mentioned) {
      state.nodes[id].classList.remove("dimmed");
      state.nodes[id].classList.add("proof-focus");
    }

    $("proof-step-label").textContent = `Step ${idx + 1} / ${steps.length} (${node.status})`;
    $("proof-progress").style.width = `${Math.round(((idx + 1) / steps.length) * 100)}%`;
  }

  function nextProofStep() {
    const steps = state.proof.flatSteps;
    if (!steps.length) return false;
    if (state.proof.stepIdx + 1 >= steps.length) {
      stopProofTimer();
      return false;
    }
    highlightProofStep(state.proof.stepIdx + 1);
    return true;
  }

  function initProofControls() {
    $("proof-play").addEventListener("click", () => {
      if (!state.proof.flatSteps.length) return;
      stopProofTimer();
      if (state.proof.stepIdx >= state.proof.flatSteps.length - 1) {
        state.proof.stepIdx = -1;
      }
      $("proof-play").disabled = true;
      $("proof-pause").disabled = false;
      nextProofStep();
      state.proof.timer = setInterval(() => {
        if (!nextProofStep()) stopProofTimer();
      }, 650);
    });

    $("proof-pause").addEventListener("click", stopProofTimer);

    $("proof-next").addEventListener("click", () => {
      stopProofTimer();
      nextProofStep();
    });

    $("proof-reset").addEventListener("click", () => {
      stopProofTimer();
      state.proof.stepIdx = -1;
      $("proof-tree").querySelectorAll(".active-step").forEach((el) => el.classList.remove("active-step"));
      for (const el of Object.values(state.nodes)) el.classList.remove("proof-focus");
      $("proof-step-label").textContent = `Step 0 / ${state.proof.flatSteps.length}`;
      $("proof-progress").style.width = "0%";
    });

    $("proof-toggle-all").addEventListener("click", () => {
      const expand = !state.proof.allExpanded;
      state.proof.allExpanded = expand;
      $("proof-toggle-all").textContent = expand ? "Collapse all" : "Expand all";
      $("proof-tree").querySelectorAll(".proof-children").forEach((el) => {
        el.hidden = !expand;
      });
      $("proof-tree").querySelectorAll(".proof-toggle").forEach((btn) => {
        btn.setAttribute("aria-expanded", String(expand));
        btn.textContent = expand ? "\u25BE" : "\u25B8";
      });
    });
  }

  // ---------- QUERY EXECUTION & HISTORY ----------
  function loadHistory() {
    try {
      const raw = localStorage.getItem("kqe_history");
      state.history = raw ? JSON.parse(raw) : [];
    } catch (_) {
      state.history = [];
    }
    renderHistory();
  }

  function pushHistory(queryText, ok, summary) {
    state.history = [
      { query: queryText, ok, summary },
      ...state.history.filter((item) => item.query !== queryText),
    ].slice(0, 12);
    try {
      localStorage.setItem("kqe_history", JSON.stringify(state.history));
    } catch (_) {}
    renderHistory();
  }

  function renderHistory() {
    const list = $("history-list");
    list.innerHTML = "";
    if (!state.history.length) {
      const li = document.createElement("li");
      li.className = "muted";
      li.textContent = "No queries run yet.";
      list.appendChild(li);
      return;
    }
    for (const item of state.history) {
      const li = document.createElement("li");
      li.className = "history-item";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "history-btn";
      btn.innerHTML = `<span>${escapeHtml(item.query)}</span><span class="status-pill ${item.ok ? "success" : "failure"}">${escapeHtml(item.summary)}</span>`;
      btn.addEventListener("click", () => {
        $("q").value = item.query;
        runQuery(item.query);
      });
      li.appendChild(btn);
      list.appendChild(li);
    }
  }

  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[ch]));
  }

  async function runQuery(text) {
    const q = (text ?? $("q").value).trim();
    const out = $("out");
    const meta = $("answer-meta");
    out.classList.remove("error");
    out.textContent = "Running backward chaining...";
    meta.textContent = "";

    let res;
    try {
      const resp = await fetch("/query?q=" + encodeURIComponent(q));
      res = await resp.json();
    } catch (_) {
      res = { error: "Server not reachable. Start server.py and refresh." };
    }

    if (res.error) {
      out.classList.add("error");
      out.textContent = res.error;
      meta.textContent = "Error";
      state.lastHighlights = null;
      clearMapHighlights();
      setProofTree(null, false);
      pushHistory(q || "(empty)", false, "error");
      return;
    }

    const answers = res.answers || ["false"];
    const isFalse = answers.length === 1 && answers[0] === "false";
    out.textContent = answers.join("\n");
    meta.textContent = isFalse ? "No solutions" : `${answers.length} solution(s)`;

    applyQueryHighlights(res.highlights);
    setProofTree(res.proof_tree, res.proof_truncated);
    pushHistory(q, !isFalse, isFalse ? "false" : `${answers.length}`);
  }

  function initExamplesAndNotes() {
    const row = $("examples");
    for (const ex of EXAMPLES) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip";
      btn.textContent = ex;
      btn.addEventListener("click", () => {
        $("q").value = ex;
        runQuery(ex);
      });
      row.appendChild(btn);
    }

    $("clear-history").addEventListener("click", () => {
      state.history = [];
      try { localStorage.removeItem("kqe_history"); } catch (_) {}
      renderHistory();
    });

    $("notes-toggle").addEventListener("click", () => {
      const el = $("uncertain-notes");
      el.hidden = !el.hidden;
    });
  }

  function initShortcuts() {
    document.addEventListener("keydown", (e) => {
      if (e.target.tagName === "INPUT" || e.target.tagName === "SELECT") return;
      if (e.key === "+" || e.key === "=") zoomBy(1.15);
      else if (e.key === "-") zoomBy(1 / 1.15);
      else if (e.key === "0") resetView();
    });
  }

  async function boot() {
    initTheme();
    initMapModeSwitcher();
    initMapPanZoom();
    initRouteControls();
    initBuilder();
    initProofControls();
    initExamplesAndNotes();
    initShortcuts();
    loadHistory();

    $("query-form").addEventListener("submit", (e) => {
      e.preventDefault();
      runQuery($("q").value);
    });

    try {
      const graph = await (await fetch("/graph")).json();
      renderMap(graph);
      configureBuilder("route", ["bidar", "chamarajanagar", "P"]);
      await runQuery($("q").value);
    } catch (_) {
      $("out").classList.add("error");
      $("out").textContent = "Could not load map graph from server.py.";
    }
  }

  boot();
})();
