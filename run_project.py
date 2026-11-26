import argparse
from pathlib import Path

import pandas as pd

from quant_portfolio.pipeline import TICKERS, load_prices, run_cvar
from quant_portfolio.reporting import _build_cvar


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--prices', type=Path, help='CSV with date and adjusted-close columns')
    parser.add_argument('--snapshot-root', type=Path, help='Directory containing data/raw/*.yahoo.json')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.prices:
        symbols = TICKERS if 'cvar' == 'cvar' else ['SPY']
        prices = pd.read_csv(args.prices, parse_dates=['date']).set_index('date').sort_index()
        if prices.index.has_duplicates or prices.index.hasnans or any(symbol not in prices for symbol in symbols):
            parser.error('Provide unique valid dates and columns for ' + ', '.join(symbols))
        prices = prices[symbols].apply(pd.to_numeric, errors='raise').dropna()
        if prices.empty or (prices <= 0).any().any():
            parser.error('Provide positive adjusted-close values')
        meta = {'source': args.prices.name, 'tickers': symbols, 'observations': len(prices)}
    else:
        try:
            prices, meta = load_prices(args.snapshot_root or root)
        except FileNotFoundError as exc:
            parser.error(f'{exc}. Supply --prices or --snapshot-root (see README).')
    metrics = run_cvar(root, prices, meta)
    _build_cvar(root, metrics)
