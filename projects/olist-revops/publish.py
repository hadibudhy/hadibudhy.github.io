"""Publish only derived aggregates and plots. Credit Olist on each graphic."""
import hashlib
import json
import sys
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
from analyze import HASHES, OUT, ROOT, CHANNELS

sys.path.insert(0,str(ROOT))
from scripts.chart_theme import ACCENT, HIGHLIGHT, SECONDARY, INK, WIDE_SIZE, CANVAS, DPI, style_axis, style_figure, add_header, add_source

HERE=Path(__file__).parent
PUBLIC=ROOT/"public"
names=["Organic search","Paid search","Social"]
colors=[ACCENT,HIGHLIGHT,SECONDARY]


def sha(p):
    content=p.read_bytes()
    if p.suffix != ".png":
        content=content.replace(b"\r\n",b"\n")
    return hashlib.sha256(content).hexdigest()


def figure(title,context):
    fig,ax=plt.subplots(figsize=WIDE_SIZE, facecolor=CANVAS)
    style_figure(fig)
    style_axis(ax)
    fig.subplots_adjust(top=.77,left=.1,right=.96,bottom=.17)
    add_header(fig,title,context)
    add_source(fig,"Olist · Marketing Funnel and Brazilian E-Commerce · CC BY-NC-SA 4.0 · Analysis by Hadi Budhy")
    return fig,ax


def save(fig,stem):
    path="/images/olist-"+stem+".png"
    fig.savefig(PUBLIC/path[1:],dpi=DPI,metadata={"Software":"Olist sales analysis"})
    plt.close(fig)
    return path


def main():
    d=json.loads(OUT.read_text())
    rows=[d["channels"][k] for k in CHANNELS]
    charts=[]
    fig,ax=figure("Search channels closed about one in ten leads",
                  "January–May 2018 · Both measures use all eligible leads in each channel")
    x=np.arange(3)
    for i,label in enumerate(["Won within 30 days","Won, then linked to a sale within 30 days"]):
        y=[100*(r["wins"] if i==0 else r["d30"]["active"])/r["leads"] for r in rows]
        ax.bar_label(ax.bar(x+(i-.5)*.33,y,.33,color=colors[i],label=label),fmt="%.2f%%",padding=4,fontsize=11)
    ax.set_xticks(x,[f"{name} (n={r['leads']:,})" for name,r in zip(names,rows)])
    ax.set_ylabel("Share of leads (%)")
    ax.set_ylim(0,13)
    ax.legend(loc="upper center",ncol=2,frameon=False)
    charts.append(save(fig,"conversion"))
    fig,ax=figure("The leading search channel changes with the window",
                  "Leads with a 30-day win and a linked purchase later marked delivered · unadjusted rates")
    for name,row,color,marker in zip(names,rows,colors,['o','s','^']):
        y=[100*row[f"d{n}"]["active"]/row["leads"] for n in [14,30,60]]
        ax.plot([14,30,60],y,marker=marker,linewidth=2.6,markersize=8,color=color)
        ax.annotate(f"{name}   {y[-1]:.2f}%",(60,y[-1]),xytext=(12,-4),textcoords="offset points",color=INK,fontsize=11)
    ax.set_xlim(10,78)
    ax.set_ylim(-.12,4.65)
    ax.set_xticks([14,30,60])
    ax.set_ylabel("Share of leads (%)")
    ax.set_xlabel("Days after the deal was won")
    charts.append(save(fig,"windows"))
    fig,ax=figure("Paid search led on recorded item value per lead",
                  "First 30 days after winning · Stress test removes the top seller’s value but keeps the lead count")
    for i,label in enumerate(["All linked sales","Excluding largest seller per channel"]):
        y=[(r["d30"]["cents"]-i*r["d30"]["maxCents"])/100/r["leads"] for r in rows]
        ax.bar_label(ax.bar(x+(i-.5)*.33,y,.33,color=colors[i],label=label),fmt="%.2f",padding=4,fontsize=11)
    ax.set_xticks(x,names)
    ax.set_ylabel("Delivered item value per lead (R$)")
    ax.set_ylim(0,12.5)
    ax.legend(loc="upper center",ncol=2,frameon=False)
    charts.append(save(fig,"value"))
    ev={"schemaVersion":2,"caseId":"olist-revops","status":"verified",
        "source":{"publisher":"Olist","name":"Marketing Funnel by Olist and Brazilian E-Commerce Public Dataset by Olist",
        "url":"https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist","ordersUrl":"https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce",
        "license":"CC BY-NC-SA 4.0","licenseUrl":"https://creativecommons.org/licenses/by-nc-sa/4.0/",
        "sha256":HASHES,"grain":"One sampled lead linked to a win and seller-specific order lines","period":"2018-01-01 through 2018-05-31, first contact"},
        "validation":{"checks":["Pinned archives and join keys","Equal follow-up for qualifying wins","Independent SQL cohort totals","Month-standardized bootstrap and seller concentration checks"],
        "metricsFile":"/data/"+OUT.name,"metricsSha256":sha(OUT),
        "analysisHashes":{k:sha(HERE/k) for k in ["PLAN.md","analyze.py","check.py","publish.py"]}},
        "artifacts":charts,"artifactHashes":{k:sha(PUBLIC/k[1:]) for k in charts},
        "evidenceBoundary":"Observed records from two samples. Missing orders remain unresolved. Merchandise value cannot measure Olist revenue, acquisition return or causal impact."}
    (PUBLIC/"data/evidence/olist-revops.json").write_text(json.dumps(ev,indent=2,ensure_ascii=False)+"\n",encoding="utf-8",newline="\n")


if __name__=="__main__":
    main()
