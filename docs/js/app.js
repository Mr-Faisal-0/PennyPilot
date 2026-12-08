/* PennyPilot Main Frontend Controller */

import { PennyApiClient } from "./api.js";
import {
  renderCashflowChart,
  renderCategoryDoughnut,
  renderHashBucketsChart,
  renderSearchBenchmarkChart,
  renderSortScalingChart,
} from "./charts.js";

const api = new PennyApiClient();

const state = {
  categories: [],
  transactions: [],
  activeView: "dashboard",
  quickSuggestion: null,
  modalSuggestion: null,
  lastBenchmark: null,
};

const VIEW_META = {
  dashboard: ["Dashboard", "Overview of your Rupee cashflow, top spending categories, and budget health"],
  transactions: ["Transactions", "Smart Binary Search, O(n log n) Merge Sort, CRUD & Undo Stack"],
  budgets: ["Budgets & Alerts", "Monthly category spending limits & FIFO Notification Queue"],
  analytics: ["Spending Analytics", "Monthly cashflow reports, category shares, and Max-Heap rankings"],
  dsa: ["DSA & ML Lab", "Live performance benchmarks and trained Naive Bayes expense categorizer"],
};

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatINR(value) {
  const num = Number(value || 0);
  return `₹${num.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function showAuthError(msg) {
  const box = document.getElementById("auth-error");
  if (!msg) {
    box.classList.add("hidden");
    box.textContent = "";
    return;
  }
  box.textContent = msg;
  box.classList.remove("hidden");
}

function populateCategorySelects() {
  const selects = ["quick-category", "modal-txn-category", "budget-category", "txn-filter-cat"];
  for (const id of selects) {
    const el = document.getElementById(id);
    if (!el) continue;
    const isFilter = id === "txn-filter-cat";
    const isBudget = id === "budget-category";
    el.innerHTML = isFilter ? '<option value="all">All Categories</option>' : "";
    for (const cat of state.categories) {
      if (isBudget && cat.type === "income") continue;
      const opt = document.createElement("option");
      opt.value = isFilter ? cat.name : String(cat.id);
      opt.textContent = cat.name;
      el.appendChild(opt);
    }
  }
}

function setDefaultDates() {
  const today = new Date().toISOString().slice(0, 10);
  const month = today.slice(0, 7);
  const qd = document.getElementById("quick-date");
  const md = document.getElementById("modal-txn-date");
  const bm = document.getElementById("budget-month");
  if (qd && !qd.value) qd.value = today;
  if (md && !md.value) md.value = today;
  if (bm && !bm.value) bm.value = month;
}

function switchView(viewName) {
  state.activeView = viewName;
  document.querySelectorAll(".view-section").forEach((s) => s.classList.add("hidden"));
  document.getElementById(`view-${viewName}`)?.classList.remove("hidden");
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });
  const [title, sub] = VIEW_META[viewName] || ["PennyPilot", ""];
  document.getElementById("view-title").textContent = title;
  document.getElementById("view-subtitle").textContent = sub;

  if (viewName === "transactions") loadTransactionsView();
  if (viewName === "budgets") loadBudgetsAndAlertsView();
  if (viewName === "analytics") loadAnalyticsView();
  if (viewName === "dsa") loadDsaLabView();
}

async function refreshAll() {
  await Promise.all([
    loadDashboardView(),
    loadNotificationsBadge(),
    loadTransactionsView(),
    loadBudgetsAndAlertsView(),
    loadAnalyticsView(),
  ]);
  if (state.activeView === "dsa") {
    await loadDsaLabView();
  }
}

async function loadNotificationsBadge() {
  try {
    const data = await api.getNotifications();
    const unread = data.unread_count || 0;
    document.getElementById("top-alert-count").textContent = String(unread);
    const navBadge = document.getElementById("nav-alert-badge");
    navBadge.textContent = String(unread);
    navBadge.classList.toggle("hidden", unread === 0);
  } catch (_) {}
}

async function loadDashboardView() {
  const [txnRes, monthlyRes, catRes] = await Promise.all([
    api.getTransactions({ sort_by: "date", sort_order: "desc" }),
    api.getMonthlyAnalytics(),
    api.getCategoryAnalytics("", "expense"),
  ]);

  const s = txnRes.summary;
  document.getElementById("kpi-income").textContent = formatINR(s.total_income);
  document.getElementById("kpi-expenses").textContent = formatINR(s.total_expenses);
  const balEl = document.getElementById("kpi-balance");
  balEl.textContent = formatINR(s.balance);
  balEl.className = `kpi-value num ${s.balance >= 0 ? "kpi-income" : "kpi-expense"}`;
  document.getElementById("kpi-txn-count").textContent = `${txnRes.total_count.toLocaleString("en-IN")} transactions tracked`;
  document.getElementById("kpi-savings").textContent = `${s.savings_rate.toFixed(1)}%`;

  const depth = txnRes.dsa_telemetry?.undo_stack_depth || 0;
  document.getElementById("undo-depth").textContent = String(depth);
  document.getElementById("undo-btn").disabled = depth === 0;

  renderCashflowChart("dash-cashflow-chart", monthlyRes.monthly || []);
  renderCategoryDoughnut("dash-category-chart", catRes.categories || []);

  // Top Spending Categories (Max-Heap)
  const topCatContainer = document.getElementById("dash-top-categories");
  const topCats = catRes.top_spending_categories || [];
  topCatContainer.innerHTML = topCats.length
    ? topCats
        .map(
          (c) => `
      <div class="list-row">
        <div>
          <span class="badge badge-info">#${c.rank}</span>
          <strong style="margin-left:0.4rem;">${escapeHtml(c.category)}</strong>
          <small style="color:var(--text-subtle); margin-left:0.4rem;">(${c.count} txns • ${c.share_pct}%)</small>
        </div>
        <strong class="num">${formatINR(c.total_amount)}</strong>
      </div>`
        )
        .join("")
    : `<p style="color:var(--text-subtle); margin:0;">Record expenses to see Max-Heap category rankings.</p>`;

  // Recent 5 transactions
  const recentContainer = document.getElementById("dash-recent-txns");
  const recent = (txnRes.transactions || []).slice(0, 5);
  recentContainer.innerHTML = recent.length
    ? recent
        .map(
          (t) => `
      <div class="list-row">
        <div>
          <strong>${escapeHtml(t.title)}</strong>
          <div style="font-size:0.78rem; color:var(--text-subtle);">
            <span class="cat-dot" style="background:${escapeHtml(t.category_color || "#10B981")}"></span>
            ${escapeHtml(t.category_name)} • ${escapeHtml(t.txn_date)}
          </div>
        </div>
        <strong class="num ${t.type === "income" ? "kpi-income" : "kpi-expense"}">
          ${t.type === "income" ? "+" : "-"}${formatINR(t.amount)}
        </strong>
      </div>`
        )
        .join("")
    : `<p style="color:var(--text-subtle); margin:0;">No transactions yet.</p>`;
}

function currentTxnFilters() {
  return {
    search: document.getElementById("txn-search").value.trim(),
    category: document.getElementById("txn-filter-cat").value,
    type: document.getElementById("txn-filter-type").value,
    sort_by: document.getElementById("txn-sort-by").value,
    sort_order: document.getElementById("txn-sort-order").value,
  };
}

async function loadTransactionsView() {
  const filters = currentTxnFilters();
  const data = await api.getTransactions(filters);
  state.transactions = data.transactions || [];

  const depth = data.dsa_telemetry?.undo_stack_depth || 0;
  document.getElementById("undo-depth").textContent = String(depth);
  document.getElementById("undo-btn").disabled = depth === 0;

  const sortM = data.dsa_telemetry?.sort || {};
  const searchM = data.dsa_telemetry?.search || {};
  const telemetryParts = [
    `Records: ${data.count}/${data.total_count}`,
    `Sort: ${sortM.algorithm || "Merge Sort"} (${sortM.sort_by || "date"} ${sortM.order || "desc"}, ${sortM.comparisons ?? 0} comps, ${sortM.duration_ms ?? 0} ms)`,
  ];
  if (filters.search) {
    const cmpText = searchM.linear_comparisons
      ? `${searchM.comparisons} Binary vs ${searchM.linear_comparisons} Linear comps`
      : `${searchM.comparisons ?? 0} comps`;
    telemetryParts.push(`Search: ${searchM.algorithm} (${cmpText})`);
  }
  document.getElementById("txn-telemetry").innerHTML = telemetryParts.map((p) => `<span>${escapeHtml(p)}</span>`).join("");

  const tbody = document.getElementById("txn-table-body");
  if (!state.transactions.length) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color:var(--text-subtle); padding:1.5rem;">No matching transactions found.</td></tr>`;
    return;
  }

  tbody.innerHTML = state.transactions
    .slice(0, 250)
    .map(
      (t) => `
    <tr>
      <td class="mono">${escapeHtml(t.txn_date)}</td>
      <td>
        <strong>${escapeHtml(t.title)}</strong>
        ${t.notes ? `<div style="font-size:0.75rem; color:var(--text-subtle);">${escapeHtml(t.notes)}</div>` : ""}
      </td>
      <td>
        <span class="cat-dot" style="background:${escapeHtml(t.category_color || "#10B981")}"></span>
        ${escapeHtml(t.category_name)}
      </td>
      <td>${escapeHtml(t.payment_method || "UPI")}</td>
      <td><span class="badge ${t.type === "income" ? "badge-safe" : "badge-exceeded"}">${escapeHtml(t.type)}</span></td>
      <td class="num" style="text-align:right; font-weight:650; color:${t.type === "income" ? "var(--income)" : "var(--expense)"};">
        ${t.type === "income" ? "+" : "-"}${formatINR(t.amount)}
      </td>
      <td style="text-align:right; white-space:nowrap;">
        <button class="btn btn-sm edit-txn-btn" data-id="${t.id}" type="button">Edit</button>
        <button class="btn btn-sm btn-danger delete-txn-btn" data-id="${t.id}" type="button">Delete</button>
      </td>
    </tr>`
    )
    .join("");

  if (state.transactions.length > 250) {
    tbody.innerHTML += `<tr><td colspan="7" style="text-align:center; color:var(--text-subtle);">Showing top 250 of ${state.transactions.length} records (use search/filter or Export CSV for all).</td></tr>`;
  }
}

async function loadBudgetsAndAlertsView() {
  const [bData, nData] = await Promise.all([api.getBudgets(), api.getNotifications()]);

  const bList = document.getElementById("budgets-list");
  const budgets = bData.budgets || [];
  bList.innerHTML = budgets.length
    ? budgets
        .map((b) => {
          const pct = Math.min(100, b.utilization_pct);
          const color = b.status === "exceeded" ? "var(--danger)" : b.status === "warning" ? "var(--warning)" : "var(--primary)";
          const badgeClass = b.status === "exceeded" ? "badge-exceeded" : b.status === "warning" ? "badge-warning" : "badge-safe";
          return `
        <div class="list-row" style="flex-direction:column; align-items:stretch;">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">
            <div>
              <strong>${escapeHtml(b.category_name)}</strong>
              <small style="color:var(--text-subtle); margin-left:0.4rem;">(${escapeHtml(b.month)})</small>
              <span class="badge ${badgeClass}" style="margin-left:0.4rem;">${b.utilization_pct}% used</span>
            </div>
            <button class="btn btn-sm btn-danger del-budget-btn" data-id="${b.id}" type="button">Remove</button>
          </div>
          <div class="progress-track">
            <div class="progress-fill" style="width:${pct}%; background:${color};"></div>
          </div>
          <div style="display:flex; justify-content:space-between; font-size:0.8rem; color:var(--text-muted);" class="mono">
            <span>Spent: ${formatINR(b.spent)}</span>
            <span>Limit: ${formatINR(b.monthly_limit)} (Alert @ ${b.alert_threshold}%)</span>
          </div>
        </div>`;
        })
        .join("")
    : `<p style="color:var(--text-subtle); margin:0;">No monthly budgets configured yet. Add one on the right.</p>`;

  const qStats = nData.queue_stats || {};
  document.getElementById("queue-stats-line").textContent =
    `FIFO Queue processed ${qStats.total_dequeued ?? 0} alert(s) • Complexity: ${qStats.time_complexity || "O(1)"}`;

  const nList = document.getElementById("notifications-list");
  const notifs = nData.notifications || [];
  nList.innerHTML = notifs.length
    ? notifs
        .map(
          (n) => `
      <div class="list-row" style="opacity:${n.is_read ? 0.65 : 1};">
        <div>
          <span class="badge badge-${escapeHtml(n.level)}">${escapeHtml(n.level.toUpperCase())}</span>
          <span style="margin-left:0.5rem;">${escapeHtml(n.message)}</span>
        </div>
        ${
          n.is_read
            ? `<small style="color:var(--text-subtle);">Read</small>`
            : `<button class="btn btn-sm mark-read-btn" data-id="${n.id}" type="button">Mark Read</button>`
        }
      </div>`
        )
        .join("")
    : `<p style="color:var(--text-subtle); margin:0;">No budget alerts triggered yet.</p>`;
}

async function loadAnalyticsView() {
  const month = document.getElementById("analytics-month").value;
  const type = document.getElementById("analytics-type").value;
  const [mData, cData] = await Promise.all([
    api.getMonthlyAnalytics(),
    api.getCategoryAnalytics(month, type),
  ]);

  renderCashflowChart("analytics-monthly-chart", mData.monthly || []);

  const tbody = document.getElementById("analytics-cat-tbody");
  const cats = cData.categories || [];
  tbody.innerHTML = cats.length
    ? cats
        .map(
          (c) => `
      <tr>
        <td><span class="badge badge-info">#${c.rank}</span></td>
        <td><span class="cat-dot" style="background:${escapeHtml(c.color)}"></span>${escapeHtml(c.category)}</td>
        <td class="num">${c.count}</td>
        <td class="num">${formatINR(c.avg_amount)}</td>
        <td class="num">${formatINR(c.max_expense)}</td>
        <td class="num" style="font-weight:650;">${formatINR(c.total_amount)}</td>
        <td class="num">${c.share_pct}%</td>
      </tr>`
        )
        .join("")
    : `<tr><td colspan="7" style="text-align:center; color:var(--text-subtle);">No data for selected filter.</td></tr>`;

  const topExpContainer = document.getElementById("analytics-top-expenses");
  const exps = cData.highest_expenses || [];
  topExpContainer.innerHTML = exps.length
    ? exps
        .map(
          (e, i) => `
      <div class="list-row">
        <div>
          <strong>#${i + 1} ${escapeHtml(e.title)}</strong>
          <div style="font-size:0.78rem; color:var(--text-subtle);">${escapeHtml(e.category_name)} • ${escapeHtml(e.txn_date)}</div>
        </div>
        <strong class="num kpi-expense">${formatINR(e.amount)}</strong>
      </div>`
        )
        .join("")
    : `<p style="color:var(--text-subtle); margin:0;">No expenses recorded yet.</p>`;
}

async function loadDsaLabView() {
  const [bench, structs, ml] = await Promise.all([
    state.lastBenchmark ? Promise.resolve(state.lastBenchmark) : api.getDsaBenchmark(),
    api.getDsaStructures(),
    api.getMlMetrics(),
  ]);
  state.lastBenchmark = bench;

  renderSearchBenchmarkChart("dsa-search-chart", bench.scaling_results || []);
  renderSortScalingChart("dsa-sort-chart", bench.scaling_results || []);

  document.getElementById("benchmark-tbody").innerHTML = (bench.scaling_results || [])
    .map(
      (r) => `
    <tr>
      <td class="num"><strong>${r.n.toLocaleString("en-IN")}</strong></td>
      <td class="num">${r.merge_sort_ms} ms</td>
      <td class="num">${r.linear_search_us} µs</td>
      <td class="num">${r.binary_search_us} µs</td>
      <td class="num">${r.linear_comparisons}</td>
      <td class="num">${r.binary_comparisons}</td>
      <td class="num"><span class="badge badge-safe">${r.search_speedup}x</span></td>
      <td class="num">${r.hashmap_group_ms} ms</td>
    </tr>`
    )
    .join("");

  const hm = structs.hash_map || {};
  const arr = structs.array || {};
  const stk = structs.undo_stack || {};
  const q = structs.notification_queue || {};
  document.getElementById("dsa-structures-summary").innerHTML = `
    <div class="list-row"><span>TransactionArray</span><strong class="mono">size=${arr.size}, cap=${arr.capacity}, resizes=${arr.resizes}</strong></div>
    <div class="list-row"><span>Category HashMap (FNV-1a)</span><strong class="mono">keys=${hm.size}, load=${hm.load_factor}, collisions=${hm.collisions}</strong></div>
    <div class="list-row"><span>UndoStack (LIFO)</span><strong class="mono">depth=${stk.depth}</strong></div>
    <div class="list-row"><span>NotificationQueue (FIFO)</span><strong class="mono">enqueued=${q.total_enqueued}, dequeued=${q.total_dequeued}</strong></div>
  `;
  renderHashBucketsChart("dsa-buckets-chart", hm.bucket_distribution || []);

  document.getElementById("complexity-tbody").innerHTML = (bench.complexity_reference || [])
    .map(
      (c) => `
    <tr>
      <td><strong>${escapeHtml(c.structure)}</strong></td>
      <td>${escapeHtml(c.operation)}</td>
      <td class="mono">${escapeHtml(c.time_complexity)}</td>
      <td class="mono">${escapeHtml(c.space_complexity)}</td>
    </tr>`
    )
    .join("");

  const m = ml.metrics || {};
  document.getElementById("ml-metrics-badge").textContent = `${ml.vocab_size || 0} tokens • ${ml.classes?.length || 11} classes`;
  document.getElementById("ml-stats-box").innerHTML = `
    <div class="list-row"><span>Algorithm</span><strong>${escapeHtml(m.algorithm || "Multinomial Naive Bayes")}</strong></div>
    <div class="list-row"><span>Test Split Accuracy</span><strong class="num kpi-income">${((m.accuracy || 0) * 100).toFixed(2)}%</strong></div>
    <div class="list-row"><span>Macro F1 Score</span><strong class="num">${((m.macro_f1 || 0) * 100).toFixed(2)}%</strong></div>
  `;
}

function openTransactionModal(txn = null) {
  document.getElementById("modal-title").textContent = txn ? "Edit Transaction" : "Add Transaction";
  document.getElementById("modal-txn-id").value = txn ? String(txn.id) : "";
  document.getElementById("modal-txn-title").value = txn ? txn.title : "";
  document.getElementById("modal-txn-type").value = txn ? txn.type : "expense";
  document.getElementById("modal-txn-amount").value = txn ? String(txn.amount) : "";
  document.getElementById("modal-txn-category").value = txn ? String(txn.category_id) : String(state.categories[0]?.id || 1);
  document.getElementById("modal-txn-date").value = txn ? txn.txn_date : new Date().toISOString().slice(0, 10);
  document.getElementById("modal-txn-method").value = txn ? txn.payment_method || "UPI" : "UPI";
  document.getElementById("modal-txn-notes").value = txn ? txn.notes || "" : "";
  document.getElementById("modal-ai-suggest").classList.add("hidden");
  document.getElementById("txn-modal").classList.remove("hidden");
}

function closeTransactionModal() {
  document.getElementById("txn-modal").classList.add("hidden");
}

async function handleAutoSuggest(inputEl, boxId, textId, targetKey) {
  const title = inputEl.value.trim();
  const box = document.getElementById(boxId);
  if (title.length < 3) {
    box.classList.add("hidden");
    return;
  }
  try {
    const pred = await api.suggestCategory(title);
    if (!pred || pred.confidence < 0.25) {
      box.classList.add("hidden");
      return;
    }
    state[targetKey] = pred;
    document.getElementById(textId).textContent = `Smart Categorizer: ${pred.category} (${(pred.confidence * 100).toFixed(0)}%)`;
    box.classList.remove("hidden");
  } catch (_) {}
}

function applySuggestion(suggestion, catSelectId, typeSelectId, boxId) {
  if (!suggestion) return;
  const match = state.categories.find((c) => c.name.toLowerCase() === suggestion.category.toLowerCase());
  if (match) document.getElementById(catSelectId).value = String(match.id);
  if (suggestion.suggested_type) document.getElementById(typeSelectId).value = suggestion.suggested_type;
  document.getElementById(boxId).classList.add("hidden");
}

async function triggerCsvExport() {
  try {
    const csv = await api.exportCsv(currentTxnFilters());
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `pennypilot_report_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast("CSV expense report downloaded.");
  } catch (err) {
    showToast(err.message, "error");
  }
}

async function enterWorkspace(user) {
  document.getElementById("auth-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");
  document.getElementById("user-name-label").textContent = user.name;
  document.getElementById("user-email-label").textContent = user.email;
  document.getElementById("runtime-mode-label").textContent =
    api.mode === "api" ? `Live API • ${api.dbBackend}` : `${api.dbBackend}`;

  const catRes = await api.getCategories();
  state.categories = catRes.categories || [];
  populateCategorySelects();
  setDefaultDates();
  await refreshAll();
}

function bindEvents() {
  // Auth tabs
  document.getElementById("tab-login").addEventListener("click", () => {
    document.getElementById("tab-login").classList.add("active");
    document.getElementById("tab-register").classList.remove("active");
    document.getElementById("login-form").classList.remove("hidden");
    document.getElementById("register-form").classList.add("hidden");
    showAuthError("");
  });
  document.getElementById("tab-register").addEventListener("click", () => {
    document.getElementById("tab-register").classList.add("active");
    document.getElementById("tab-login").classList.remove("active");
    document.getElementById("register-form").classList.remove("hidden");
    document.getElementById("login-form").classList.add("hidden");
    showAuthError("");
  });

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showAuthError("");
    try {
      const res = await api.login({
        email: document.getElementById("login-email").value,
        password: document.getElementById("login-password").value,
      });
      await enterWorkspace(res.user);
    } catch (err) {
      showAuthError(err.message);
    }
  });

  document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showAuthError("");
    try {
      const res = await api.register({
        name: document.getElementById("reg-name").value,
        email: document.getElementById("reg-email").value,
        password: document.getElementById("reg-password").value,
      });
      await enterWorkspace(res.user);
      showToast("Welcome to PennyPilot!");
    } catch (err) {
      showAuthError(err.message);
    }
  });

  document.getElementById("demo-login-btn").addEventListener("click", async () => {
    showAuthError("");
    try {
      const res = await api.launchDemoUser();
      await enterWorkspace(res.user);
      showToast("Signed in as demo user Aarav Sharma.");
    } catch (err) {
      showAuthError(err.message);
    }
  });

  document.getElementById("logout-btn").addEventListener("click", () => {
    api.clearSession();
    document.getElementById("app-shell").classList.add("hidden");
    document.getElementById("auth-screen").classList.remove("hidden");
  });

  // Navigation
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });
  document.getElementById("view-all-txns-btn").addEventListener("click", () => switchView("transactions"));
  document.getElementById("notif-jump-btn").addEventListener("click", () => switchView("budgets"));

  // Theme Toggle
  document.getElementById("theme-toggle-btn").addEventListener("click", (e) => {
    const html = document.documentElement;
    const isDark = html.getAttribute("data-theme") === "dark";
    html.setAttribute("data-theme", isDark ? "light" : "dark");
    e.target.textContent = isDark ? "Dark Mode" : "Light Mode";
    refreshAll();
  });

  // Quick Add + AI Categorizer
  const quickTitle = document.getElementById("quick-title");
  quickTitle.addEventListener("input", () =>
    handleAutoSuggest(quickTitle, "quick-ai-suggest", "quick-ai-text", "quickSuggestion")
  );
  document.getElementById("quick-ai-apply").addEventListener("click", () =>
    applySuggestion(state.quickSuggestion, "quick-category", "quick-type", "quick-ai-suggest")
  );

  document.getElementById("quick-txn-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api.createTransaction({
        title: document.getElementById("quick-title").value,
        type: document.getElementById("quick-type").value,
        amount: document.getElementById("quick-amount").value,
        category_id: document.getElementById("quick-category").value,
        txn_date: document.getElementById("quick-date").value,
        payment_method: document.getElementById("quick-method").value,
      });
      e.target.reset();
      setDefaultDates();
      document.getElementById("quick-ai-suggest").classList.add("hidden");
      showToast("Transaction recorded.");
      for (const a of res.alerts || []) showToast(a.message, "warning");
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Modal CRUD
  document.getElementById("sidebar-add-btn").addEventListener("click", () => openTransactionModal());
  document.getElementById("txn-add-btn").addEventListener("click", () => openTransactionModal());
  document.getElementById("modal-close-btn").addEventListener("click", closeTransactionModal);

  const modalTitle = document.getElementById("modal-txn-title");
  modalTitle.addEventListener("input", () =>
    handleAutoSuggest(modalTitle, "modal-ai-suggest", "modal-ai-text", "modalSuggestion")
  );
  document.getElementById("modal-ai-apply").addEventListener("click", () =>
    applySuggestion(state.modalSuggestion, "modal-txn-category", "modal-txn-type", "modal-ai-suggest")
  );

  document.getElementById("modal-txn-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("modal-txn-id").value;
    const payload = {
      title: document.getElementById("modal-txn-title").value,
      type: document.getElementById("modal-txn-type").value,
      amount: document.getElementById("modal-txn-amount").value,
      category_id: document.getElementById("modal-txn-category").value,
      txn_date: document.getElementById("modal-txn-date").value,
      payment_method: document.getElementById("modal-txn-method").value,
      notes: document.getElementById("modal-txn-notes").value,
    };
    try {
      const res = id ? await api.updateTransaction(id, payload) : await api.createTransaction(payload);
      closeTransactionModal();
      showToast(id ? "Transaction updated." : "Transaction created.");
      for (const a of res.alerts || []) showToast(a.message, "warning");
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Table Edit / Delete delegation
  document.getElementById("txn-table-body").addEventListener("click", async (e) => {
    const editBtn = e.target.closest(".edit-txn-btn");
    if (editBtn) {
      const txn = state.transactions.find((t) => t.id === Number(editBtn.dataset.id));
      if (txn) openTransactionModal(txn);
      return;
    }
    const delBtn = e.target.closest(".delete-txn-btn");
    if (delBtn) {
      try {
        await api.deleteTransaction(Number(delBtn.dataset.id));
        showToast("Transaction deleted (Undo Stack updated).");
        await refreshAll();
      } catch (err) {
        showToast(err.message, "error");
      }
    }
  });

  // Search / Sort / Filter controls
  ["txn-search", "txn-filter-cat", "txn-filter-type", "txn-sort-by", "txn-sort-order"].forEach((id) => {
    document.getElementById(id).addEventListener(id === "txn-search" ? "input" : "change", loadTransactionsView);
  });

  // Undo Stack button
  document.getElementById("undo-btn").addEventListener("click", async () => {
    try {
      const res = await api.undoTransaction();
      showToast(res.message);
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Seed 1,000 Benchmark Transactions
  document.getElementById("seed-1000-btn").addEventListener("click", async (e) => {
    e.target.disabled = true;
    try {
      const res = await api.seed1000Transactions();
      showToast(res.message);
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      e.target.disabled = false;
    }
  });

  // CSV Exports
  document.getElementById("sidebar-export-btn").addEventListener("click", triggerCsvExport);
  document.getElementById("txn-export-btn").addEventListener("click", triggerCsvExport);
  document.getElementById("analytics-export-btn").addEventListener("click", triggerCsvExport);

  // Budgets & Alerts
  document.getElementById("budget-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api.saveBudget({
        category_id: document.getElementById("budget-category").value,
        month: document.getElementById("budget-month").value,
        monthly_limit: document.getElementById("budget-limit").value,
        alert_threshold: document.getElementById("budget-threshold").value,
      });
      showToast("Monthly budget saved.");
      for (const a of res.alerts || []) showToast(a.message, "warning");
      await refreshAll();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("budgets-list").addEventListener("click", async (e) => {
    const btn = e.target.closest(".del-budget-btn");
    if (!btn) return;
    await api.deleteBudget(Number(btn.dataset.id));
    showToast("Budget removed.");
    await loadBudgetsAndAlertsView();
  });

  document.getElementById("notifications-list").addEventListener("click", async (e) => {
    const btn = e.target.closest(".mark-read-btn");
    if (!btn) return;
    await api.markNotificationRead(Number(btn.dataset.id));
    await Promise.all([loadBudgetsAndAlertsView(), loadNotificationsBadge()]);
  });

  document.getElementById("mark-all-read-btn").addEventListener("click", async () => {
    await api.markAllNotificationsRead();
    await Promise.all([loadBudgetsAndAlertsView(), loadNotificationsBadge()]);
  });

  // Analytics filters
  document.getElementById("analytics-month").addEventListener("change", loadAnalyticsView);
  document.getElementById("analytics-type").addEventListener("change", loadAnalyticsView);
  document.getElementById("analytics-clear-month").addEventListener("click", () => {
    document.getElementById("analytics-month").value = "";
    loadAnalyticsView();
  });

  // DSA & ML Lab
  document.getElementById("run-benchmark-btn").addEventListener("click", async () => {
    state.lastBenchmark = null;
    await loadDsaLabView();
    showToast("Benchmark updated.");
  });

  document.getElementById("ml-test-input").addEventListener("input", async (e) => {
    const val = e.target.value.trim();
    const out = document.getElementById("ml-test-output");
    if (!val) {
      out.textContent = "Type a description above to inspect class probabilities.";
      return;
    }
    const pred = await api.suggestCategory(val);
    const alts = (pred.alternatives || [])
      .map((a) => `${a.category} (${(a.confidence * 100).toFixed(1)}%)`)
      .join("  |  ");
    out.textContent = `Top Prediction: ${pred.category} [${pred.suggested_type}]  •  Candidates: ${alts}`;
  });
}

async function bootstrap() {
  bindEvents();
  await api.detectMode();
  document.getElementById("auth-runtime-note").textContent =
    api.mode === "api"
      ? `Connected to Flask Backend (${api.dbBackend})`
      : `Running in ${api.dbBackend} (Zero-backend browser engine with localStorage & JS DSA)`;

  const existingUser = api.getUser();
  if (existingUser && api.getToken()) {
    try {
      await enterWorkspace(existingUser);
      return;
    } catch (_) {
      api.clearSession();
    }
  }
}

bootstrap();
