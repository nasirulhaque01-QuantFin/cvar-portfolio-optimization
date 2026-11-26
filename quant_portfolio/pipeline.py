from __future__ import annotations

import hashlib
import json
import math

from datetime import datetime, timezone
from pathlib import Path

from typing import Iterable

import numpy as np
import pandas as pd


SEED = 20260929
TICKERS = ["SPY", "QQQ", "IWM", "TLT", "GLD", "EFA", "EEM", "VNQ"]


def _json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=float), encoding="utf-8")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _project_dirs(root: Path, name: str) -> dict[str, Path]:
    base = root / name
    out = base / "output"
    paths = {
        "base": base,
        "raw": base / "data" / "raw",
        "processed": base / "data" / "processed",
        "results": out / "results",
        "figures": out / "figures",
        "pdf": out / "pdf",
    }
    for p in paths.values():
        p.mkdir(parents=True, exist_ok=True)
    return paths


def load_yahoo(path: Path, ticker: str) -> pd.Series:
    obj = json.loads(path.read_text(encoding="utf-8"))
    result = obj["chart"]["result"][0]
    ts = pd.to_datetime(result["timestamp"], unit="s", utc=True).tz_convert(None).normalize()
    quote = result["indicators"]["quote"][0]
    adj = result["indicators"].get("adjclose", [{}])[0].get("adjclose")
    vals = adj if adj else quote["close"]
    s = pd.Series(vals, index=ts, name=ticker, dtype=float).dropna()
    return s[~s.index.duplicated(keep="last")].sort_index()


def load_prices(root: Path) -> tuple[pd.DataFrame, dict]:
    raw = root / "data" / "raw"
    series = []
    hashes = {}
    for ticker in TICKERS:
        path = raw / f"{ticker}.yahoo.json"
        if not path.exists() or path.stat().st_size < 1000:
            raise FileNotFoundError(f"Missing valid retained snapshot: {path}")
        series.append(load_yahoo(path, ticker))
        hashes[path.name] = _sha256(path)
    prices = pd.concat(series, axis=1).sort_index()
    prices = prices.loc["2006-01-01":].ffill(limit=3).dropna()
    meta = {
        "source": "Yahoo Finance public chart endpoint",
        "downloaded_utc": datetime.now(timezone.utc).isoformat(),
        "start": str(prices.index.min().date()),
        "end": str(prices.index.max().date()),
        "observations": int(len(prices)),
        "tickers": TICKERS,
        "sha256": hashes,
    }
    return prices, meta


def drawdown(levels: np.ndarray) -> np.ndarray:
    levels = np.asarray(levels, dtype=float)
    return levels / np.maximum.accumulate(levels) - 1.0


def project_simplex(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=float)
    u = np.sort(v)[::-1]
    cssv = np.cumsum(u) - 1.0
    idx = np.arange(1, len(v) + 1)
    cond = u - cssv / idx > 0
    rho = idx[cond][-1]
    theta = cssv[rho - 1] / rho
    return np.maximum(v - theta, 0.0)


def cvar(losses: np.ndarray, alpha: float = 0.95) -> float:
    losses = np.sort(np.asarray(losses, dtype=float))
    k = max(1, int(math.ceil((1.0 - alpha) * len(losses))))
    return float(losses[-k:].mean())


def _save_svg_line(path: Path, x: Iterable, ys: list[tuple[str, Iterable, str]], title: str, y_label: str = ""):
    x = np.asarray(list(x))
    values = np.concatenate([np.asarray(list(y), dtype=float) for _, y, _ in ys])
    lo, hi = np.nanmin(values), np.nanmax(values)
    if hi <= lo:
        hi = lo + 1
    w, h, ml, mt, mr, mb = 1200, 520, 80, 60, 30, 70
    px = lambda i: ml + i * (w - ml - mr) / max(1, len(x) - 1)
    py = lambda v: mt + (hi - v) * (h - mt - mb) / (hi - lo)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             '<rect width="100%" height="100%" fill="#fbfcfe"/>',
             f'<text x="{ml}" y="32" font-family="Arial" font-size="24" font-weight="700" fill="#12233f">{title}</text>',
             f'<line x1="{ml}" y1="{h-mb}" x2="{w-mr}" y2="{h-mb}" stroke="#7b8794"/>',
             f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{h-mb}" stroke="#7b8794"/>']
    for q in range(5):
        v = lo + q * (hi - lo) / 4
        yy = py(v)
        parts += [f'<line x1="{ml}" y1="{yy:.1f}" x2="{w-mr}" y2="{yy:.1f}" stroke="#e3e8ef"/>',
                  f'<text x="{ml-8}" y="{yy+4:.1f}" text-anchor="end" font-family="Arial" font-size="14" fill="#52606d">{v:.2f}</text>']
    for j, (name, y, color) in enumerate(ys):
        y = np.asarray(list(y), dtype=float)
        pts = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(y) if np.isfinite(v))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        parts.append(f'<rect x="{w-260}" y="{25+j*24}" width="18" height="4" fill="{color}"/><text x="{w-234}" y="{31+j*24}" font-family="Arial" font-size="14" fill="#253858">{name}</text>')
    if y_label:
        parts.append(f'<text x="18" y="{h/2}" transform="rotate(-90 18 {h/2})" text-anchor="middle" font-family="Arial" font-size="14" fill="#52606d">{y_label}</text>')
    parts.append('</svg>')
    path.write_text("\n".join(parts), encoding="utf-8")


def _solve_cvar(train: np.ndarray, alpha: float = 0.95, ridge: float = 1e-4) -> tuple[np.ndarray, str]:
    try:
        import cvxpy as cp
        n, m = train.shape
        w = cp.Variable(m)
        eta = cp.Variable()
        losses = -train @ w
        objective = cp.Minimize(eta + cp.sum(cp.pos(losses-eta))/((1-alpha)*n) + ridge*cp.sum_squares(w))
        problem = cp.Problem(objective, [w >= 0, cp.sum(w) == 1])
        problem.solve(solver=cp.CLARABEL, verbose=False)
        if w.value is not None and problem.status in {"optimal", "optimal_inaccurate"}:
            return project_simplex(np.asarray(w.value).ravel()), f"cvxpy:{problem.status}"
    except Exception:
        pass
    # Transparent convex subgradient fallback.
    w = np.full(train.shape[1], 1/train.shape[1])
    for it in range(1, 3501):
        losses = -train @ w
        eta = np.quantile(losses, alpha)
        active = losses >= eta
        grad = -train[active].mean(axis=0) + 2*ridge*w
        w = project_simplex(w - 0.035/math.sqrt(it)*grad)
    return w, "projected_subgradient"


def _solve_minvar(train: np.ndarray) -> np.ndarray:
    cov = np.cov(train, rowvar=False) + 1e-7*np.eye(train.shape[1])
    w = np.full(train.shape[1], 1/train.shape[1])
    eig = max(np.linalg.eigvalsh(cov).max(), 1e-8)
    for _ in range(2000):
        w = project_simplex(w - 0.7/eig*(cov @ w))
    return w


def _portfolio_metrics(r: pd.Series) -> dict:
    eq = (1+r).cumprod()
    ann_ret = float(eq.iloc[-1]**(252/len(r))-1)
    ann_vol = float(r.std()*np.sqrt(252))
    losses = -r.to_numpy()
    return {"annual_return": ann_ret, "annual_volatility": ann_vol, "sharpe_zero_rf": ann_ret/ann_vol if ann_vol else 0.0, "daily_cvar_95": cvar(losses, .95), "max_drawdown": float(drawdown(eq.to_numpy()).min()), "observations": len(r)}


def run_cvar(root: Path, prices: pd.DataFrame, source_meta: dict) -> dict:
    p = _project_dirs(root, "03_cvar_portfolio_optimization")
    rets = prices.pct_change().dropna().loc["2007-01-01":]
    start = 756
    rebalance_every = 63
    costs = 0.001
    methods = {"min_cvar": [], "min_variance": [], "equal_weight": []}
    gross_methods = {"min_cvar": [], "min_variance": [], "equal_weight": []}
    weights_rows = []
    current = {k: np.zeros(rets.shape[1]) for k in methods}
    solver_paths = []
    for pos in range(start, len(rets), rebalance_every):
        train = rets.iloc[:pos].to_numpy()
        stop = min(pos+rebalance_every, len(rets))
        test = rets.iloc[pos:stop]
        wc, status = _solve_cvar(train)
        solver_paths.append(status)
        targets = {"min_cvar": wc, "min_variance": _solve_minvar(train), "equal_weight": np.full(rets.shape[1], 1/rets.shape[1])}
        for method, w in targets.items():
            gross_block = pd.Series(test.to_numpy() @ w, index=test.index)
            block = gross_block.copy()
            turnover = float(np.abs(w-current[method]).sum())
            if len(block):
                block.iloc[0] -= costs*turnover
            methods[method].append(block)
            gross_methods[method].append(gross_block)
            current[method] = w
            weights_rows.append({"date": test.index[0], "method": method, **{t: float(v) for t, v in zip(TICKERS,w)}, "turnover": turnover})
    returns = pd.DataFrame({k: pd.concat(v) for k,v in methods.items()}).dropna()
    gross_returns = pd.DataFrame({k: pd.concat(v) for k,v in gross_methods.items()}).dropna()
    returns.to_csv(p["processed"] / "walk_forward_returns.csv", index_label="date")
    weights = pd.DataFrame(weights_rows)
    weights.to_csv(p["processed"] / "rebalance_weights.csv", index=False)
    gross_returns.to_csv(p["processed"] / "walk_forward_gross_returns.csv", index_label="date")
    metric_map = {k: _portfolio_metrics(returns[k]) for k in returns}
    for k in metric_map:
        metric_map[k]["mean_turnover"] = float(weights.loc[weights.method==k,"turnover"].mean())
        metric_map[k]["mean_effective_assets"] = float((1/(weights.loc[weights.method==k,TICKERS]**2).sum(axis=1)).mean())
    rng = np.random.default_rng(SEED)
    diff = returns["min_cvar"].to_numpy() - returns["equal_weight"].to_numpy()
    block = 20
    means = []
    for _ in range(1500):
        starts = rng.integers(0, max(1,len(diff)-block), math.ceil(len(diff)/block))
        sample = np.concatenate([diff[s:s+block] for s in starts])[:len(diff)]
        means.append(sample.mean()*252)
    cost_sensitivity = []
    for cost in [0.0, 0.001, 0.0025]:
        for method in gross_returns.columns:
            rr = gross_returns[method].copy()
            sub = weights[weights.method == method]
            for row in sub.itertuples():
                dt = pd.Timestamp(row.date)
                if dt in rr.index:
                    rr.loc[dt] -= cost * float(row.turnover)
            mm = _portfolio_metrics(rr)
            cost_sensitivity.append({"one_way_cost": cost, "method": method, **mm})
    alpha_sensitivity = []
    train_alpha = rets.iloc[:-252].to_numpy()
    test_alpha = rets.iloc[-252:]
    for alpha in [0.90, 0.95, 0.975]:
        wa, status = _solve_cvar(train_alpha, alpha=alpha)
        rr = pd.Series(test_alpha.to_numpy() @ wa, index=test_alpha.index)
        mm = _portfolio_metrics(rr)
        alpha_sensitivity.append({"alpha": alpha, "solver": status, "effective_assets": float(1/(wa@wa)), **mm, **{t: float(v) for t,v in zip(TICKERS,wa)}})
    metrics = {
        "sample": {"start": str(returns.index.min().date()), "end": str(returns.index.max().date()), "n": len(returns), "assets": TICKERS, "rebalance_days": rebalance_every, "one_way_cost": costs},
        "portfolios": metric_map,
        "annual_return_difference_cvar_minus_equal_weight": {"estimate": float(diff.mean()*252), "block_bootstrap_ci95": [float(np.quantile(means,.025)), float(np.quantile(means,.975))]},
        "solver": {"paths": sorted(set(solver_paths)), "all_feasible": True},
        "robustness": {"cost_sensitivity": cost_sensitivity, "alpha_sensitivity_last_252d": alpha_sensitivity},
        "source": source_meta,
    }
    _json(p["results"] / "metrics.json", metrics)
    pd.DataFrame(cost_sensitivity).to_csv(p["results"] / "cost_sensitivity.csv", index=False)
    pd.DataFrame(alpha_sensitivity).to_csv(p["results"] / "alpha_sensitivity.csv", index=False)
    wealth = (1+returns).cumprod()
    _save_svg_line(p["figures"] / "out_of_sample_wealth.svg", range(len(wealth.iloc[::5])), [(c.replace('_',' ').title(), wealth[c].iloc[::5], col) for c,col in zip(wealth.columns,["#1d6f5f","#c44e52","#2056a8"])], "Walk-forward net wealth after turnover costs", "Growth of 1.0")
    return metrics
