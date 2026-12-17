(() => {
  "use strict";

  const DATA = window.REPRO_DATA;
  if (!DATA) {
    document.body.insertAdjacentHTML(
      "afterbegin",
      '<p role="alert" style="padding:16px;background:#fee;color:#800">数据包 assets/data.js 未加载。</p>'
    );
    return;
  }

  const byIndex = Object.fromEntries(DATA.table2.map((row) => [row.vegetation_index, row]));
  const indexOrder = ["NDVI", "EVI", "SAVI", "OSAVI", "GNDVI"];
  const periodOrder = ["T1", "T2", "T3", "T1-3"];
  const periodNames = {
    T1: "T1 · 拔节期",
    T2: "T2 · 抽雄期",
    T3: "T3 · 吐丝期",
    "T1-3": "T1–T3 · 累积多时期"
  };

  const fmt = (value, digits = 3) => Number(value).toFixed(digits);

  function fillTables() {
    const body = document.getElementById("table2-body");
    body.innerHTML = "";
    indexOrder.forEach((index) => {
      const row = byIndex[index];
      const tr = document.createElement("tr");
      if (index === "GNDVI") tr.classList.add("is-best");
      tr.innerHTML = `
        <td><strong>${index}</strong></td>
        <td><code>${row.equation}</code></td>
        <td>${fmt(row.r_squared, 3)}</td>
        <td>${fmt(row.standard_error, 3)}</td>
        <td>${fmt(row.relative_error_pct, 1)}</td>
        <td>${fmt(row.rmse, 3)}</td>
      `;
      body.appendChild(tr);
    });

    const formulaList = document.getElementById("formula-list");
    formulaList.innerHTML = "";
    DATA.table1.forEach((row) => {
      const hasNote = row.editorial_note && !row.editorial_note.startsWith("Formula as shown");
      const item = document.createElement("article");
      item.className = `formula-item${hasNote ? " has-note" : ""}`;
      item.innerHTML = `
        <strong>${row.vegetation_index}</strong>
        <code>${row.formula_as_interpreted}</code>
        <p>${row.editorial_note}</p>
      `;
      formulaList.appendChild(item);
    });
  }

  // ---------- Scatter explorer ----------
  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.getElementById("scatter-chart");
  const tooltip = document.getElementById("scatter-tooltip");
  const scatterTabs = document.getElementById("scatter-tabs");
  let activeIndex = "GNDVI";
  let activePoint = null;

  const width = 720;
  const height = 520;
  const margin = { top: 30, right: 28, bottom: 68, left: 76 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const domain = [3, 8];
  const xScale = (value) => margin.left + ((value - domain[0]) / (domain[1] - domain[0])) * plotWidth;
  const yScale = (value) => margin.top + (1 - (value - domain[0]) / (domain[1] - domain[0])) * plotHeight;

  function svgEl(name, attributes = {}) {
    const el = document.createElementNS(svgNS, name);
    Object.entries(attributes).forEach(([key, value]) => el.setAttribute(key, value));
    return el;
  }

  function showTooltip(point, clientX, clientY, pinned = false) {
    const frame = svg.parentElement.getBoundingClientRect();
    tooltip.hidden = false;
    tooltip.innerHTML = `
      <strong>${point.vegetation_index} · 点 ${point.point_id}${pinned ? " · 已选" : ""}</strong><br>
      实测 LAI：${fmt(point.measured_lai, 2)}<br>
      预测 LAI：${fmt(point.predicted_lai, 2)}<br>
      模板分数：${fmt(point.template_score, 3)}
    `;
    const left = Math.max(8, Math.min(frame.width - 190, clientX - frame.left + 13));
    const top = Math.max(8, Math.min(frame.height - 105, clientY - frame.top - 18));
    tooltip.style.left = `${left}px`;
    tooltip.style.top = `${top}px`;
  }

  function hideTooltip() {
    if (!activePoint) tooltip.hidden = true;
  }

  function renderScatter(indexName) {
    activeIndex = indexName;
    activePoint = null;
    tooltip.hidden = true;
    svg.innerHTML = `
      <title id="scatter-title">${indexName} 实测与预测 LAI 散点图</title>
      <desc id="scatter-desc">横轴为实测叶面积指数，纵轴为预测叶面积指数。虚线为一比一参考线。</desc>
    `;

    [3, 4, 5, 6, 7, 8].forEach((tick) => {
      const x = xScale(tick);
      const y = yScale(tick);
      svg.appendChild(svgEl("line", { x1: x, y1: margin.top, x2: x, y2: height - margin.bottom, class: "scatter-grid-line" }));
      svg.appendChild(svgEl("line", { x1: margin.left, y1: y, x2: width - margin.right, y2: y, class: "scatter-grid-line" }));
      const xText = svgEl("text", { x, y: height - margin.bottom + 27, "text-anchor": "middle", class: "scatter-tick" });
      xText.textContent = tick;
      svg.appendChild(xText);
      const yText = svgEl("text", { x: margin.left - 17, y: y + 4, "text-anchor": "end", class: "scatter-tick" });
      yText.textContent = tick;
      svg.appendChild(yText);
    });

    svg.appendChild(svgEl("line", { x1: margin.left, y1: height - margin.bottom, x2: width - margin.right, y2: height - margin.bottom, class: "scatter-axis" }));
    svg.appendChild(svgEl("line", { x1: margin.left, y1: margin.top, x2: margin.left, y2: height - margin.bottom, class: "scatter-axis" }));
    svg.appendChild(svgEl("line", { x1: xScale(3), y1: yScale(3), x2: xScale(8), y2: yScale(8), class: "identity-line" }));

    const identityLabel = svgEl("text", { x: xScale(7.42), y: yScale(7.47), class: "identity-label" });
    identityLabel.textContent = "1:1";
    svg.appendChild(identityLabel);

    const xLabel = svgEl("text", { x: margin.left + plotWidth / 2, y: height - 17, "text-anchor": "middle", class: "scatter-axis-label" });
    xLabel.textContent = "实测 LAI";
    svg.appendChild(xLabel);
    const yLabel = svgEl("text", {
      x: 21,
      y: margin.top + plotHeight / 2,
      transform: `rotate(-90 21 ${margin.top + plotHeight / 2})`,
      "text-anchor": "middle",
      class: "scatter-axis-label"
    });
    yLabel.textContent = "预测 LAI";
    svg.appendChild(yLabel);

    const points = DATA.scatter.filter((point) => point.vegetation_index === indexName);
    points.forEach((point) => {
      const circle = svgEl("circle", {
        cx: xScale(point.measured_lai),
        cy: yScale(point.predicted_lai),
        r: 5.6,
        class: "scatter-point",
        tabindex: "0",
        role: "button",
        "aria-label": `${indexName} 验证点 ${point.point_id}：实测 LAI ${fmt(point.measured_lai, 2)}，预测 LAI ${fmt(point.predicted_lai, 2)}`,
        "data-point": point.point_id
      });
      const focusTooltip = () => {
        const rect = circle.getBoundingClientRect();
        showTooltip(point, rect.left + rect.width / 2, rect.top, false);
      };
      circle.addEventListener("mouseenter", (event) => showTooltip(point, event.clientX, event.clientY, false));
      circle.addEventListener("mousemove", (event) => showTooltip(point, event.clientX, event.clientY, false));
      circle.addEventListener("mouseleave", hideTooltip);
      circle.addEventListener("focus", focusTooltip);
      circle.addEventListener("blur", hideTooltip);
      circle.addEventListener("click", (event) => {
        if (activePoint) activePoint.classList.remove("is-active");
        activePoint = circle;
        circle.classList.add("is-active");
        showTooltip(point, event.clientX, event.clientY, true);
      });
      circle.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          const rect = circle.getBoundingClientRect();
          if (activePoint) activePoint.classList.remove("is-active");
          activePoint = circle;
          circle.classList.add("is-active");
          showTooltip(point, rect.left + rect.width / 2, rect.top, true);
        }
      });
      svg.appendChild(circle);
    });

    updateScatterPanel(indexName);
    Array.from(scatterTabs.querySelectorAll("button")).forEach((button) => {
      button.setAttribute("aria-selected", String(button.dataset.index === indexName));
    });
  }

  function metricBox(label, value, suffix = "") {
    return `<div class="metric-box"><span>${label}</span><strong>${value}${suffix ? `<small> ${suffix}</small>` : ""}</strong></div>`;
  }

  function updateScatterPanel(indexName) {
    const row = byIndex[indexName];
    document.getElementById("active-index-title").textContent = indexName;
    document.getElementById("active-equation").textContent = row.equation;
    document.getElementById("reported-metrics").innerHTML = [
      metricBox("R²", fmt(row.r_squared, 3)),
      metricBox("标准误差 SE", fmt(row.standard_error, 3)),
      metricBox("相对误差 RE", fmt(row.relative_error_pct, 1), "%"),
      metricBox("RMSE", fmt(row.rmse, 3))
    ].join("");
    const stats = DATA.summary.lai_validation.digitized_recompute[indexName];
    document.getElementById("recomputed-metrics").innerHTML = [
      metricBox("RMSE", fmt(stats.rmse, 3)),
      metricBox("MAE", fmt(stats.mae, 3)),
      metricBox("MAPE", fmt(stats.mape_pct, 2), "%"),
      metricBox("平均偏差", fmt(stats.bias_predicted_minus_measured, 3))
    ].join("");
    document.getElementById("scatter-limit-note").textContent =
      `数字化复算 RMSE ${fmt(stats.rmse, 3)}，论文报告 RMSE ${fmt(row.rmse, 3)}。差异为 ${fmt(stats.digitized_minus_reported_rmse, 3)}；重叠标记导致的漏检使复算误差偏低，不能替代原始数据验证。`;
  }

  scatterTabs.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-index]");
    if (button) renderScatter(button.dataset.index);
  });

  scatterTabs.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    const buttons = Array.from(scatterTabs.querySelectorAll("button"));
    const current = buttons.findIndex((button) => button === document.activeElement);
    if (current < 0) return;
    event.preventDefault();
    const delta = event.key === "ArrowRight" ? 1 : -1;
    const next = buttons[(current + delta + buttons.length) % buttons.length];
    next.focus();
    renderScatter(next.dataset.index);
  });

  // ---------- Heatmap explorer ----------
  const heatmapTabs = document.getElementById("heatmap-tabs");
  const heatmapGrid = document.getElementById("heatmap-grid");
  const heatmapDetail = document.getElementById("heatmap-detail");
  let activeMetric = "R2";
  let activeCell = null;

  const colorStops = [
    [0, [243, 233, 199]],
    [0.32, [226, 187, 88]],
    [0.6, [202, 119, 58]],
    [0.82, [120, 64, 46]],
    [1, [23, 61, 48]]
  ];

  function mixColor(t) {
    const clamped = Math.max(0, Math.min(1, t));
    for (let i = 0; i < colorStops.length - 1; i++) {
      const [aPos, aColor] = colorStops[i];
      const [bPos, bColor] = colorStops[i + 1];
      if (clamped >= aPos && clamped <= bPos) {
        const local = (clamped - aPos) / (bPos - aPos);
        const rgb = aColor.map((value, channel) => Math.round(value + local * (bColor[channel] - value)));
        return `rgb(${rgb.join(",")})`;
      }
    }
    return `rgb(${colorStops[colorStops.length - 1][1].join(",")})`;
  }

  function metricRange(metric) {
    const values = DATA.heatmap.filter((row) => row.metric === metric).map((row) => row.value);
    return { min: Math.min(...values), max: Math.max(...values) };
  }

  function cellFor(index, period, metric) {
    return DATA.heatmap.find((row) => row.vegetation_index === index && row.period === period && row.metric === metric);
  }

  function renderHeatmap(metric) {
    activeMetric = metric;
    activeCell = null;
    const range = metricRange(metric);
    const title = metric === "R2" ? "R² 决定系数热图" : "RMSE 均方根误差热图";
    document.getElementById("heatmap-title").textContent = title;
    document.getElementById("legend-low").textContent = metric === "R2" ? "较低 R²" : "较低 RMSE";
    document.getElementById("legend-high").textContent = metric === "R2" ? "较高 R²" : "较高 RMSE";
    document.getElementById("legend-range").textContent = metric === "R2"
      ? `${fmt(range.min, 3)}–${fmt(range.max, 3)}`
      : `${fmt(range.min, 1)}–${fmt(range.max, 1)} kg/hm²`;

    let html = "<thead><tr><th scope=\"col\">植被指数</th>";
    periodOrder.forEach((period) => {
      html += `<th scope="col">${periodNames[period]}</th>`;
    });
    html += "</tr></thead><tbody>";
    indexOrder.forEach((index) => {
      html += `<tr><th scope="row" class="heatmap-row-label">${index}</th>`;
      periodOrder.forEach((period) => {
        const row = cellFor(index, period, metric);
        const normalized = (row.value - range.min) / (range.max - range.min || 1);
        const color = mixColor(normalized);
        const light = normalized > 0.57;
        const display = metric === "R2" ? fmt(row.value, 3) : fmt(row.value, 1);
        const aria = `${index}，${periodNames[period]}，${metric === "R2" ? "R平方" : "RMSE"} ${display}${metric === "RMSE" ? " 千克每公顷" : ""}，灰度 ${row.gray_level}`;
        html += `<td><button type="button" class="heatmap-cell${light ? " light-text" : ""}" style="background:${color}" aria-label="${aria}" data-index="${index}" data-period="${period}" data-metric="${metric}"><strong>${display}</strong><small>灰度 ${row.gray_level}</small></button></td>`;
      });
      html += "</tr>";
    });
    html += "</tbody>";
    heatmapGrid.innerHTML = html;
    heatmapDetail.innerHTML = '<p class="detail-placeholder">点击或聚焦任意热图单元查看指数、时期和数值。</p>';

    Array.from(heatmapTabs.querySelectorAll("button")).forEach((button) => {
      button.setAttribute("aria-selected", String(button.dataset.metric === metric));
    });
    document.getElementById("heatmap-conclusion").textContent = metric === "R2"
      ? "色越深表示 R² 越高。数字化最高单元为 GNDVI T1–T3；GNDVI 累积值高于任一单时期，支持多时相累积趋势。"
      : "色越深表示 RMSE 越高。GNDVI 累积方案的数字化 RMSE 处于最低梯队，且低于其三个单时期；绝对值受灰度色标粗略量化限制。";
  }

  function selectHeatmapCell(button) {
    if (activeCell) activeCell.classList.remove("is-active");
    activeCell = button;
    button.classList.add("is-active");
    const row = cellFor(button.dataset.index, button.dataset.period, button.dataset.metric);
    const display = activeMetric === "R2" ? fmt(row.value, 3) : `${fmt(row.value, 1)} kg/hm²`;
    heatmapDetail.innerHTML = `
      <div class="detail-value"><strong>${display}</strong><span>${row.vegetation_index} · ${row.period}</span></div>
      <p class="detail-meta">${periodNames[row.period]} · 灰阶 ${row.gray_level} · 色标位置 ${fmt(row.gradient_position_px, 1)} px</p>
    `;
  }

  heatmapTabs.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-metric]");
    if (button) renderHeatmap(button.dataset.metric);
  });

  heatmapTabs.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    const buttons = Array.from(heatmapTabs.querySelectorAll("button"));
    const current = buttons.findIndex((button) => button === document.activeElement);
    if (current < 0) return;
    event.preventDefault();
    const next = buttons[(current + (event.key === "ArrowRight" ? 1 : -1) + buttons.length) % buttons.length];
    next.focus();
    renderHeatmap(next.dataset.metric);
  });

  heatmapGrid.addEventListener("click", (event) => {
    const button = event.target.closest(".heatmap-cell");
    if (button) selectHeatmapCell(button);
  });
  heatmapGrid.addEventListener("focusin", (event) => {
    const button = event.target.closest(".heatmap-cell");
    if (button) selectHeatmapCell(button);
  });

  // ---------- Navigation and boot ----------
  const navToggle = document.querySelector(".nav-toggle");
  const navLinks = document.getElementById("nav-links");
  navToggle.addEventListener("click", () => {
    const open = navLinks.classList.toggle("is-open");
    navToggle.setAttribute("aria-expanded", String(open));
  });
  navLinks.addEventListener("click", (event) => {
    if (event.target.closest("a")) {
      navLinks.classList.remove("is-open");
      navToggle.setAttribute("aria-expanded", "false");
    }
  });

  fillTables();
  renderScatter("GNDVI");
  renderHeatmap("R2");
  const bestR2 = DATA.summary.yield_model_heatmaps.digitized_best_r2;
  document.getElementById("digitized-best-r2").textContent = `R² ${fmt(bestR2.value, 3)}`;
})();
