# SieveLab – High-Performance Arithmetic Computing

**High-Performance Sieve Framework for Multiplicative Arithmetic Functions** — a Master's-level research project.

SieveLab computes, for every integer 1 ≤ n ≤ N:

| Output | Definition |
|---|---|
| Prime status | prime / composite / neither (n = 1) |
| Euler's totient φ(n) | number of 1 ≤ k ≤ n with gcd(k, n) = 1 |
| Number of divisors τ(n) | number of positive divisors |
| Sum of divisors σ(n) | sum of positive divisors |

It uses three independently implemented algorithms:

| Algorithm | File | Time | Space |
|---|---|---|---|
| Traditional (trial division, baseline) | `algorithms/traditional.py` | O(N√N) | O(N) |
| Standard sieve (Eratosthenes + prime-power updates) | `algorithms/standard_sieve.py` | O(N log log N) | O(N) |
| Linear sieve (Euler, spf recurrences) | `algorithms/linear_sieve.py` | O(N) | O(N) |

The three algorithms produce identical results, and the app checks this automatically.

---

## 1. Measured results (included in `results/`)

These are real measurements from `python -m benchmarking.cli`: 5 timed repetitions after 1 warm-up run, Windows 11, Intel64 Family 6 Model 165 processor (8 logical cores), CPython 3.14.7 (full details in `results/benchmark_metadata.json`). They will differ on other machines.

**Experiment A – all functions, N = 1,000,000**

| Algorithm | Mean time | Peak memory | Speedup |
|---|---|---|---|
| Traditional | 6.535 s | 23.8 MiB | 1.00× |
| Standard sieve | 1.684 s | 25.0 MiB | 3.88× |
| Linear sieve | 0.668 s | 39.2 MiB | **9.79×** |

**Experiment B – prime detection only, N = 1,000,000:** traditional 2.348 s, **standard sieve 0.065 s**, linear sieve 0.230 s.
The asymptotically optimal linear sieve is *not* the fastest for prime tables. The research page discusses why.

All outputs were identical at every size (π(10⁶) = 78,498). The test suite reports `144 passed, 1 skipped` (see `results/pytest_report.txt`).

---

## 2. Installation on Windows (beginner friendly)

### 2.1 Install Python
1. Download Python 3.10 or newer from <https://www.python.org/downloads/>.
2. Run the installer and **tick "Add python.exe to PATH"** before clicking *Install Now*.
3. Open *Command Prompt* and check: `python --version`.

### 2.2 Open the project in VS Code
1. Unzip `SieveLab.zip` to a short path, e.g. `C:\Projects\SieveLab` (avoid very long folder paths, since Windows has a 260-character path limit).
2. Start VS Code → **File → Open Folder…** → choose the `SieveLab` folder.
3. Optional: install the *Python* extension (Microsoft) when VS Code suggests it.

### 2.3 Open CMD inside the project folder
- In VS Code: **Terminal → New Terminal**, then pick *Command Prompt* from the ⌄ menu next to the `+`; **or**
- In File Explorer, open the `SieveLab` folder, click the address bar, type `cmd` and press Enter.

### 2.4 Create and activate a virtual environment
```
python -m venv venv
venv\Scripts\activate
```
The prompt now starts with `(venv)`.

### 2.5 Install the dependencies
```
pip install -r requirements.txt
```

### 2.6 Run the application
```
streamlit run app.py
```
Your browser opens at <http://localhost:8501>. Press `Ctrl+C` in the terminal to stop.
**Shortcut:** double-click `run.bat`. It creates the environment, installs the dependencies the first time, and starts the app.

The app works fully offline after installation.

### 2.7 Run the automated tests
```
python -m pytest
```
Or double-click `run_tests.bat`. Use `python -m pytest -v` for one line per test.

---

## 3. Using SieveLab

| Page | What you can do |
|---|---|
| **Home / Overview** | Objectives, problem statement, function cards, complexity comparison, sieve illustration |
| **Arithmetic Computation** | Choose N (up to 5,000,000 for the sieves), an algorithm and functions; get metric cards, a paginated, searchable, sortable and filterable table, and CSV export |
| **Algorithm Comparison** | Run all three on the same N; get speedup, time reduction, memory, empirical exponent, a correctness check and charts |
| **Performance Benchmarking** | Multi-size experiments with repetitions, warm-up and time budget; 7 interactive charts (log/linear); CSV and PNG export |
| **Mathematical Explorer** | Step-by-step LaTeX derivation for any n ≤ 10¹², factor tree, divisors, coprimes, multiplicative-property lab |
| **Sieve Visualization** | Animated Sieve of Eratosthenes (Start / Next / Previous / Play / Pause / Reset / Speed) and a step-by-step linear sieve |
| **Algorithm Theory** | Definitions, proofs, pseudocode, complexity, source code |
| **Research Results** | Conclusions generated from the benchmark data that is loaded |

### Benchmarking
- **In the app:** open *Performance Benchmarking*, keep the defaults (100 … 1,000,000, 5 repetitions) and press **Run benchmark**. This takes about 2–4 minutes. Results are saved to `results/benchmark_app_latest_*.csv`.
- **From the command line** (no GUI overhead):
  ```
  python -m benchmarking.cli
  python -m benchmarking.cli --functions prime --stem benchmark_primes_only
  python -m benchmarking.cli --sizes 1000 10000 100000 --repetitions 10
  ```
- A run whose projected time exceeds the *time budget* is **skipped and labelled**. It is never estimated.

### Exporting results
- Computation page: **Download filtered rows (CSV)** (up to 50,000 rows), or **Prepare full CSV export** for all N rows.
- Comparison and Benchmarking pages: CSV download buttons, plus **Static chart (PNG)**.
- Every interactive chart has a camera icon in its toolbar that saves a PNG.
- CSV files are UTF-8 with BOM, so they open correctly in Excel.

---

## 4. Troubleshooting

| Problem | Fix |
|---|---|
| `'python' is not recognized` | Reinstall Python and tick *Add python.exe to PATH*, or use `py` instead of `python`. |
| `venv\Scripts\activate` is blocked in PowerShell | Use Command Prompt (cmd), or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` in PowerShell. |
| `streamlit` is not recognized | Activate the environment first (`venv\Scripts\activate`), or run `python -m streamlit run app.py`. |
| `DLL load failed … filename or extension is too long` | Move the project to a short path such as `C:\Projects\SieveLab` and recreate `venv`. |
| Port 8501 already in use | `streamlit run app.py --server.port 8502` |
| Traditional algorithm is slow for large N | This is expected (O(N√N)). Tick *Allow long baseline runs*, or use a sieve. |
| `MemoryError` for very large N | Use a smaller N. Each requested function needs about 8 bytes per integer. |
| Browser does not open automatically | Open <http://localhost:8501> manually. |

---

## 5. Project structure

```
SieveLab/
├── app.py                      Streamlit entry point (navigation, theme)
├── run.bat / run_tests.bat     Windows launchers
├── requirements.txt            runtime dependencies
├── .streamlit/config.toml      theme (navy / turquoise / purple)
├── algorithms/                 the three algorithms + shared definitions
├── benchmarking/               timing, memory, comparison, CLI runner
├── components/                 layout, metric cards, tables, charts, sieve player
├── views/                      the eight pages
├── utils/                      validation, LaTeX derivations, CSV export
├── assets/                     style.css, logo
├── tests/test_algorithms.py    pytest suite (independent reference)
└── results/                    measured benchmark data + test report
```

---

## 6. Notes on integrity
- No performance number in this project is simulated or hard-coded. The charts and tables in the app, the report and the slides all read `results/*.csv`.
- The algorithms use only the Python standard library. No number-theory package computes the functions.
- The references in the report are real, published works. The established algorithms are attributed to their authors. This project contributes the unified implementation, the recurrence proofs as presented here, the benchmarking protocol, the measurements and the application.
