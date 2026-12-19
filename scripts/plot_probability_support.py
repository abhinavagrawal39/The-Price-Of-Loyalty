"""Descriptive counts of prior wins and losses by pre-match expectation."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from common import ROOT,read


def main():
    bins=[r for r in read("probability_support.csv") if r["sample"]=="S1"]
    fig,ax=plt.subplots(figsize=(8.4,4.8),layout="constrained")
    for col,offset,color,name in [("wins",-.19,"#145570","Prior wins"),("losses",.19,"#BA592C","Prior losses")]:
        bars=ax.bar([i+offset for i in range(len(bins))],[int(r[col]) for r in bins],width=.35,color=color,label=name)
        ax.bar_label(bars,padding=2,fontsize=9)
    ax.set_xticks(range(len(bins)),[f"{float(r['lower']):.2f}–{float(r['upper']):.2f}" for r in bins],fontsize=9)
    ax.set(xlabel="Home club’s pre-match win probability in its previous fixture",ylabel="Current home fixtures",
           title="Prior results by expected win probability in the primary sample")
    ax.legend(frameon=False)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.spines[["top","right"]].set_visible(False)
    ax.set_ylim(0,max(max(int(r[k]) for r in bins) for k in ("wins","losses"))*1.16)
    fig.savefig(ROOT/"reports/primary_probability_support.png",dpi=160)
    plt.close(fig)


if __name__=="__main__":main()

