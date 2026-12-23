"""Run from the repository root. Only aggregate records go into the static export."""
from pathlib import Path
from zipfile import ZipFile
import hashlib
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public/data/olist-revops-metrics.json"
HASHES = {"funnel": "d476efe8d16ab267ce10535859ed3dd2d6e186bbb50c9d405a1e7bc05c200171",
          "commerce": "967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784"}
CHANNELS = ["organic_search", "paid_search", "social"]


def read(source, table, columns, dates):
    with ZipFile(source) as z:
        return pd.read_csv(z.open("olist_"+table+"_dataset.csv"), usecols=columns,parse_dates=dates)


def prepare():
    files = {k:ROOT/f"analysis_data/portfolio-sources/olist-{k}.zip" for k in HASHES}
    for name, p in files.items():
        if hashlib.sha256(p.read_bytes()).hexdigest() != HASHES[name]:
            raise ValueError(f"Unexpected Olist {name} archive")
    leads=read(files["funnel"],"marketing_qualified_leads",["mql_id","first_contact_date","origin"],["first_contact_date"])
    deals=read(files["funnel"],"closed_deals",["mql_id","seller_id","won_date"],["won_date"])
    items=read(files["commerce"],"order_items",["order_id","order_item_id","seller_id","price"],[])
    orders=read(files["commerce"],"orders",["order_id","order_purchase_timestamp","order_status"],["order_purchase_timestamp"])
    assert [len(d) for d in [leads,deals,items,orders]] == [8000,842,112650,99441]
    assert leads.mql_id.is_unique and deals.mql_id.is_unique and deals.seller_id.is_unique
    assert orders.order_id.is_unique and not items.duplicated(["order_id","order_item_id"]).any()
    assert not any(x.isna().any().any() for x in [leads.drop(columns="origin"),deals,items,orders])
    assert deals.mql_id.isin(leads.mql_id).all() and items.order_id.isin(orders.order_id).all()
    assert leads.origin.value_counts().head(3).index.tolist()==CHANNELS
    joined=leads.merge(deals,on="mql_id",how="left",validate="one_to_one")
    joined["lag"]=(joined.won_date.dt.normalize()-joined.first_contact_date).dt.days
    sales=items.merge(orders,on="order_id",validate="many_to_one").merge(deals,on="seller_id",validate="many_to_one")
    sales["elapsed"]=sales.order_purchase_timestamp-sales.won_date
    sales["cents"]=(sales.price*100).round().astype("int64")
    assert (sales.elapsed>=pd.Timedelta(0)).all() and (sales.cents>0).all()
    cohort=joined[joined.first_contact_date.between("2018-01-01","2018-05-31")].copy()
    bad=cohort.lag.lt(0)
    audit=dict(leads=len(leads),wins=len(deals),orders=len(orders),items=len(items),
        unmatchedSource=int(leads.origin.isna().sum()), unknownSource=int(leads.origin.eq("unknown").sum()),
        linkedSellers=sales.seller_id.nunique(), linkedOrders=sales.order_id.nunique(),linkedLines=len(sales),
        negativeLag=int(joined.lag.lt(0).sum()),excludedWithinPeriod=int(bad.sum()),
        lateWins=int(deals.won_date.gt(orders.order_purchase_timestamp.max()).sum()),
        lastWin=str(deals.won_date.max()),lastOrder=str(orders.order_purchase_timestamp.max()),
        lastDeliveredPurchase=str(orders.loc[orders.order_status.eq("delivered"),"order_purchase_timestamp"].max()))
    cohort=cohort[~bad].copy()
    cohort["month"]=cohort.first_contact_date.dt.month
    cohort["won"]=cohort.lag.between(0,29)
    assert cohort.loc[cohort.won,"won_date"].max()+pd.Timedelta(days=60) < pd.Timestamp("2018-08-29")
    for key, days in [("d14",14),("d30",30),("d60",60),("any30",30)]:
        valid=sales.elapsed.lt(pd.Timedelta(days=days))
        if key!="any30":
            valid &= sales.order_status.eq("delivered")
        sums=sales.loc[valid].groupby("mql_id").cents.sum()
        cohort[key]=cohort.mql_id.map(sums).fillna(0).astype("int64").where(cohort.won,0)
    return cohort,audit


def summary(group):
    row={"leads":len(group),"wins":int(group.won.sum())}
    for k in ["d14","d30","d60","any30"]:
        row[k]={"active":int(group[k].gt(0).sum()),"cents":int(group[k].sum()),"maxCents":int(group[k].max())}
    return row


def run():
    cohort,audit=prepare()
    focus=cohort[cohort.origin.isin(CHANNELS)]
    weights=focus.month.value_counts(normalize=True).sort_index()
    rng=np.random.default_rng(42)
    simulations={}
    channels={}
    for name in CHANNELS:
        group=focus[focus.origin==name]
        row=summary(group)
        row["early"]=summary(group[group.month<=3])
        row["late"]=summary(group[group.month>=4])
        row["months"]=[]
        samples=np.zeros((5000,3))
        for month, weight in weights.items():
            m=group[group.month==month]
            row["months"].append(summary(m))
            features=np.column_stack([m.won,m.d30>0,m.d30/100])
            draws=rng.multinomial(len(m),np.full(len(m),1/len(m)),size=len(samples))
            samples+=weight*(draws@features)/len(m)
        simulations[name]=samples
        row["adjusted"]={k:sum(float(w)*(m["wins"] if k=="wins" else m[k]["active"])/m["leads"]
                             for m,w in zip(row["months"],weights)) for k in ("wins","d14","d30","d60")}
        row["adjusted"]["value"]=sum(float(w)*m["d30"]["cents"]/100/m["leads"] for m,w in zip(row["months"],weights))
        channels[name]=row
    intervals={}
    for i,a in enumerate(CHANNELS):
        for b in CHANNELS[i+1:]:
            delta=(simulations[a]-simulations[b])*[100,100,1]
            intervals[a+"-"+b]=dict(zip(["winPP","activationPP","valueBRL"],np.quantile(delta,[.025,.975],axis=0).T.round(4).tolist()))
    data=dict(audit=audit,overall=summary(cohort),focus=summary(focus),weights=weights.tolist(),channels=channels,intervals=intervals)
    OUT.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")
    print(audit,data["overall"],data["focus"])
    for key,r in channels.items():
        print(key,r["leads"],r["wins"],[r[k]["active"] for k in ("d14","d30","d60","any30")],r["d30"],r["adjusted"])
        for subset in [r,r["early"],r["late"]]:
            print([round(x/subset["leads"],3) for x in [subset["wins"]*100,subset["d30"]["active"]*100,subset["d30"]["cents"]/100,(subset["d30"]["cents"]-subset["d30"]["maxCents"])/100,subset["any30"]["cents"]/100]])
    print(intervals)


if __name__=="__main__":
    run()
