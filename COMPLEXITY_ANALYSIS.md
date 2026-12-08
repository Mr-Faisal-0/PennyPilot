# PennyPilot — Data Structures, Algorithms & Complexity Analysis

**Tagline:** *Take Control of Every Rupee.*

This document details every Data Structure, Algorithm, and ML model engineered inside PennyPilot, along with empirical measurements collected on a 100 → 10,000 transaction benchmark.

---

## 1. Data Structures Implemented

| Concept | Class / Module | Implementation Details | Time Complexity | Space Complexity |
| :--- | :--- | :--- | :--- | :--- |
| **Array / List** | `TransactionArray` (`pennypilot/dsa/array_store.py`) | Contiguous array buffer with geometric capacity doubling (`_resize`) and resize telemetry | Append: `O(1)` amortized<br>Read: `O(1)`<br>Delete: `O(n)` | `O(n)` |
| **Hash Map** | `HashMap` (`pennypilot/dsa/hash_map.py`) | Separate chaining with deterministic 32-bit FNV-1a hashing and automatic rehash at load factor > `0.75` | `put` / `get` / `delete`: `O(1)` avg<br>Category grouping: `O(n)` | `O(n + m)` buckets |
| **Stack (LIFO)** | `UndoStack` (`pennypilot/dsa/stack.py`) | Bounded LIFO stack storing reversible `CREATE`, `UPDATE`, `DELETE` snapshots (`UndoAction`) | `push` / `pop` / `peek`: `O(1)` | `O(k)` (`k <= 50`) |
| **Queue (FIFO)** | `NotificationQueue` (`pennypilot/dsa/queue.py`) | Singly-linked FIFO queue with `_head` and `_tail` pointers avoiding `O(n)` array shift on dequeue | `enqueue` / `dequeue` / `peek`: `O(1)` | `O(m)` pending alerts |
| **Max-Heap / PQ** | `MaxHeap` (`pennypilot/dsa/heap.py`) | Array-backed Binary Max-Heap built via Floyd's bottom-up `heapify` (`_sift_down`, `_sift_up`) without `heapq` | `build_heap`: `O(n)`<br>`push` / `pop`: `O(log n)`<br>`top_k`: `O(n + k log n)` | `O(n)` |

---

## 2. Sorting & Searching Algorithms

### Merge Sort (`pennypilot/dsa/sorting.py`)
- **Variant:** Iterative bottom-up Merge Sort (avoids recursion depth overhead on large datasets and guarantees stability).
- **Sort Keys:** `txn_date`, `amount`, `category_name`, `title` (ascending and descending).
- **Worst / Average / Best Time Complexity:** $\Theta(n \log n)$ — crucial for predictable dashboard latency regardless of input order.
- **Auxiliary Space Complexity:** $O(n)$ merge buffer.

### Binary Search vs. Linear Search (`pennypilot/dsa/searching.py`)
- **Linear Search (`linear_search_by_amount`):** Scans unsorted or sorted records sequentially in $O(n)$ time.
- **Binary Search (`binary_search_by_amount`, `binary_search_range_by_amount`, `binary_search_by_date`, `binary_search_prefix`):** Uses lower-bound binary search in $O(\log n)$ plus local expansion $O(k)$ for duplicate amounts or matching prefixes.

### Empirical Benchmark Results (`scripts/benchmark_dsa.py`)

Measured locally in Python 3.12 on deterministic Indian Rupee transactions:

| Dataset Size ($N$) | Merge Sort (ms) | Linear Search (µs) | Binary Search (µs) | Linear Comparisons | Binary Comparisons | Measured Speedup | HashMap Grouping (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **100** | 0.0681 | 3.096 | 0.600 | 100 | 9 | **5.16x** | 0.1150 |
| **500** | 0.6615 | 17.198 | 0.840 | 500 | 11 | **20.48x** | 0.4330 |
| **1,000** | 0.9908 | 37.087 | 0.960 | 1,000 | 12 | **38.62x** | 0.8593 |
| **5,000** | 6.2140 | 226.335 | 1.273 | 5,000 | 15 | **177.78x** | 4.3404 |
| **10,000** | 13.8733 | 498.148 | 1.585 | 10,000 | 16 | **314.20x** | 8.3695 |

> Notice how increasing $N$ by **100x** (from 100 to 10,000) causes Linear Search comparisons to jump **100x** (`100 -> 10,000`), while Binary Search comparisons increase by only **7** (`9 -> 16`), matching $\lceil \log_2 N \rceil$.

---

## 3. Smart Expense Auto-Categorizer (`pennypilot/ml/categorizer.py`)
- **Model:** Multinomial Naive Bayes with unigrams + bigrams and Laplace smoothing ($\alpha = 0.5$).
- **Training Corpus:** 242 labeled Indian Rupee personal finance transactions across 11 categories (`Food`, `Travel`, `Education`, `Shopping`, `Utilities & Bills`, `Housing & Rent`, `Entertainment`, `Health & Wellness`, `Salary`, `Freelance & Stipend`, `Investments & Returns`).
- **Stratified 75/25 Evaluation (180 train / 62 test):**
  - **Test Accuracy:** **93.55%**
  - **Macro F1 Score:** **93.60%**
  - **Vocabulary Size:** 1,226 n-grams
