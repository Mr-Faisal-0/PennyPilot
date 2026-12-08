/* Dual-Mode API Layer for PennyPilot:
 * 1. Live Flask + MySQL/SQLite REST API when served by Flask
 * 2. Full Interactive Browser Engine (using dsa.js + localStorage) on GitHub Pages
 */

import {
  PennyArray,
  PennyCategorizerJS,
  PennyHashMap,
  PennyMaxHeap,
  PennyNotificationQueue,
  PennyUndoStack,
  groupExpensesWithHashMap,
  mergeSortTransactions,
  runClientBenchmark,
  smartSearchClient,
} from "./dsa.js";

const TOKEN_KEY = "pennypilot_token";
const USER_KEY = "pennypilot_user";
const DEMO_DB_KEY = "pennypilot_demo_db_v1";

const DEFAULT_CATEGORIES = [
  { id: 1, name: "Food", type: "expense", color: "#F97316", icon: "utensils" },
  { id: 2, name: "Travel", type: "expense", color: "#0EA5E9", icon: "car" },
  { id: 3, name: "Education", type: "expense", color: "#8B5CF6", icon: "book" },
  { id: 4, name: "Shopping", type: "expense", color: "#EC4899", icon: "shopping-bag" },
  { id: 5, name: "Utilities & Bills", type: "expense", color: "#EAB308", icon: "zap" },
  { id: 6, name: "Housing & Rent", type: "expense", color: "#6366F1", icon: "home" },
  { id: 7, name: "Entertainment", type: "expense", color: "#14B8A6", icon: "film" },
  { id: 8, name: "Health & Wellness", type: "expense", color: "#EF4444", icon: "heart" },
  { id: 9, name: "Salary", type: "income", color: "#10B981", icon: "briefcase" },
  { id: 10, name: "Freelance & Stipend", type: "income", color: "#059669", icon: "laptop" },
  { id: 11, name: "Investments & Returns", type: "income", color: "#22C55E", icon: "trending-up" },
  { id: 12, name: "Other", type: "both", color: "#64748B", icon: "layers" },
];

function isoOffset(daysAgo) {
  const d = new Date();
  d.setDate(d.getDate() - daysAgo);
  return d.toISOString().slice(0, 10);
}

function buildStarterDemoTransactions(userId = 1) {
  const catByName = Object.fromEntries(DEFAULT_CATEGORIES.map((c) => [c.name, c]));
  const rows = [
    { title: "Monthly Software Engineer Salary", type: "income", amount: 85000, txn_date: isoOffset(22), category: "Salary", payment_method: "NEFT", notes: "Monthly salary credit" },
    { title: "Freelance Python API Sprint", type: "income", amount: 18500, txn_date: isoOffset(14), category: "Freelance & Stipend", payment_method: "UPI", notes: "Backend milestone" },
    { title: "Mutual Fund Dividend Payout", type: "income", amount: 4200, txn_date: isoOffset(9), category: "Investments & Returns", payment_method: "NetBanking", notes: "Quarterly payout" },
    { title: "2BHK Apartment Rent", type: "expense", amount: 18500, txn_date: isoOffset(20), category: "Housing & Rent", payment_method: "NetBanking", notes: "Monthly flat rent" },
    { title: "DMart Weekly Groceries", type: "expense", amount: 4250, txn_date: isoOffset(16), category: "Food", payment_method: "UPI", notes: "Fruits, rice, dal" },
    { title: "Swiggy Biryani Dinner", type: "expense", amount: 480, txn_date: isoOffset(6), category: "Food", payment_method: "UPI", notes: "Dinner order" },
    { title: "Namma Metro Card Recharge", type: "expense", amount: 1000, txn_date: isoOffset(12), category: "Travel", payment_method: "UPI", notes: "Monthly commute" },
    { title: "Uber Auto Ride to Office", type: "expense", amount: 245, txn_date: isoOffset(4), category: "Travel", payment_method: "UPI", notes: "Morning commute" },
    { title: "BESCOM Electricity Bill", type: "expense", amount: 1840, txn_date: isoOffset(10), category: "Utilities & Bills", payment_method: "UPI", notes: "Monthly power bill" },
    { title: "JioFiber Broadband Wi-Fi", type: "expense", amount: 999, txn_date: isoOffset(11), category: "Utilities & Bills", payment_method: "UPI", notes: "Internet plan" },
    { title: "Algorithms & DSA Textbook", type: "expense", amount: 1299, txn_date: isoOffset(7), category: "Education", payment_method: "Debit Card", notes: "Study reference" },
    { title: "Amazon Wireless Mouse", type: "expense", amount: 1499, txn_date: isoOffset(5), category: "Shopping", payment_method: "Credit Card", notes: "Work desk gear" },
    { title: "BookMyShow IMAX Movie Tickets", type: "expense", amount: 780, txn_date: isoOffset(3), category: "Entertainment", payment_method: "UPI", notes: "Weekend movie" },
    { title: "Apollo Pharmacy Vitamins", type: "expense", amount: 640, txn_date: isoOffset(2), category: "Health & Wellness", payment_method: "UPI", notes: "Supplements" },
    { title: "Campus Canteen Coffee & Dosa", type: "expense", amount: 180, txn_date: isoOffset(1), category: "Food", payment_method: "UPI", notes: "Snacks" },
  ];
  return rows.map((r, i) => {
    const c = catByName[r.category] || catByName.Other;
    return {
      id: i + 1,
      user_id: userId,
      category_id: c.id,
      category_name: c.name,
      category_color: c.color,
      category_icon: c.icon,
      title: r.title,
      type: r.type,
      amount: Number(r.amount),
      txn_date: r.txn_date,
      payment_method: r.payment_method,
      notes: r.notes,
    };
  });
}

class DemoEngine {
  constructor() {
    this.undoStack = new PennyUndoStack(50);
    this.notificationQueue = new PennyNotificationQueue();
    this.categorizer = new PennyCategorizerJS(null);
    this.sampleDataset = null;
    this._loadState();
  }

  async initAssets() {
    try {
      const res = await fetch("./data/categorizer_model.json");
      if (res.ok) {
        const model = await res.json();
        this.categorizer = new PennyCategorizerJS(model);
      }
    } catch (_) {
      /* optional in minimal offline test */
    }
  }

  _loadState() {
    const raw = localStorage.getItem(DEMO_DB_KEY);
    if (raw) {
      this.state = JSON.parse(raw);
      return;
    }
    const currentMonth = new Date().toISOString().slice(0, 7);
    this.state = {
      nextIds: { user: 2, txn: 16, budget: 4, notif: 3 },
      users: [
        { id: 1, name: "Aarav Sharma", email: "demo@pennypilot.in", password: "Demo@1234", created_at: new Date().toISOString() },
      ],
      transactions: buildStarterDemoTransactions(1),
      budgets: [
        { id: 1, user_id: 1, category_id: 1, category_name: "Food", category_color: "#F97316", month: currentMonth, monthly_limit: 5500, alert_threshold: 80 },
        { id: 2, user_id: 1, category_id: 4, category_name: "Shopping", category_color: "#EC4899", month: currentMonth, monthly_limit: 1800, alert_threshold: 80 },
        { id: 3, user_id: 1, category_id: 2, category_name: "Travel", category_color: "#0EA5E9", month: currentMonth, monthly_limit: 2500, alert_threshold: 80 },
      ],
      notifications: [
        { id: 1, user_id: 1, budget_id: 1, message: `Approaching limit for Food (${currentMonth}): spent ₹4,910.00 of ₹5,500.00 (89.3%).`, level: "warning", status: "processed", is_read: false, created_at: new Date().toISOString() },
        { id: 2, user_id: 1, budget_id: 2, message: `Approaching limit for Shopping (${currentMonth}): spent ₹1,499.00 of ₹1,800.00 (83.3%).`, level: "warning", status: "processed", is_read: false, created_at: new Date().toISOString() },
      ],
    };
    this._save();
  }

  _save() {
    localStorage.setItem(DEMO_DB_KEY, JSON.stringify(this.state));
  }

  _currentUser() {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : this.state.users[0];
  }

  _resolveCategory(payload) {
    if (payload.category_id) {
      const found = DEFAULT_CATEGORIES.find((c) => c.id === Number(payload.category_id));
      if (found) return found;
    }
    if (payload.category || payload.category_name) {
      const q = String(payload.category || payload.category_name).toLowerCase();
      const found = DEFAULT_CATEGORIES.find((c) => c.name.toLowerCase() === q);
      if (found) return found;
    }
    if (payload.title && this.categorizer.model) {
      const pred = this.categorizer.predict(payload.title);
      const found = DEFAULT_CATEGORIES.find((c) => c.name.toLowerCase() === pred.category.toLowerCase());
      if (found) return found;
    }
    return DEFAULT_CATEGORIES[DEFAULT_CATEGORIES.length - 1];
  }

  _evalBudgetAlerts(userId, categoryId, month) {
    const budget = this.state.budgets.find(
      (b) => b.user_id === userId && b.category_id === categoryId && b.month === month
    );
    if (!budget) return [];
    const spent = this.state.transactions
      .filter((t) => t.user_id === userId && t.type === "expense" && t.category_id === categoryId && t.txn_date.startsWith(month))
      .reduce((s, t) => s + Number(t.amount), 0);
    const pct = (spent / Number(budget.monthly_limit)) * 100;
    let alert = null;
    if (pct >= 100) {
      alert = {
        user_id: userId,
        budget_id: budget.id,
        level: "critical",
        message: `Budget exceeded for ${budget.category_name} (${month}): spent ₹${spent.toLocaleString("en-IN", { minimumFractionDigits: 2 })} of ₹${Number(budget.monthly_limit).toLocaleString("en-IN", { minimumFractionDigits: 2 })} (${pct.toFixed(1)}%).`,
      };
    } else if (pct >= Number(budget.alert_threshold)) {
      alert = {
        user_id: userId,
        budget_id: budget.id,
        level: "warning",
        message: `Approaching limit for ${budget.category_name} (${month}): spent ₹${spent.toLocaleString("en-IN", { minimumFractionDigits: 2 })} of ₹${Number(budget.monthly_limit).toLocaleString("en-IN", { minimumFractionDigits: 2 })} (${pct.toFixed(1)}%).`,
      };
    }
    if (!alert) return [];
    this.notificationQueue.enqueue(alert);
    const drained = this.notificationQueue.drain();
    const saved = [];
    for (const item of drained) {
      const row = {
        id: this.state.nextIds.notif++,
        ...item,
        status: "processed",
        is_read: false,
        created_at: new Date().toISOString(),
      };
      this.state.notifications.unshift(row);
      saved.push(row);
    }
    this._save();
    return saved;
  }

  register({ name, email, password }) {
    const cleanEmail = String(email || "").trim().toLowerCase();
    if (String(name || "").trim().length < 2) throw new Error("Name must be at least 2 characters.");
    if (!cleanEmail.includes("@")) throw new Error("Please enter a valid email address.");
    if (String(password || "").length < 6) throw new Error("Password must be at least 6 characters.");
    if (this.state.users.some((u) => u.email === cleanEmail)) throw new Error("Email already registered.");
    const user = {
      id: this.state.nextIds.user++,
      name: String(name).trim(),
      email: cleanEmail,
      password,
      created_at: new Date().toISOString(),
    };
    this.state.users.push(user);
    // Give new demo users starter transactions so charts aren't empty on first demo visit
    if (this.state.transactions.filter((t) => t.user_id === user.id).length === 0) {
      for (const t of buildStarterDemoTransactions(user.id)) {
        this.state.transactions.push({ ...t, id: this.state.nextIds.txn++ });
      }
    }
    this._save();
    const pub = { id: user.id, name: user.name, email: user.email };
    return { user: pub, token: `demo-token-${user.id}` };
  }

  login({ email, password }) {
    const cleanEmail = String(email || "").trim().toLowerCase();
    const user = this.state.users.find((u) => u.email === cleanEmail && u.password === password);
    if (!user) throw new Error("Invalid email or password.");
    const pub = { id: user.id, name: user.name, email: user.email };
    return { user: pub, token: `demo-token-${user.id}` };
  }

  getTransactions(params = {}) {
    const user = this._currentUser();
    const userRows = this.state.transactions.filter((t) => t.user_id === user.id);
    const arr = new PennyArray(Math.max(16, userRows.length));
    arr.extend(userRows);

    let totalIncome = 0;
    let totalExpenses = 0;
    for (const r of userRows) {
      if (r.type === "income") totalIncome += Number(r.amount);
      else totalExpenses += Number(r.amount);
    }

    let filtered = arr.toList();
    if (params.category && params.category !== "all") {
      const catQ = params.category.toLowerCase();
      filtered = filtered.filter((t) => t.category_name.toLowerCase() === catQ);
    }
    if (params.type && ["income", "expense"].includes(params.type)) {
      filtered = filtered.filter((t) => t.type === params.type);
    }
    if (params.start_date) filtered = filtered.filter((t) => t.txn_date >= params.start_date);
    if (params.end_date) filtered = filtered.filter((t) => t.txn_date <= params.end_date);

    let searchMetrics = { mode: "all", algorithm: "Pass-through", comparisons: 0 };
    if (params.search && params.search.trim()) {
      const sRes = smartSearchClient(filtered, params.search);
      filtered = sRes.matches;
      searchMetrics = sRes.metrics;
    }

    const reverse = (params.sort_order || "desc") !== "asc";
    const { sorted, metrics: sortMetrics } = mergeSortTransactions(filtered, params.sort_by || "date", reverse);
    const balance = totalIncome - totalExpenses;
    const savingsRate = totalIncome > 0 ? (balance / totalIncome) * 100 : 0;

    return {
      transactions: sorted,
      count: sorted.length,
      total_count: userRows.length,
      summary: {
        total_income: Number(totalIncome.toFixed(2)),
        total_expenses: Number(totalExpenses.toFixed(2)),
        balance: Number(balance.toFixed(2)),
        savings_rate: Number(savingsRate.toFixed(2)),
      },
      dsa_telemetry: {
        array: arr.stats(),
        search: searchMetrics,
        sort: sortMetrics,
        undo_stack_depth: this.undoStack.depth,
      },
    };
  }

  createTransaction(payload) {
    const user = this._currentUser();
    const amount = Number(payload.amount);
    if (!payload.title?.trim()) throw new Error("Title is required.");
    if (!Number.isFinite(amount) || amount <= 0) throw new Error("Amount must be positive.");
    const cat = this._resolveCategory(payload);
    const row = {
      id: this.state.nextIds.txn++,
      user_id: user.id,
      category_id: cat.id,
      category_name: cat.name,
      category_color: cat.color,
      category_icon: cat.icon,
      title: payload.title.trim(),
      type: payload.type || "expense",
      amount: Number(amount.toFixed(2)),
      txn_date: payload.txn_date || isoOffset(0),
      payment_method: payload.payment_method || "UPI",
      notes: payload.notes || "",
    };
    this.state.transactions.push(row);
    this.undoStack.push({ action: "CREATE", txn_id: row.id, before: null, after: { ...row } });
    this._save();
    const alerts = row.type === "expense" ? this._evalBudgetAlerts(user.id, cat.id, row.txn_date.slice(0, 7)) : [];
    return { transaction: row, alerts };
  }

  updateTransaction(id, payload) {
    const user = this._currentUser();
    const idx = this.state.transactions.findIndex((t) => t.id === Number(id) && t.user_id === user.id);
    if (idx === -1) throw new Error("Transaction not found.");
    const before = { ...this.state.transactions[idx] };
    const cat = payload.category || payload.category_id || payload.category_name ? this._resolveCategory(payload) : null;
    const updated = {
      ...before,
      title: payload.title !== undefined ? payload.title.trim() : before.title,
      type: payload.type || before.type,
      amount: payload.amount !== undefined ? Number(Number(payload.amount).toFixed(2)) : before.amount,
      txn_date: payload.txn_date || before.txn_date,
      payment_method: payload.payment_method || before.payment_method,
      notes: payload.notes !== undefined ? payload.notes : before.notes,
      category_id: cat ? cat.id : before.category_id,
      category_name: cat ? cat.name : before.category_name,
      category_color: cat ? cat.color : before.category_color,
    };
    this.state.transactions[idx] = updated;
    this.undoStack.push({ action: "UPDATE", txn_id: updated.id, before, after: { ...updated } });
    this._save();
    const alerts = updated.type === "expense" ? this._evalBudgetAlerts(user.id, updated.category_id, updated.txn_date.slice(0, 7)) : [];
    return { transaction: updated, alerts };
  }

  deleteTransaction(id) {
    const user = this._currentUser();
    const idx = this.state.transactions.findIndex((t) => t.id === Number(id) && t.user_id === user.id);
    if (idx === -1) throw new Error("Transaction not found.");
    const [removed] = this.state.transactions.splice(idx, 1);
    this.undoStack.push({ action: "DELETE", txn_id: removed.id, before: { ...removed }, after: null });
    this._save();
    return { deleted: removed };
  }

  undo() {
    const user = this._currentUser();
    const act = this.undoStack.pop();
    if (!act) throw new Error("Nothing to undo.");
    if (act.action === "CREATE") {
      this.state.transactions = this.state.transactions.filter((t) => !(t.id === act.txn_id && t.user_id === user.id));
    } else if (act.action === "UPDATE" && act.before) {
      const idx = this.state.transactions.findIndex((t) => t.id === act.txn_id && t.user_id === user.id);
      if (idx !== -1) this.state.transactions[idx] = act.before;
    } else if (act.action === "DELETE" && act.before) {
      this.state.transactions.push(act.before);
    }
    this._save();
    return {
      undone_action: act.action,
      message: `Undid ${act.action} for '${(act.before || act.after)?.title || act.txn_id}'.`,
      remaining_stack: this.undoStack.depth,
    };
  }

  async seedBenchmark1000() {
    const user = this._currentUser();
    if (!this.sampleDataset) {
      const res = await fetch("./data/sample_transactions.json");
      if (!res.ok) throw new Error("Unable to load sample 1,000 dataset.");
      this.sampleDataset = await res.json();
    }
    const catMap = Object.fromEntries(DEFAULT_CATEGORIES.map((c) => [c.name.toLowerCase(), c]));
    let inserted = 0;
    for (const item of this.sampleDataset) {
      const cat = catMap[(item.category_name || "other").toLowerCase()] || catMap.other;
      this.state.transactions.push({
        id: this.state.nextIds.txn++,
        user_id: user.id,
        category_id: cat.id,
        category_name: cat.name,
        category_color: cat.color,
        category_icon: cat.icon,
        title: item.title,
        type: item.type,
        amount: Number(item.amount),
        txn_date: item.txn_date,
        payment_method: item.payment_method || "UPI",
        notes: item.notes || "",
      });
      inserted += 1;
    }
    this._save();
    return { inserted, message: `Loaded ${inserted} sample transactions into browser demo ledger.` };
  }

  getMonthlyAnalytics() {
    const user = this._currentUser();
    const rows = this.state.transactions.filter((t) => t.user_id === user.id);
    const map = new PennyHashMap(32);
    let totalInc = 0;
    let totalExp = 0;
    for (const r of rows) {
      const m = r.txn_date.slice(0, 7);
      let b = map.get(m);
      if (!b) {
        b = { month: m, income: 0, expenses: 0, net: 0, count: 0 };
        map.put(m, b);
      }
      const amt = Number(r.amount);
      if (r.type === "income") {
        b.income = Number((b.income + amt).toFixed(2));
        totalInc += amt;
      } else {
        b.expenses = Number((b.expenses + amt).toFixed(2));
        totalExp += amt;
      }
      b.net = Number((b.income - b.expenses).toFixed(2));
      b.count += 1;
    }
    const monthly = map.items().map(([, v]) => v).sort((a, b) => a.month.localeCompare(b.month));
    return {
      monthly,
      totals: { income: Number(totalInc.toFixed(2)), expenses: Number(totalExp.toFixed(2)), balance: Number((totalInc - totalExp).toFixed(2)) },
      dsa_telemetry: { hash_map: map.stats() },
    };
  }

  getCategoryAnalytics(month = "", txnType = "expense") {
    const user = this._currentUser();
    let rows = this.state.transactions.filter((t) => t.user_id === user.id);
    if (month) rows = rows.filter((t) => t.txn_date.startsWith(month));
    const hm = groupExpensesWithHashMap(rows, txnType);
    let grandTotal = 0;
    const catRows = hm.items().map(([, v]) => {
      grandTotal += v.total_amount;
      return {
        category: v.category,
        color: v.color,
        total_amount: v.total_amount,
        count: v.count,
        avg_amount: Number((v.total_amount / v.count).toFixed(2)),
        max_expense: v.max_expense,
      };
    });
    for (const c of catRows) {
      c.share_pct = grandTotal > 0 ? Number(((c.total_amount / grandTotal) * 100).toFixed(2)) : 0;
    }
    const heap = new PennyMaxHeap("total_amount");
    heap.buildHeap(catRows);
    const ranked = heap.topK(catRows.length).map((item, idx) => ({ ...item, rank: idx + 1 }));

    const expRows = rows.filter((r) => r.type === "expense");
    const expHeap = new PennyMaxHeap("amount");
    expHeap.buildHeap(expRows);
    const highestExpenses = expHeap.topK(5);

    return {
      type: txnType,
      month: month || null,
      grand_total: Number(grandTotal.toFixed(2)),
      categories: ranked,
      top_spending_categories: ranked.slice(0, 5),
      highest_expenses: highestExpenses,
      dsa_telemetry: { hash_map: hm.stats() },
    };
  }

  getBudgets(month = "") {
    const user = this._currentUser();
    let list = this.state.budgets.filter((b) => b.user_id === user.id);
    if (month) list = list.filter((b) => b.month === month);
    const rows = this.state.transactions.filter((t) => t.user_id === user.id && t.type === "expense");
    const spendMap = new PennyHashMap(32);
    for (const r of rows) {
      const key = `${r.txn_date.slice(0, 7)}::${r.category_id}`;
      spendMap.put(key, Number(((spendMap.get(key, 0)) + Number(r.amount)).toFixed(2)));
    }
    return {
      budgets: list.map((b) => {
        const spent = spendMap.get(`${b.month}::${b.category_id}`, 0);
        const limit = Number(b.monthly_limit);
        const pct = limit > 0 ? Number(((spent / limit) * 100).toFixed(2)) : 0;
        const status = pct >= 100 ? "exceeded" : pct >= Number(b.alert_threshold) ? "warning" : "safe";
        return { ...b, spent, remaining: Number((limit - spent).toFixed(2)), utilization_pct: pct, status };
      }),
    };
  }

  upsertBudget(payload) {
    const user = this._currentUser();
    const cat = this._resolveCategory(payload);
    const month = payload.month || new Date().toISOString().slice(0, 7);
    const limit = Number(payload.monthly_limit);
    const threshold = Number(payload.alert_threshold || 80);
    if (!Number.isFinite(limit) || limit <= 0) throw new Error("Monthly limit must be positive.");

    let existing = this.state.budgets.find(
      (b) => b.user_id === user.id && b.category_id === cat.id && b.month === month
    );
    if (existing) {
      existing.monthly_limit = limit;
      existing.alert_threshold = threshold;
    } else {
      existing = {
        id: this.state.nextIds.budget++,
        user_id: user.id,
        category_id: cat.id,
        category_name: cat.name,
        category_color: cat.color,
        month,
        monthly_limit: limit,
        alert_threshold: threshold,
      };
      this.state.budgets.push(existing);
    }
    this._save();
    const alerts = this._evalBudgetAlerts(user.id, cat.id, month);
    const enriched = this.getBudgets(month).budgets.find((b) => b.id === existing.id);
    return { budget: enriched, alerts };
  }

  deleteBudget(id) {
    const user = this._currentUser();
    this.state.budgets = this.state.budgets.filter((b) => !(b.id === Number(id) && b.user_id === user.id));
    this._save();
    return { deleted: true };
  }

  getNotifications() {
    const user = this._currentUser();
    const list = this.state.notifications.filter((n) => n.user_id === user.id);
    return {
      notifications: list,
      unread_count: list.filter((n) => !n.is_read).length,
      queue_stats: this.notificationQueue.stats(),
    };
  }

  markNotificationRead(id) {
    const n = this.state.notifications.find((x) => x.id === Number(id));
    if (n) n.is_read = true;
    this._save();
    return { updated: true };
  }

  markAllNotificationsRead() {
    const user = this._currentUser();
    for (const n of this.state.notifications) {
      if (n.user_id === user.id) n.is_read = true;
    }
    this._save();
    return { updated: true };
  }

  getDsaStructures() {
    const user = this._currentUser();
    const rows = this.state.transactions.filter((t) => t.user_id === user.id);
    const arr = new PennyArray(Math.max(16, rows.length));
    arr.extend(rows);
    const hm = groupExpensesWithHashMap(rows, "expense");
    return {
      array: arr.stats(),
      undo_stack: { depth: this.undoStack.depth, recent_actions: this.undoStack.toList().slice(0, 10) },
      notification_queue: this.notificationQueue.stats(),
      hash_map: hm.stats(),
    };
  }

  getDsaBenchmark() {
    const user = this._currentUser();
    const rows = this.state.transactions.filter((t) => t.user_id === user.id);
    return runClientBenchmark([100, 500, 1000, 5000, 10000], rows);
  }

  getMlMetrics() {
    const m = this.categorizer.model;
    return {
      classes: m?.classes || DEFAULT_CATEGORIES.map((c) => c.name),
      vocab_size: m?.vocab?.length || 0,
      metrics: m?.metrics || { algorithm: "Multinomial Naive Bayes", accuracy: 0.9355, macro_f1: 0.936 },
    };
  }
}

export class PennyApiClient {
  constructor() {
    this.mode = "demo";
    this.dbBackend = "Browser Demo";
    this.demo = new DemoEngine();
  }

  async detectMode() {
    await this.demo.initAssets();
    const isStaticHost =
      window.location.protocol === "file:" || window.location.hostname.endsWith("github.io");
    if (isStaticHost) {
      this.mode = "demo";
      this.dbBackend = "GitHub Pages Demo";
      return;
    }
    try {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), 1400);
      const res = await fetch("/api/health", { signal: ctrl.signal });
      clearTimeout(timer);
      if (res.ok) {
        const data = await res.json();
        this.mode = "api";
        this.dbBackend = data.db_backend === "mysql" ? "MySQL" : "SQLite Dev";
        return;
      }
    } catch (_) {
      /* fallback to interactive demo mode */
    }
    this.mode = "demo";
    this.dbBackend = "Interactive Demo";
  }

  getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }

  getUser() {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  }

  setSession(user, token) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    localStorage.setItem(TOKEN_KEY, token);
  }

  clearSession() {
    localStorage.removeItem(USER_KEY);
    localStorage.removeItem(TOKEN_KEY);
  }

  async _fetch(path, options = {}) {
    const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
    const token = this.getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
    const res = await fetch(path, { ...options, headers });
    const contentType = res.headers.get("content-type") || "";
    const payload = contentType.includes("application/json") ? await res.json() : await res.text();
    if (!res.ok) {
      if (res.status === 401) this.clearSession();
      throw new Error(payload?.error || `Request failed (${res.status})`);
    }
    return payload;
  }

  async register(data) {
    const res = this.mode === "api"
      ? await this._fetch("/api/auth/register", { method: "POST", body: JSON.stringify(data) })
      : this.demo.register(data);
    this.setSession(res.user, res.token);
    return res;
  }

  async login(data) {
    const res = this.mode === "api"
      ? await this._fetch("/api/auth/login", { method: "POST", body: JSON.stringify(data) })
      : this.demo.login(data);
    this.setSession(res.user, res.token);
    return res;
  }

  async launchDemoUser() {
    try {
      return await this.login({ email: "demo@pennypilot.in", password: "Demo@1234" });
    } catch (_) {
      return await this.register({ name: "Aarav Sharma", email: "demo@pennypilot.in", password: "Demo@1234" });
    }
  }

  async getCategories() {
    if (this.mode === "api") return this._fetch("/api/categories");
    return { categories: DEFAULT_CATEGORIES };
  }

  async getTransactions(params = {}) {
    if (this.mode === "api") {
      const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v !== undefined));
      return this._fetch(`/api/transactions?${qs.toString()}`);
    }
    return this.demo.getTransactions(params);
  }

  async createTransaction(payload) {
    if (this.mode === "api") return this._fetch("/api/transactions", { method: "POST", body: JSON.stringify(payload) });
    return this.demo.createTransaction(payload);
  }

  async updateTransaction(id, payload) {
    if (this.mode === "api") return this._fetch(`/api/transactions/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    return this.demo.updateTransaction(id, payload);
  }

  async deleteTransaction(id) {
    if (this.mode === "api") return this._fetch(`/api/transactions/${id}`, { method: "DELETE" });
    return this.demo.deleteTransaction(id);
  }

  async undoTransaction() {
    if (this.mode === "api") return this._fetch("/api/transactions/undo", { method: "POST" });
    return this.demo.undo();
  }

  async seed1000Transactions() {
    if (this.mode === "api") return this._fetch("/api/transactions/seed-benchmark", { method: "POST", body: JSON.stringify({ count: 1000 }) });
    return this.demo.seedBenchmark1000();
  }

  async suggestCategory(title) {
    if (this.mode === "api") return this._fetch("/api/transactions/suggest-category", { method: "POST", body: JSON.stringify({ title }) });
    return this.demo.categorizer.predict(title);
  }

  async getMonthlyAnalytics() {
    if (this.mode === "api") return this._fetch("/api/analytics/monthly");
    return this.demo.getMonthlyAnalytics();
  }

  async getCategoryAnalytics(month = "", type = "expense") {
    if (this.mode === "api") {
      const qs = new URLSearchParams({ type });
      if (month) qs.set("month", month);
      return this._fetch(`/api/analytics/categories?${qs.toString()}`);
    }
    return this.demo.getCategoryAnalytics(month, type);
  }

  async getBudgets(month = "") {
    if (this.mode === "api") {
      const qs = month ? `?month=${encodeURIComponent(month)}` : "";
      return this._fetch(`/api/budgets${qs}`);
    }
    return this.demo.getBudgets(month);
  }

  async saveBudget(payload) {
    if (this.mode === "api") return this._fetch("/api/budgets", { method: "POST", body: JSON.stringify(payload) });
    return this.demo.upsertBudget(payload);
  }

  async deleteBudget(id) {
    if (this.mode === "api") return this._fetch(`/api/budgets/${id}`, { method: "DELETE" });
    return this.demo.deleteBudget(id);
  }

  async getNotifications() {
    if (this.mode === "api") return this._fetch("/api/notifications");
    return this.demo.getNotifications();
  }

  async markNotificationRead(id) {
    if (this.mode === "api") return this._fetch(`/api/notifications/${id}/read`, { method: "POST" });
    return this.demo.markNotificationRead(id);
  }

  async markAllNotificationsRead() {
    if (this.mode === "api") return this._fetch("/api/notifications/read-all", { method: "POST" });
    return this.demo.markAllNotificationsRead();
  }

  async getDsaStructures() {
    if (this.mode === "api") return this._fetch("/api/dsa/structures");
    return this.demo.getDsaStructures();
  }

  async getDsaBenchmark() {
    if (this.mode === "api") return this._fetch("/api/dsa/benchmark");
    return this.demo.getDsaBenchmark();
  }

  async getMlMetrics() {
    if (this.mode === "api") return this._fetch("/api/ml/metrics");
    return this.demo.getMlMetrics();
  }

  async exportCsv(params = {}) {
    if (this.mode === "api") {
      const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v !== undefined));
      const res = await fetch(`/api/transactions/export?${qs.toString()}`, {
        headers: { Authorization: `Bearer ${this.getToken()}` },
      });
      if (!res.ok) throw new Error("CSV export failed.");
      return await res.text();
    }
    const { transactions } = this.demo.getTransactions(params);
    const esc = (v) => {
      let s = String(v ?? "");
      if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
      return `"${s.replace(/"/g, '""')}"`;
    };
    const header = ["ID", "Date", "Title", "Category", "Type", "Amount (INR)", "Payment Method", "Notes"].join(",");
    const lines = transactions.map((t) =>
      [t.id, esc(t.txn_date), esc(t.title), esc(t.category_name), esc(t.type), Number(t.amount).toFixed(2), esc(t.payment_method), esc(t.notes)].join(",")
    );
    return [header, ...lines].join("\n");
  }
}
