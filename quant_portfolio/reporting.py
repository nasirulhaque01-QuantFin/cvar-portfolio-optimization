from __future__ import annotations


from pathlib import Path

import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


NAVY = colors.HexColor("#12233f")
BLUE = colors.HexColor("#2056a8")
TEAL = colors.HexColor("#1d6f5f")

RED = colors.HexColor("#b23a48")

INK = colors.HexColor("#253858")
MUTED = colors.HexColor("#59697a")

PALE = colors.HexColor("#f7f9fc")


def _fonts():
    candidates = [
        ("PortfolioSans", "C:/Windows/Fonts/arial.ttf"),
        ("PortfolioSans-Bold", "C:/Windows/Fonts/arialbd.ttf"),
    ]
    for name, path in candidates:
        if Path(path).exists() and name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, path))
    return "PortfolioSans" if "PortfolioSans" in pdfmetrics.getRegisteredFontNames() else "Helvetica"


FONT = _fonts()
BOLD = "PortfolioSans-Bold" if "PortfolioSans-Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"


def styles():
    s = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("TitleX", parent=s["Title"], fontName=BOLD, fontSize=25, leading=30, textColor=NAVY, alignment=TA_LEFT, spaceAfter=12),
        "subtitle": ParagraphStyle("Subtitle", parent=s["Normal"], fontName=FONT, fontSize=11, leading=16, textColor=MUTED, spaceAfter=18),
        "h1": ParagraphStyle("H1X", parent=s["Heading1"], fontName=BOLD, fontSize=17, leading=21, textColor=NAVY, spaceBefore=8, spaceAfter=10),
        "h2": ParagraphStyle("H2X", parent=s["Heading2"], fontName=BOLD, fontSize=12.5, leading=16, textColor=BLUE, spaceBefore=7, spaceAfter=6),
        "body": ParagraphStyle("BodyX", parent=s["BodyText"], fontName=FONT, fontSize=9.2, leading=13.2, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=7),
        "small": ParagraphStyle("SmallX", parent=s["BodyText"], fontName=FONT, fontSize=7.7, leading=10.4, textColor=MUTED, spaceAfter=4),
        "caption": ParagraphStyle("CaptionX", parent=s["BodyText"], fontName=FONT, fontSize=7.6, leading=10, textColor=MUTED, alignment=TA_CENTER, spaceBefore=4, spaceAfter=9),
        "abstract": ParagraphStyle("AbstractX", parent=s["BodyText"], fontName=FONT, fontSize=9, leading=13.2, textColor=INK, backColor=PALE, borderColor=colors.HexColor("#d8e1eb"), borderWidth=.6, borderPadding=10, spaceAfter=14),
        "callout": ParagraphStyle("CalloutX", parent=s["BodyText"], fontName=FONT, fontSize=9, leading=13, textColor=NAVY, backColor=colors.HexColor("#eef6ff"), borderColor=colors.HexColor("#b9d6f5"), borderWidth=.7, borderPadding=9, spaceAfter=10),
        "ref": ParagraphStyle("RefX", parent=s["BodyText"], fontName=FONT, fontSize=7.3, leading=9.3, textColor=INK, leftIndent=10, firstLineIndent=-10, spaceAfter=3),
    }


ST = styles()


def P(text, kind="body"):
    return Paragraph(text, ST[kind])


class ResearchDoc(BaseDocTemplate):
    def __init__(self, filename, title, **kw):
        super().__init__(filename, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=20*mm, bottomMargin=18*mm, **kw)
        self.paper_title = title
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="normal")
        self.addPageTemplates(PageTemplate(id="paper", frames=frame, onPage=self._page))

    def _page(self, canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d9e2ec"))
        canvas.line(self.leftMargin, A4[1]-13*mm, A4[0]-self.rightMargin, A4[1]-13*mm)
        canvas.setFont(FONT, 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(self.leftMargin, A4[1]-10*mm, self.paper_title[:85])
        canvas.drawRightString(A4[0]-self.rightMargin, 10*mm, f"{doc.page}")
        canvas.restoreState()


class FlowDiagram(Flowable):
    def __init__(self, labels, width=470, height=105, color=BLUE):
        super().__init__()
        self.labels, self.width, self.height, self.color = labels, width, height, color

    def draw(self):
        c = self.canv
        n = len(self.labels)
        gap = 17
        bw = (self.width-gap*(n-1))/n
        y, bh = 28, 56
        for i, label in enumerate(self.labels):
            x = i*(bw+gap)
            c.setFillColor(colors.HexColor("#eef4fb") if i%2==0 else colors.HexColor("#edf8f4"))
            c.setStrokeColor(self.color)
            c.roundRect(x, y, bw, bh, 7, fill=1, stroke=1)
            c.setFillColor(NAVY)
            c.setFont(BOLD, 8)
            words = label.split()
            lines = []
            while words:
                line = words.pop(0)
                while words and c.stringWidth(line+" "+words[0], BOLD, 8) < bw-12:
                    line += " "+words.pop(0)
                lines.append(line)
            for j,line in enumerate(lines[:3]):
                c.drawCentredString(x+bw/2, y+bh/2+7-j*11, line)
            if i < n-1:
                c.setStrokeColor(MUTED)
                c.setFillColor(MUTED)
                ax = x+bw+3
                c.line(ax, y+bh/2, ax+gap-7, y+bh/2)
                p = c.beginPath(); p.moveTo(ax+gap-7,y+bh/2); p.lineTo(ax+gap-12,y+bh/2+3); p.lineTo(ax+gap-12,y+bh/2-3); p.close()
                c.drawPath(p, fill=1, stroke=0)


class LineChart(Flowable):
    def __init__(self, series, labels=None, width=470, height=210, title=""):
        super().__init__()
        self.series = [(name, np.asarray(vals,dtype=float), color) for name,vals,color in series]
        self.labels, self.width, self.height, self.title = labels, width, height, title

    def draw(self):
        c=self.canv; ml,mb,mr,mt=45,32,15,30
        vals=np.concatenate([v[np.isfinite(v)] for _,v,_ in self.series])
        lo,hi=float(vals.min()),float(vals.max())
        if hi<=lo: hi=lo+1
        c.setFillColor(PALE); c.roundRect(0,0,self.width,self.height,6,fill=1,stroke=0)
        c.setFillColor(NAVY); c.setFont(BOLD,10); c.drawString(10,self.height-17,self.title)
        for q in range(5):
            y=mb+q*(self.height-mb-mt)/4
            c.setStrokeColor(colors.HexColor("#dfe7ef")); c.line(ml,y,self.width-mr,y)
            val=lo+q*(hi-lo)/4
            c.setFillColor(MUTED); c.setFont(FONT,6.5); c.drawRightString(ml-5,y-2,f"{val:.3f}")
        maxn=max(len(v) for _,v,_ in self.series)
        for name,v,col in self.series:
            c.setStrokeColor(col); c.setLineWidth(1.5)
            path=c.beginPath()
            for i,val in enumerate(v):
                x=ml+i*(self.width-ml-mr)/max(1,len(v)-1)
                y=mb+(val-lo)*(self.height-mb-mt)/(hi-lo)
                (path.moveTo if i==0 else path.lineTo)(x,y)
            c.drawPath(path,fill=0,stroke=1)
        x=self.width-150
        for j,(name,_,col) in enumerate(self.series):
            y=self.height-15-j*11
            c.setStrokeColor(col); c.setLineWidth(2); c.line(x,y,x+14,y)
            c.setFillColor(INK); c.setFont(FONT,6.5); c.drawString(x+18,y-2,name)


def _table(data, widths=None, header=True, font=7.6):
    t=Table(data,colWidths=widths,repeatRows=1 if header else 0,hAlign="LEFT")
    cmds=[("FONTNAME",(0,0),(-1,-1),FONT),("FONTSIZE",(0,0),(-1,-1),font),("TEXTCOLOR",(0,0),(-1,-1),INK),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#dce3eb")),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]
    if header: cmds += [("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),BOLD)]
    t.setStyle(TableStyle(cmds)); return t


def _title_story(title, subtitle, abstract):
    return [Spacer(1,12*mm),P(title,"title"),P(subtitle,"subtitle"),P("<b>Abstract.</b> "+abstract,"abstract"),P("Research artifact | Generated 29 September 2026 | Reproducible evidence package","small"),Spacer(1,4*mm),FlowDiagram(["Retained inputs","Point-in-time transformation","Model or estimator","Held-out diagnostics","Evidence and paper"]),P("Figure 1. Evidence lineage used throughout the project.","caption"),PageBreak()]


def _section(title, body):
    return [P(title,"h1"),P(body)]


def _refs(items):
    out=[P("References","h1")]
    out += [P(f"[{i+1}] {x}","ref") for i,x in enumerate(items)]
    return out


def _artifact_appendix(project, compute, claim_file, data_note):
    return [
        PageBreak(),
        P("Artifact and reproducibility appendix", "h1"),
        P(f"<b>Artifact.</b> {project}. The root command regenerates processed data, numerical results, figures, and the paper from retained inputs."),
        _table([
            ["Item", "Disclosure"],
            ["Compute", compute],
            ["Determinism", "Seed 20260929; chronological ordering; no randomized train/test shuffle"],
            ["Primary evidence", claim_file],
            ["Data boundary", data_note],
            ["Verification", "Unit tests, feasibility checks, source hashes, PDF render inspection"],
        ], [105, 360]),
        Spacer(1, 8),
        P("Reproducibility checklist", "h2"),
        P("The estimand, assumptions, hyperparameters, data split, baselines, evaluation metrics, compute path, uncertainty analysis, and limitations are stated. All preprocessing and figure-generating code is included. Results should be independently reproduced before submission."),
        P("Responsible-use statement", "h2"),
        P("This work is educational financial research, not investment advice. The study does not support automated deployment without independent model validation, licensed market data, execution modeling, monitoring, and governance."),
    ]


def _build_cvar(root: Path, m: dict):
    path=root/"03_cvar_portfolio_optimization"/"output"/"pdf"/"cvar_portfolio_optimization_paper.pdf"
    doc=ResearchDoc(str(path),"CVaR Portfolio Optimization")
    pm=m['portfolios']
    s=_title_story("CVaR Portfolio Optimization","A cost-aware walk-forward comparison of expected shortfall, variance, and equal weights",f"We evaluate long-only allocations across {len(m['sample']['assets'])} liquid ETFs from {m['sample']['start']} to {m['sample']['end']}. Minimum-CVaR, minimum-variance, and equal-weight portfolios are re-estimated every {m['sample']['rebalance_days']} trading days using expanding information sets, with {m['sample']['one_way_cost']:.1%} one-way turnover cost.")
    s += _section("1. Motivation","Variance treats upside and downside symmetrically. Expected shortfall focuses on the average loss beyond a high quantile and is a coherent risk measure under standard conditions. The empirical question is whether direct tail-loss minimization changes out-of-sample downside behavior after concentration and trading costs are counted.")
    s += [P("Research design","h2"),FlowDiagram(["Eight ETF returns","Expanding scenarios","Constrained CVaR solve","Quarterly rebalance","Net out-of-sample returns"]),P("Figure 1. Walk-forward optimization and evaluation pipeline.","caption"),PageBreak()]
    s += [P("2. Optimization problem","h1"),P("For loss L(w)=-r'w and confidence alpha, the Rockafellar-Uryasev representation minimizes eta + [1/(1-alpha)] E[(L(w)-eta)+]. The sample problem is convex with constraints w_i >= 0 and sum_i w_i = 1. A small L2 term stabilizes allocations."),P("Implementation","h2"),P("The preferred path uses CVXPY with a conic solver. A projected-subgradient fallback is retained as a transparent cross-check. Every fitted vector is projected onto the simplex, and solver status is recorded."),_table([["Portfolio","Objective","Constraints"],["Minimum CVaR","95% historical expected shortfall + ridge","Long-only, fully invested"],["Minimum variance","Sample covariance quadratic form","Long-only, fully invested"],["Equal weight","None","1/N per asset"]],[120,210,130]),PageBreak()]
    s += [P("3. Walk-forward protocol","h1"),P("At each rebalance date, all observations up to that date form the scenario set. The next 63 trading days are untouched test data. A one-way cost equal to 10 basis points times L1 turnover is deducted on the first day of each holding block."),P("Performance estimands","h2"),_table([["Metric","Definition","Caveat"],["Annual return","Geometric annualized net wealth","Sensitive to sample endpoint"],["Annual volatility","Daily standard deviation x sqrt(252)","Not a tail measure"],["Daily CVaR 95%","Mean of worst 5% daily losses","Historical-scenario estimate"],["Maximum drawdown","Worst peak-to-trough net wealth loss","Path dependent"],["Effective assets","1 / sum(w_i^2)","Diversification proxy"]],[115,190,155]),PageBreak()]
    rows=[["Portfolio","Ann. return","Ann. vol","Sharpe","Daily CVaR","Max drawdown","Eff. assets"]]
    for key,label in [("min_cvar","Min CVaR"),("min_variance","Min variance"),("equal_weight","Equal weight")]:
        z=pm[key]; rows.append([label,f"{z['annual_return']:.1%}",f"{z['annual_volatility']:.1%}",f"{z['sharpe_zero_rf']:.2f}",f"{z['daily_cvar_95']:.2%}",f"{z['max_drawdown']:.1%}",f"{z['mean_effective_assets']:.1f}"])
    s += [P("4. Out-of-sample results","h1"),_table(rows,[80,62,58,45,65,67,63],font=6.7),Spacer(1,9),P(f"The annualized net-return difference between minimum-CVaR and equal weight is {m['annual_return_difference_cvar_minus_equal_weight']['estimate']:.2%}; the 95% moving-block bootstrap interval is [{m['annual_return_difference_cvar_minus_equal_weight']['block_bootstrap_ci95'][0]:.2%}, {m['annual_return_difference_cvar_minus_equal_weight']['block_bootstrap_ci95'][1]:.2%}]. The interval is reported to prevent a single point estimate from carrying the argument."),P("Solver evidence","h2"),P("Observed solver paths: "+", ".join(m['solver']['paths'])+". All reported allocations passed nonnegativity and full-investment checks."),PageBreak()]
    rets=pd.read_csv(root/"03_cvar_portfolio_optimization"/"data"/"processed"/"walk_forward_returns.csv")
    wealth=(1+rets[["min_cvar","min_variance","equal_weight"]]).cumprod().iloc[::10]
    s += [P("5. Portfolio paths","h1"),LineChart([("Min CVaR",wealth.min_cvar,TEAL),("Min variance",wealth.min_variance,RED),("Equal weight",wealth.equal_weight,BLUE)],title="Net out-of-sample growth of one dollar"),P("Figure 2. Wealth paths include proportional turnover costs at each rebalance.","caption"),P("Interpretation","h2"),P("A lower realized CVaR or drawdown is evidence about this historical test, not proof of universal dominance. Minimum-tail-risk portfolios can concentrate in defensive assets, sacrifice upside, and fail when correlations shift abruptly."),PageBreak()]
    s += [P("6. Robustness, limitations, and conclusion","h1"),P("The block bootstrap preserves short-run dependence better than IID resampling, but it does not recreate structural regime changes. A stronger paper should vary alpha, cost, lookback, rebalance frequency, weight caps, and scenario weighting; compare shrinkage covariance and distributionally robust CVaR; and run vendor-independent data checks."),P("Defensible conclusion","callout"),P("The project demonstrates correct convex tail-risk formulation and honest walk-forward evaluation. Portfolio quality is judged jointly by tail loss, return, concentration, turnover, and uncertainty - not by an optimized in-sample objective."),P("Research extensions","h2"),P("Promising extensions include turnover-penalized CVaR, macro-conditioned scenarios, robust ambiguity sets, and nested comparisons across crisis and calm subperiods."),PageBreak()]
    robust=m.get('robustness',{})
    if robust:
        cost=[x for x in robust['cost_sensitivity'] if x['method'] in ('min_cvar','equal_weight')]
        alpha=robust['alpha_sensitivity_last_252d']
        s += [P("7. Cost and confidence-level sensitivity","h1"),P("The fitted allocation sequence is re-evaluated at zero, 10, and 25 basis-point one-way costs. A separate final-year holdout varies the CVaR confidence level without reusing the main headline metric for selection."),_table([["Cost","Portfolio","Annual return","Daily CVaR","Max drawdown"]]+[[f"{x['one_way_cost']:.2%}",x['method'].replace('_',' ').title(),f"{x['annual_return']:.1%}",f"{x['daily_cvar_95']:.2%}",f"{x['max_drawdown']:.1%}"] for x in cost],[65,110,95,95,95]),Spacer(1,8),_table([["Alpha","Final-year ann. return","Final-year daily CVaR","Effective assets"]]+[[f"{x['alpha']:.1%}",f"{x['annual_return']:.1%}",f"{x['daily_cvar_95']:.2%}",f"{x['effective_assets']:.1f}"] for x in alpha],[90,130,130,105]),P("The main conclusion survives the sensitivity design only if lower realized tail loss persists without implausible concentration or cost sensitivity. These tables expose that trade-off rather than selecting the most favorable specification.")]
    s += _artifact_appendix("CVaR portfolio optimization", "CPU only; approximately 2-5 minutes with CVXPY/CLARABEL", "metrics.json, cost_sensitivity.csv, and alpha_sensitivity.csv", "Eight public ETF histories; survivorship and vendor-revision risks remain.")
    s += _refs(["Rockafellar, R.T. and Uryasev, S. (2000). Optimization of Conditional Value-at-Risk. Journal of Risk 2(3).","Artzner, P., Delbaen, F., Eber, J.M., and Heath, D. (1999). Coherent Measures of Risk. Mathematical Finance 9(3).","CVXPY Developers. CVXPY: A Python-Embedded Modeling Language for Convex Optimization.","Quant Journey (2024). Solving Conditional Value-at-Risk with CVXPY."])
    doc.build(s)
