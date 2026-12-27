"""Turn a saved Buffer list_posts result (includeMetrics: true) into performance.csv and print a ranking.
Usage: python3 engine/stats.py /path/to/list_posts.json"""
import json,sys,csv,datetime,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d=json.load(open(sys.argv[1])); d=d[0] if isinstance(d,list) else d
KEY={"cabin lights":"01","your eyes are ready":"01","plane door":"02","holds the door":"02","oxygen":"03","tiny hole":"04","balances pressure between the panes":"04","ashtray":"05","cross-check":"06","seat must be upright":"07","reclined seat":"07","food":"08","ears pop":"09","thirsty":"10","triangle":"11","whoosh":"12","board on the left":"13","wings bend":"14","windows are round":"15","white lines":"16","row 13":"17"}
kp=R+"/video_keys.json"; KEY.update(json.load(open(kp)) if os.path.exists(kp) else {})
today=datetime.date.today().isoformat(); rows=[]
for e in d["edges"]:
    n=e["node"]
    if n["status"]!="sent": continue
    t=n["text"].lower(); vid=next((v for k,v in KEY.items() if k in t),"??"); m={x["type"]:x["value"] for x in n.get("metrics") or []}
    dur=(n["assets"][0]["video"]["durationMs"] or 0)/1000 if n["assets"] and n["assets"][0].get("video") else 0
    aw=m.get("averageTimeWatched"); rows.append([today,vid,n["channelService"],n["sentAt"][:16],m.get("views",""),aw if aw is not None else "",round(100*aw/dur) if aw and dur else "",m.get("reactions",""),m.get("shares",""),m.get("saves",""),m.get("comments","")])
rows.sort(key=lambda r:(r[2],r[1])); H=["checked","video","platform","sent_utc","views","avg_watch_s","avg_watch_pct","reactions","shares","saves","comments"]
p=R+"/performance.csv"; old=[r for r in csv.reader(open(p))][1:] if os.path.exists(p) and open(p).readline().startswith("checked,video,platform") else []
csv.writer(open(p,"w",newline="")).writerows([H]+[r for r in old if r[0]!=today]+rows)
for r in rows: print(*r[1:],sep="\t")
