"""Generate the three portfolio charts and evidence manifest from the checked aggregates."""
import json
import sys
from hashlib import sha256
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analyze import ROOT, OUT, PIN, SOURCE
sys.path.insert(0, str(ROOT))
from scripts.chart_theme import ACCENT, HIGHLIGHT, INK, CANVAS, DPI, WIDE_SIZE, add_header, add_source, style_axis

PUBLIC = ROOT / "public"
URL = "https://www.opendata.nhs.scot/dataset/weekly-accident-and-emergency-activity-and-waiting-times"


def digest(p):
    if p.suffix == ".png":
        return sha256(p.read_bytes()).hexdigest()
    return sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def chart(title, subtitle, labels, series, ytitle, stem):
    fig, ax = plt.subplots(figsize=WIDE_SIZE,facecolor=CANVAS)
    fig.subplots_adjust(top=.77,bottom=.18,left=.11,right=.96)
    style_axis(ax)
    add_header(fig,title,subtitle)
    x=np.arange(len(labels))
    for i,(name, values) in enumerate(series):
        width=.36 if len(series)==2 else .48
        bars=ax.bar(x+(i-(len(series)-1)/2)*width,values,width,color=[ACCENT,HIGHLIGHT][i])
        fmt="{:,.0f}" if stem=="bands" else "{:.2f}%"
        ax.bar_label(bars,labels=[fmt.format(v) for v in values],padding=5,color=INK,fontsize=12)
        if len(series)>1:
            bars.set_label(name)
    if len(series)>1:
        ax.legend(frameon=False,ncols=2,loc="upper center")
    ax.set_xticks(x,labels)
    ax.set_ylabel(ytitle,labelpad=10)
    ax.set_ylim(0,max(max(y) for _,y in series)*1.3)
    add_source(fig,"Public Health Scotland · Weekly A&E · Open Government Licence · 30 sites · Unplanned attendances")
    path=f"/images/emergency-care-{stem}.png"
    fig.savefig(PUBLIC/path[1:],dpi=DPI,metadata={"Software":"Emergency care analysis"})
    plt.close(fig)
    return path


def main():
    d=json.loads(OUT.read_text())
    assert d["sourceSha256"] == PIN == sha256(SOURCE.read_bytes()).hexdigest()
    years=d["years"]
    labels=["52 weeks to 7 Dec 2025","52 weeks to 6 Dec 2026"]
    bands=[]
    for label,y in zip(labels,years):
        n,short,four,eight,twelve=y["totals"]
        assert short+four==n
        bands.append((label,[four-eight,eight-twelve,twelve]))
    drivers=list(d["drivers"].values())
    charts=[
        chart("Longer waits accounted for most of the increase",
              "Visits exceeding four hours, split into non-overlapping groups",
              ["Over 4 to 8 hours","Over 8 to 12 hours","Over 12 hours"],bands,"Unplanned attendances","bands"),
        chart("Higher delay rates mattered more than extra arrivals",
              "Share of each year-over-year increase attributed to the change in each component",
              ["Over 4 hours","Over 8 hours","Over 12 hours"],
              [(name,[100*r[key]/r["change"] for r in drivers]) for name,key in
               [("Attendance volume","volume"),("Within-site delay rate","rate")]],
              "Share of change (%)","drivers"),
        chart("The better rate forecast changed between years",
              "Four-week forecasts of visits lasting over four hours · lower error is better",
              ["Same period last year","52-week rate","8-week rate"],
              [(label,[y["forecast"][k]["wape"] for k in ["seasonal","annualRate","recent"]])
               for label,y in zip(labels,years)],"Weighted absolute percentage error (%)","forecast")
    ]
    manifest={"schemaVersion":2,"caseId":"emergency-care","status":"verified",
        "source":{"publisher":"Public Health Scotland","name":"Weekly A&E Activity and Waiting Times",
                  "url":URL,"license":"UK Open Government Licence","sha256":PIN,"rows":d["rawRows"],
                  "grain":"Week ending, treatment location and attendance category. See the historical key exception.",
                  "analysisPeriod":[d["start"],d["end"]]},
        "validation":{"checks":["Source digest, raw dimensions, nulls, nested thresholds and four-hour reconciliation",
            "Exactly 30 complete sites for 158 consecutive weeks","Midpoint contributions reconcile to observed increases",
            "26 non-overlapping forecast periods with a two-week gap"],
            "metricsFile":"/data/"+OUT.name,"metricsSha256":digest(OUT),
            "analysisHashes":{name:digest(Path(__file__).with_name(name)) for name in ["analyze.py","publish.py","PLAN.md"]}},
        "artifacts":charts,"artifactHashes":{path:digest(PUBLIC/path[1:]) for path in charts},
        "evidenceBoundary":"Historical analysis of aggregate emergency attendance durations. No individual outcomes, staffing effects, intervention or realized savings."}
    (PUBLIC/"data/evidence/emergency-care.json").write_text(json.dumps(manifest,indent=2)+"\n",newline="\n")


if __name__=="__main__":
    main()
