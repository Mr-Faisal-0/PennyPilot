/* Chart.js visualizers for PennyPilot */

const chartInstances = {};

function renderFallbackCanvas(canvas, message) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#64748b";
  ctx.font = "13px sans-serif";
  ctx.fillText(message, 16, 40);
}

function getColors() {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  return {
    text: isDark ? "#cbd5e1" : "#475569",
    grid: isDark ? "rgba(148,163,184,0.14)" : "rgba(15,23,42,0.08)",
  };
}

function upsertChart(key, canvasId, config) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  if (typeof window.Chart === "undefined") {
    renderFallbackCanvas(canvas, "Chart.js unavailable in offline view.");
    return;
  }
  if (chartInstances[key]) {
    chartInstances[key].destroy();
  }
  chartInstances[key] = new window.Chart(canvas.getContext("2d"), config);
}

export function renderCashflowChart(canvasId, monthly) {
  const theme = getColors();
  const labels = monthly.map((m) => m.month);
  upsertChart(canvasId, canvasId, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Income (₹)",
          data: monthly.map((m) => m.income),
          backgroundColor: "rgba(16, 185, 129, 0.85)",
          borderRadius: 6,
        },
        {
          label: "Expenses (₹)",
          data: monthly.map((m) => m.expenses),
          backgroundColor: "rgba(244, 63, 94, 0.82)",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: theme.text } } },
      scales: {
        x: { ticks: { color: theme.text }, grid: { display: false } },
        y: { ticks: { color: theme.text }, grid: { color: theme.grid } },
      },
    },
  });
}

export function renderCategoryDoughnut(canvasId, categories) {
  const theme = getColors();
  const list = categories.length ? categories : [{ category: "No expenses yet", total_amount: 1, color: "#cbd5e1" }];
  upsertChart(canvasId, canvasId, {
    type: "doughnut",
    data: {
      labels: list.map((c) => c.category),
      datasets: [
        {
          data: list.map((c) => c.total_amount),
          backgroundColor: list.map((c) => c.color || "#10B981"),
          borderWidth: 2,
          borderColor: "transparent",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "62%",
      plugins: {
        legend: { position: "right", labels: { color: theme.text, boxWidth: 12 } },
      },
    },
  });
}

export function renderSearchBenchmarkChart(canvasId, scalingResults) {
  const theme = getColors();
  upsertChart(canvasId, canvasId, {
    type: "line",
    data: {
      labels: scalingResults.map((r) => `N=${r.n.toLocaleString("en-IN")}`),
      datasets: [
        {
          label: "Linear Search O(n) Comparisons",
          data: scalingResults.map((r) => r.linear_comparisons),
          borderColor: "#f43f5e",
          backgroundColor: "rgba(244, 63, 94, 0.14)",
          tension: 0.25,
          fill: true,
        },
        {
          label: "Binary Search O(log n) Comparisons",
          data: scalingResults.map((r) => r.binary_comparisons),
          borderColor: "#10b981",
          backgroundColor: "rgba(16, 185, 129, 0.18)",
          tension: 0.25,
          fill: true,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: theme.text } } },
      scales: {
        x: { ticks: { color: theme.text }, grid: { display: false } },
        y: { ticks: { color: theme.text }, grid: { color: theme.grid } },
      },
    },
  });
}

export function renderSortScalingChart(canvasId, scalingResults) {
  const theme = getColors();
  upsertChart(canvasId, canvasId, {
    type: "bar",
    data: {
      labels: scalingResults.map((r) => `N=${r.n.toLocaleString("en-IN")}`),
      datasets: [
        {
          label: "Merge Sort O(n log n) Time (ms)",
          data: scalingResults.map((r) => r.merge_sort_ms),
          backgroundColor: "rgba(14, 165, 233, 0.85)",
          borderRadius: 6,
        },
        {
          label: "HashMap Grouping O(n) Time (ms)",
          data: scalingResults.map((r) => r.hashmap_group_ms),
          backgroundColor: "rgba(139, 92, 246, 0.85)",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: theme.text } } },
      scales: {
        x: { ticks: { color: theme.text }, grid: { display: false } },
        y: { ticks: { color: theme.text }, grid: { color: theme.grid } },
      },
    },
  });
}

export function renderHashBucketsChart(canvasId, distribution) {
  const theme = getColors();
  const buckets = distribution || [];
  upsertChart(canvasId, canvasId, {
    type: "bar",
    data: {
      labels: buckets.map((_, idx) => `B${idx}`),
      datasets: [
        {
          label: "Chain Length per Hash Bucket",
          data: buckets,
          backgroundColor: "rgba(5, 150, 105, 0.8)",
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { color: theme.text } } },
      scales: {
        x: { ticks: { color: theme.text, maxRotation: 0 }, grid: { display: false } },
        y: { ticks: { color: theme.text, stepSize: 1 }, grid: { color: theme.grid } },
      },
    },
  });
}
