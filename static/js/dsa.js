/* PennyPilot Client-Side Data Structures, Algorithms & ML Engine
 * Powers interactive DSA Lab visualizations and GitHub Pages Standalone Mode.
 */

export class PennyArray {
  constructor(initialCapacity = 16) {
    this.capacity = Math.max(4, initialCapacity);
    this.size = 0;
    this.data = new Array(this.capacity);
    this.resizes = 0;
  }

  append(item) {
    if (this.size >= this.capacity) {
      const next = new Array(this.capacity * 2);
      for (let i = 0; i < this.size; i++) next[i] = this.data[i];
      this.data = next;
      this.capacity *= 2;
      this.resizes += 1;
    }
    this.data[this.size++] = item;
  }

  extend(items) {
    for (const item of items) this.append(item);
  }

  toList() {
    return this.data.slice(0, this.size);
  }

  stats() {
    return {
      size: this.size,
      capacity: this.capacity,
      resizes: this.resizes,
      utilization: this.capacity ? Number((this.size / this.capacity).toFixed(3)) : 0,
    };
  }
}

export class PennyHashMap {
  constructor(initialCapacity = 16) {
    this.capacity = Math.max(8, initialCapacity);
    this.buckets = Array.from({ length: this.capacity }, () => []);
    this.size = 0;
    this.collisions = 0;
    this.resizes = 0;
  }

  static fnv1aHash(key) {
    let hash = 0x811c9dc5;
    const str = String(key);
    for (let i = 0; i < str.length; i++) {
      hash ^= str.charCodeAt(i);
      hash = Math.imul(hash, 0x01000193) >>> 0;
    }
    return hash >>> 0;
  }

  _bucketIndex(key) {
    return PennyHashMap.fnv1aHash(key) % this.capacity;
  }

  _rehash(newCapacity) {
    const old = this.buckets;
    this.capacity = newCapacity;
    this.buckets = Array.from({ length: newCapacity }, () => []);
    this.size = 0;
    this.collisions = 0;
    this.resizes += 1;
    for (const bucket of old) {
      for (const entry of bucket) this.put(entry.key, entry.value);
    }
  }

  put(key, value) {
    const k = String(key);
    const idx = this._bucketIndex(k);
    const bucket = this.buckets[idx];
    for (const entry of bucket) {
      if (entry.key === k) {
        entry.value = value;
        return;
      }
    }
    if (bucket.length > 0) this.collisions += 1;
    bucket.push({ key: k, value });
    this.size += 1;
    if (this.size / this.capacity > 0.75) {
      this._rehash(this.capacity * 2);
    }
  }

  get(key, fallback = null) {
    const k = String(key);
    const bucket = this.buckets[this._bucketIndex(k)];
    for (const entry of bucket) {
      if (entry.key === k) return entry.value;
    }
    return fallback;
  }

  items() {
    const out = [];
    for (const bucket of this.buckets) {
      for (const entry of bucket) out.push([entry.key, entry.value]);
    }
    return out;
  }

  bucketDistribution() {
    return this.buckets.map((b) => b.length);
  }

  stats() {
    const dist = this.bucketDistribution();
    return {
      size: this.size,
      capacity: this.capacity,
      load_factor: this.capacity ? Number((this.size / this.capacity).toFixed(3)) : 0,
      collisions: this.collisions,
      resizes: this.resizes,
      max_chain_length: dist.length ? Math.max(...dist) : 0,
      non_empty_buckets: dist.filter((x) => x > 0).length,
      bucket_distribution: dist,
    };
  }
}

export class PennyUndoStack {
  constructor(maxSize = 50) {
    this.maxSize = maxSize;
    this.items = [];
  }
  push(action) {
    if (this.items.length >= this.maxSize) this.items.shift();
    this.items.push({ ...action, timestamp: new Date().toISOString() });
  }
  pop() {
    return this.items.length ? this.items.pop() : null;
  }
  toList() {
    return [...this.items].reverse();
  }
  get depth() {
    return this.items.length;
  }
}

export class PennyNotificationQueue {
  constructor() {
    this.head = null;
    this.tail = null;
    this.size = 0;
    this.totalEnqueued = 0;
    this.totalDequeued = 0;
  }
  enqueue(item) {
    const node = { value: item, next: null };
    if (!this.tail) {
      this.head = node;
      this.tail = node;
    } else {
      this.tail.next = node;
      this.tail = node;
    }
    this.size += 1;
    this.totalEnqueued += 1;
  }
  dequeue() {
    if (!this.head) return null;
    const node = this.head;
    this.head = node.next;
    if (!this.head) this.tail = null;
    this.size -= 1;
    this.totalDequeued += 1;
    return node.value;
  }
  drain() {
    const list = [];
    while (this.size > 0) list.push(this.dequeue());
    return list;
  }
  stats() {
    return {
      pending: this.size,
      total_enqueued: this.totalEnqueued,
      total_dequeued: this.totalDequeued,
      time_complexity: "O(1) enqueue / O(1) dequeue",
    };
  }
}

export function mergeSortTransactions(items, sortBy = "date", reverse = false) {
  const t0 = performance.now();
  const n = items.length;
  if (n <= 1) {
    return {
      sorted: [...items],
      metrics: {
        algorithm: "Merge Sort",
        sort_by: sortBy,
        order: reverse ? "desc" : "asc",
        n,
        comparisons: 0,
        merge_steps: 0,
        duration_ms: 0,
        time_complexity: "O(n log n)",
      },
    };
  }

  const keyFn = (t) => {
    const k = (sortBy || "date").toLowerCase();
    if (k === "amount") return Number(t.amount || 0);
    if (k === "category" || k === "category_name") return String(t.category_name || t.category || "").toLowerCase();
    if (k === "title") return String(t.title || "").toLowerCase();
    return String(t.txn_date || "");
  };

  let arr = items.map((item, idx) => ({ key: keyFn(item), idx, item }));
  const buffer = new Array(n);
  let comparisons = 0;
  let mergeSteps = 0;

  for (let width = 1; width < n; width *= 2) {
    for (let left = 0; left < n; left += 2 * width) {
      const mid = Math.min(left + width, n);
      const right = Math.min(left + 2 * width, n);
      if (mid >= right) continue;
      let i = left;
      let j = mid;
      let k = left;
      while (i < mid && j < right) {
        comparisons += 1;
        const takeLeft = reverse ? arr[i].key >= arr[j].key : arr[i].key <= arr[j].key;
        if (takeLeft) {
          buffer[k++] = arr[i++];
        } else {
          buffer[k++] = arr[j++];
        }
        mergeSteps += 1;
      }
      while (i < mid) {
        buffer[k++] = arr[i++];
        mergeSteps += 1;
      }
      while (j < right) {
        buffer[k++] = arr[j++];
        mergeSteps += 1;
      }
      for (let x = left; x < right; x++) arr[x] = buffer[x];
    }
  }

  const elapsedMs = Number((performance.now() - t0).toFixed(4));
  return {
    sorted: arr.map((e) => e.item),
    metrics: {
      algorithm: "Merge Sort",
      sort_by: sortBy,
      order: reverse ? "desc" : "asc",
      n,
      comparisons,
      merge_steps: mergeSteps,
      duration_ms: elapsedMs,
      time_complexity: "O(n log n)",
    },
  };
}

export function linearSearchByAmount(transactions, targetAmount, tolerance = 0.005) {
  const t0 = performance.now();
  const matches = [];
  let comparisons = 0;
  for (const txn of transactions) {
    comparisons += 1;
    if (Math.abs(Number(txn.amount) - targetAmount) <= tolerance) matches.push(txn);
  }
  const durationNs = Math.round((performance.now() - t0) * 1_000_000);
  return { matches, comparisons, duration_ns: durationNs };
}

export function binarySearchByAmount(sortedTransactions, targetAmount, tolerance = 0.005) {
  const t0 = performance.now();
  const n = sortedTransactions.length;
  let comparisons = 0;
  let low = 0;
  let high = n - 1;
  let firstIdx = n;
  const lower = targetAmount - tolerance;

  while (low <= high) {
    const mid = (low + high) >> 1;
    comparisons += 1;
    if (Number(sortedTransactions[mid].amount) >= lower) {
      firstIdx = mid;
      high = mid - 1;
    } else {
      low = mid + 1;
    }
  }

  const matches = [];
  let idx = firstIdx;
  const upper = targetAmount + tolerance;
  while (idx < n) {
    comparisons += 1;
    if (Number(sortedTransactions[idx].amount) <= upper) {
      matches.push(sortedTransactions[idx]);
      idx += 1;
    } else {
      break;
    }
  }
  const durationNs = Math.round((performance.now() - t0) * 1_000_000);
  return { matches, comparisons, duration_ns: durationNs };
}

export function smartSearchClient(transactions, query) {
  const q = (query || "").trim();
  if (!q) {
    return {
      matches: [...transactions],
      metrics: { mode: "all", algorithm: "Pass-through", comparisons: 0, time_complexity: "O(1)" },
    };
  }

  const numericStr = q.replace(/[₹,\s]/g, "");
  if (/^\d+(\.\d+)?$/.test(numericStr)) {
    const target = Number(numericStr);
    const { sorted } = mergeSortTransactions(transactions, "amount", false);
    const bin = binarySearchByAmount(sorted, target);
    const lin = linearSearchByAmount(transactions, target);
    return {
      matches: bin.matches,
      metrics: {
        mode: "binary_amount",
        algorithm: "Binary Search",
        comparisons: bin.comparisons,
        linear_comparisons: lin.comparisons,
        duration_ns: bin.duration_ns,
        time_complexity: "O(log n)",
      },
    };
  }

  const lowerQ = q.toLowerCase();
  const { sorted } = mergeSortTransactions(transactions, "title", false);
  let comparisons = 0;
  let low = 0;
  let high = sorted.length - 1;
  let firstIdx = sorted.length;
  while (low <= high) {
    const mid = (low + high) >> 1;
    comparisons += 1;
    if (String(sorted[mid].title || "").toLowerCase() >= lowerQ) {
      firstIdx = mid;
      high = mid - 1;
    } else {
      low = mid + 1;
    }
  }

  const seen = new Set();
  const matches = [];
  let idx = firstIdx;
  while (idx < sorted.length) {
    comparisons += 1;
    const t = sorted[idx];
    if (String(t.title || "").toLowerCase().startsWith(lowerQ)) {
      matches.push(t);
      seen.add(t.id);
      idx += 1;
    } else {
      break;
    }
  }

  for (const t of transactions) {
    comparisons += 1;
    if (seen.has(t.id)) continue;
    const hay = `${t.title || ""} ${t.category_name || ""} ${t.notes || ""}`.toLowerCase();
    if (hay.includes(lowerQ)) {
      matches.push(t);
      seen.add(t.id);
    }
  }

  return {
    matches,
    metrics: {
      mode: "smart_text",
      algorithm: "Binary Prefix Search + Category Filter",
      comparisons,
      time_complexity: "O(log n + k) prefix / O(n) substring",
    },
  };
}

export class PennyMaxHeap {
  constructor(priorityKey = "total_amount") {
    this.heap = [];
    this.priorityKey = priorityKey;
    this.comparisons = 0;
  }

  _val(item) {
    return Number(item[this.priorityKey] || 0);
  }

  _siftDown(idx) {
    const n = this.heap.length;
    while (true) {
      let largest = idx;
      const l = 2 * idx + 1;
      const r = 2 * idx + 2;
      if (l < n) {
        this.comparisons += 1;
        if (this._val(this.heap[l]) > this._val(this.heap[largest])) largest = l;
      }
      if (r < n) {
        this.comparisons += 1;
        if (this._val(this.heap[r]) > this._val(this.heap[largest])) largest = r;
      }
      if (largest !== idx) {
        [this.heap[idx], this.heap[largest]] = [this.heap[largest], this.heap[idx]];
        idx = largest;
      } else break;
    }
  }

  buildHeap(items) {
    this.heap = items.map((x) => ({ ...x }));
    for (let i = Math.floor(this.heap.length / 2) - 1; i >= 0; i--) {
      this._siftDown(i);
    }
  }

  pop() {
    if (!this.heap.length) return null;
    const top = this.heap[0];
    const last = this.heap.pop();
    if (this.heap.length) {
      this.heap[0] = last;
      this._siftDown(0);
    }
    return top;
  }

  topK(k) {
    const res = [];
    const limit = Math.min(k, this.heap.length);
    for (let i = 0; i < limit; i++) res.push(this.pop());
    return res;
  }
}

export function groupExpensesWithHashMap(transactions, txnType = "expense") {
  const map = new PennyHashMap(32);
  for (const t of transactions) {
    if (txnType && t.type !== txnType) continue;
    const cat = t.category_name || "Other";
    const amt = Number(t.amount || 0);
    const existing = map.get(cat);
    if (!existing) {
      map.put(cat, {
        category: cat,
        color: t.category_color || "#10B981",
        total_amount: Number(amt.toFixed(2)),
        count: 1,
        max_expense: Number(amt.toFixed(2)),
      });
    } else {
      existing.total_amount = Number((existing.total_amount + amt).toFixed(2));
      existing.count += 1;
      if (amt > existing.max_expense) existing.max_expense = Number(amt.toFixed(2));
    }
  }
  return map;
}

export function runClientBenchmark(sizes = [100, 500, 1000, 5000, 10000], liveTxns = []) {
  const sampleCats = [
    ["Food", "#F97316", 60, 1800],
    ["Travel", "#0EA5E9", 40, 4500],
    ["Education", "#8B5CF6", 300, 18000],
    ["Shopping", "#EC4899", 250, 8500],
    ["Utilities & Bills", "#EAB308", 200, 4200],
    ["Housing & Rent", "#6366F1", 6000, 22000],
  ];

  const makeDataset = (count) => {
    const out = new Array(count);
    let seed = 42;
    const nextRand = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };
    for (let i = 0; i < count; i++) {
      const c = sampleCats[Math.floor(nextRand() * sampleCats.length)];
      const amt = Number((c[2] + nextRand() * (c[3] - c[2])).toFixed(2));
      out[i] = {
        id: i + 1,
        title: `${c[0]} Item #${i + 1}`,
        type: i % 14 === 0 ? "income" : "expense",
        amount: amt,
        txn_date: `2026-${String((i % 12) + 1).padStart(2, "0")}-${String((i % 28) + 1).padStart(2, "0")}`,
        category_name: c[0],
        category_color: c[1],
      };
    }
    return out;
  };

  const scaling_results = sizes.map((n) => {
    const data = makeDataset(n);
    const arr = new PennyArray(16);
    arr.extend(data);
    const { sorted, metrics: sortM } = mergeSortTransactions(arr.toList(), "amount", false);
    const target = Number(sorted[Math.max(0, Math.floor(n * 0.75) - 1)].amount);

    const trials = 40;
    const tLin0 = performance.now();
    let linComp = 0;
    for (let r = 0; r < trials; r++) linComp = linearSearchByAmount(sorted, target).comparisons;
    const linUs = ((performance.now() - tLin0) * 1000) / trials;

    const tBin0 = performance.now();
    let binComp = 0;
    for (let r = 0; r < trials; r++) binComp = binarySearchByAmount(sorted, target).comparisons;
    const binUs = Math.max(0.1, ((performance.now() - tBin0) * 1000) / trials);

    const tHm0 = performance.now();
    const hm = groupExpensesWithHashMap(data, "expense");
    const hmMs = Number((performance.now() - tHm0).toFixed(4));

    const cats = hm.items().map(([, v]) => v);
    const tHeap0 = performance.now();
    const heap = new PennyMaxHeap("total_amount");
    heap.buildHeap(cats);
    const topCats = heap.topK(5);
    const heapUs = Number(((performance.now() - tHeap0) * 1000).toFixed(3));

    return {
      n,
      array_resizes: arr.resizes,
      merge_sort_ms: sortM.duration_ms,
      merge_sort_comparisons: sortM.comparisons,
      linear_search_us: Number(linUs.toFixed(3)),
      linear_comparisons: linComp,
      binary_search_us: Number(binUs.toFixed(3)),
      binary_comparisons: binComp,
      search_speedup: Number((linUs / binUs).toFixed(2)),
      comparison_reduction: Number((linComp / Math.max(1, binComp)).toFixed(2)),
      hashmap_group_ms: hmMs,
      hashmap_collisions: hm.stats().collisions,
      heap_top_categories_us: heapUs,
      top_category: topCats[0]?.category || "N/A",
    };
  });

  return {
    benchmark_sizes: sizes,
    scaling_results,
    live_dataset_analysis: liveTxns.length
      ? {
          n: liveTxns.length,
          search_comparison: (() => {
            const { sorted } = mergeSortTransactions(liveTxns, "amount", false);
            const target = Number(sorted[Math.floor(sorted.length * 0.75)].amount);
            const lin = linearSearchByAmount(sorted, target);
            const bin = binarySearchByAmount(sorted, target);
            return {
              linear: { comparisons: lin.comparisons, avg_us: Number((lin.duration_ns / 1000).toFixed(3)) },
              binary: { comparisons: bin.comparisons, avg_us: Number((bin.duration_ns / 1000).toFixed(3)) },
              speedup: Number((lin.comparisons / Math.max(1, bin.comparisons)).toFixed(2)),
            };
          })(),
        }
      : null,
    complexity_reference: [
      { structure: "Array / Dynamic List", operation: "Append / Indexed Read", time_complexity: "O(1) amortized / O(1)", space_complexity: "O(n)" },
      { structure: "Hash Map (FNV-1a Chaining)", operation: "Group Expenses by Category", time_complexity: "O(n) total, O(1) avg lookup", space_complexity: "O(c) categories" },
      { structure: "Stack (LIFO)", operation: "Push / Undo Transaction Action", time_complexity: "O(1)", space_complexity: "O(k) history limit" },
      { structure: "Queue (FIFO Linked)", operation: "Enqueue / Process Budget Alert", time_complexity: "O(1)", space_complexity: "O(m) pending alerts" },
      { structure: "Merge Sort (Bottom-Up)", operation: "Sort Transactions (Date/Amount/Category)", time_complexity: "O(n log n) worst-case", space_complexity: "O(n)" },
      { structure: "Binary Search", operation: "Find Amount/Date/Prefix in Sorted Data", time_complexity: "O(log n)", space_complexity: "O(1)" },
      { structure: "Linear Search (Baseline)", operation: "Unsorted Sequential Scan", time_complexity: "O(n)", space_complexity: "O(1)" },
      { structure: "Binary Max-Heap / Priority Queue", operation: "Extract Top-K Spending Categories", time_complexity: "O(c + k log c)", space_complexity: "O(c)" },
    ],
  };
}

const STOPWORDS = new Set(["the", "a", "an", "for", "to", "from", "at", "in", "on", "of", "and", "with", "via", "by", "rs", "inr"]);

export class PennyCategorizerJS {
  constructor(modelPayload = null) {
    this.model = modelPayload;
    if (this.model) this.vocabSet = new Set(this.model.vocab || []);
  }

  tokenize(text) {
    const cleaned = String(text || "").toLowerCase().replace(/[^a-z0-9\s]/g, " ");
    const words = cleaned.split(/\s+/).filter((w) => w && !STOPWORDS.has(w) && !/^\d+$/.test(w));
    if (!words.length) return [];
    const tokens = [...words];
    for (let i = 0; i < words.length - 1; i++) tokens.push(`${words[i]}_${words[i + 1]}`);
    return tokens;
  }

  predict(title, topK = 3) {
    if (!this.model || !this.model.classes?.length) {
      return { category: "Other", suggested_type: "expense", confidence: 0, alternatives: [] };
    }
    const tokens = this.tokenize(title);
    if (!tokens.length) {
      return { category: "Other", suggested_type: "expense", confidence: 0, alternatives: [] };
    }
    const logScores = {};
    for (const cls of this.model.classes) {
      let score = this.model.class_log_priors[cls];
      const probs = this.model.token_log_probs[cls];
      const unk = this.model.unk_log_probs[cls];
      for (const tok of tokens) {
        if (this.vocabSet.has(tok)) score += probs[tok] ?? unk;
      }
      logScores[cls] = score;
    }
    const maxLog = Math.max(...Object.values(logScores));
    const exps = {};
    let total = 0;
    for (const [cls, val] of Object.entries(logScores)) {
      exps[cls] = Math.exp(val - maxLog);
      total += exps[cls];
    }
    const ranked = Object.entries(exps)
      .map(([cat, v]) => [cat, v / (total || 1)])
      .sort((a, b) => b[1] - a[1]);

    const [bestCat, bestProb] = ranked[0];
    return {
      category: bestCat,
      suggested_type: this.model.category_types?.[bestCat] || "expense",
      confidence: Number(bestProb.toFixed(4)),
      alternatives: ranked.slice(0, topK).map(([category, p]) => ({ category, confidence: Number(p.toFixed(4)) })),
    };
  }
}
