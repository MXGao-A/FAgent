"""Headline figure of the README: test Rank IC and excess return of Alpha158, Alpha158 + LLM and Alpha158 + GP.

    python scripts/headline_figure.py   ->  results/figures/headline.png
"""
import json,numpy as np,matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
m=json.load(open('results/metrics.json'))
sets=[("csi300","1d","CSI 300\n1-day"),("csi300","5d","CSI 300\n5-day"),("csi1000","1d","CSI 1000\n1-day"),("csi1000","5d","CSI 1000\n5-day")]
libs=[("Alpha158","Alpha158","#9c9c9c"),("Alpha158 + LLM","Alpha158 + LLM factors","#257de0"),("Alpha158 + GP","Alpha158 + GP factors","#f47230")]
def vals(p,h,l,key):
    v=[m[f"local|{p}|{h}|{l}|lgb|seed{s}"]["test"][key] for s in (42,0,1,2,3)]
    return np.mean(v),np.std(v)
fig,axes=plt.subplots(1,2,figsize=(11,4.2),dpi=150)
x=np.arange(4); w=0.26
for ax,key,title,fmt in ((axes[0],"RankIC","Test Rank IC",lambda v:f"{v:.3f}"),(axes[1],"ARR","Annual excess return after costs",lambda v:f"{v:.1%}")):
    top=0
    for i,(l,lab,c) in enumerate(libs):
        mu=[vals(p,h,l,key)[0] for p,h,_ in sets]; sd=[vals(p,h,l,key)[1] for p,h,_ in sets]
        ax.bar(x+(i-1)*w,mu,w-0.03,color=c,label=lab,yerr=sd,error_kw=dict(lw=0.8,ecolor="#555",capsize=2))
        top=max(top,max(a+b for a,b in zip(mu,sd)))
        if l=="Alpha158 + LLM":
            lab_pos=[(xi,v,s) for xi,v,s in zip(x+(i-1)*w,mu,sd)]
    for xi,v,s in lab_pos: ax.text(xi,v+s+top*0.015,fmt(v),ha="center",va="bottom",fontsize=7,color="#222")
    ax.set_ylim(0,top*1.12)
    ax.set_xticks(x,[s[2] for s in sets],fontsize=9); ax.set_title(title,fontsize=11,loc="left")
    ax.spines[["top","right"]].set_visible(False); ax.grid(axis="y",color="#e6e6e6",lw=0.6); ax.set_axisbelow(True)
    ax.tick_params(axis="y",labelsize=8)
axes[1].yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.04)); axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0,decimals=0))
axes[0].legend(frameon=False,fontsize=8,loc="upper left")
fig.text(0.01,0.01,"Test 2022-01 to 2025-12 · LightGBM, mean ± std over 5 seeds · top-50 TopkDropout, 5/15 bp costs",fontsize=7,color="#666")
fig.tight_layout(rect=(0,0.03,1,1)); fig.savefig("results/figures/headline.png")
