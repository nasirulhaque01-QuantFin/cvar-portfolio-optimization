# CVaR Portfolio Optimization

This project uses CVXPY to minimize historical 95% conditional value at risk for a long-only portfolio of eight ETFs. The walk-forward test rebalances every 63 trading days and charges 10 basis points of one-way turnover cost.

## Results

Across 4,209 out-of-sample trading days, realized daily CVaR was 1.36% for the CVaR portfolio, 1.99% for equal weight, and 1.34% for minimum variance. The CVaR strategy lowered tail loss by 31.8% versus equal weight. Minimum variance had the lowest realized tail loss in this sample.

## Run

Use Python 3.10 or newer in a virtual environment. Supply a daily adjusted-close CSV with `date,SPY,QQQ,IWM,TLT,GLD,EFA,EEM,VNQ` columns. Include the training period before 2010 to reproduce the initial estimation window.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python run_project.py --prices prices.csv
```

For an exact snapshot rerun, pass `--snapshot-root PATH` instead, where `PATH/data/raw/` contains the original Yahoo chart JSON files. Exact snapshot names and hashes are listed in the metrics.

## Evidence

- [Walk-forward metrics and input hashes](03_cvar_portfolio_optimization/output/results/metrics.json)
- [Cost sensitivity](03_cvar_portfolio_optimization/output/results/cost_sensitivity.csv)
- [Research paper](03_cvar_portfolio_optimization/output/pdf/cvar_portfolio_optimization_paper.pdf)
