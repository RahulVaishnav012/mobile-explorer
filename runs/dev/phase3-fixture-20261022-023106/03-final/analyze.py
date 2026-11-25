"""Expected-versus-observed analysis of the fixture live stages (final code). Usage: python3 -B analyze.py <fixture-evidence-dir>  (run from the project root)."""
import json,sys,glob; sys.path.insert(0,"mobile-explorer/scripts"); import me_state as S
G=sys.argv[1]; st=lambda n: json.load(open(f"{G}/02-live/stages/{n}.json"))
def snap(n,i): return S.load_snapshot(f"{st(n)['run_dir']}/captures/C{i:04d}.json")
def rec(n,i): return json.load(open(f"{st(n)['run_dir']}/captures/C{i:04d}.json"))
VP={"viewport_items","viewport_order"}; rows=[]
def row(name,exp,obs,ok): rows.append((name,exp,obs,ok)); print(("PASS " if ok else "FAIL ")+name+" | expected: "+exp+" | observed: "+obs)
for n,idx,exp in (("F2-dialog",3,"dialog"),("F2-dialog",4,"dialog"),("F3-sheet",3,"bottom_sheet"),("F3-sheet",4,"bottom_sheet"),("F2-dialog",1,"main"),("F2-dialog",5,"main"),("F3-sheet",5,"main")):
    w=rec(n,idx)["window"]; row(f"{n} C{idx} window kind",exp,f"{w['kind']} ({w['confidence']}; {','.join(w['signals'])}; {w['marking']})",w["kind"]==exp)
w=rec("F3-sheet",3)["window"]; row("bottom sheet confidence","weak (framework dialog, no sheet id)",w["confidence"],w["confidence"]=="weak")
w=rec("F2-dialog",3)["window"]; row("dialog confidence","strong (alert panel ids)",w["confidence"],w["confidence"]=="strong")
ks=[]
for n in ("F1-main-counters","F2-dialog","F3-sheet","F4b-scroll","F7-observe-after-launch","F9-observe-after-restart"):
    for c in glob.glob(st(n)["run_dir"]+"/captures/C*.json"):
        k=json.load(open(c))["keyboard"]; ks.append((k["state"],k["marking"],"both" if "confirmed" in k["basis"] else "single"))
both=sum(1 for k in ks if k==("hidden","observed","both")); single=sum(1 for k in ks if k==("hidden","observed","single"))
row("keyboard on a screen without a text field","hidden and observed in every capture; both sources where the system query answered",f"{len(ks)} captures: {both} confirmed by both sources, {single} single-source (independent query returned nothing), others {len(ks)-both-single}",both+single==len(ks) and single<=2)
cm=lambda x,y: S.classify(x,y)
row("main vs dialog","structural",cm(snap("F2-dialog",2),snap("F2-dialog",3))["class"],cm(snap("F2-dialog",2),snap("F2-dialog",3))["class"]=="structural")
row("main vs bottom sheet","structural",cm(snap("F3-sheet",2),snap("F3-sheet",3))["class"],cm(snap("F3-sheet",2),snap("F3-sheet",3))["class"]=="structural")
row("dialog recapture while open","equivalent",cm(snap("F2-dialog",3),snap("F2-dialog",4))["class"],cm(snap("F2-dialog",3),snap("F2-dialog",4))["class"]=="equivalent")
row("sheet recapture while open","equivalent",cm(snap("F3-sheet",3),snap("F3-sheet",4))["class"],cm(snap("F3-sheet",3),snap("F3-sheet",4))["class"]=="equivalent")
a,b=snap("F1-main-counters",1),snap("F1-main-counters",2); c=cm(a,b)
row("recapture with the automatic counter","content-only (Seconds), structure and viewport the same",f"{c['class']} differs_in={c['differs_in']}",c["class"]=="content-only" and c["differs_in"]==["outside_content"] and a["fingerprints"]["l1"]==b["fingerprints"]["l1"])
t=lambda s:[e["text"] for e in s["elements"] if e["text"].startswith("Ticks")]
a,b,d=snap("F1-main-counters",2),snap("F1-main-counters",4),snap("F1-main-counters",6)
row("Tick pressed (button counter)","Ticks 0 -> 1 -> 2 visible in the records, content-only",f"{t(a)} {t(b)} {t(d)}; {cm(a,b)['class']}",t(a)==["Ticks: 0"] and t(b)==["Ticks: 1"] and t(d)==["Ticks: 2"] and cm(a,b)["class"]=="content-only")
secs=[e["text"] for i in range(1,8) for e in snap("F1-main-counters",i)["elements"] if e["text"].startswith("Seconds")]
row("counter values kept (7 captures)","7 distinct Seconds values",f"{len(set(secs))} distinct",len(set(secs))==7)
n="F4b-scroll"; sn={i:snap(n,i) for i in range(1,20)}; ca={i:rec(n,i) for i in range(1,20)}
vp=lambda x,y: bool(VP & set(cm(sn[x],sn[y])["differs_in"]))
top=[1,2,3,19]; bot=[6,7,8,9,10]
row("top-of-list captures with different gesture history","same viewport",f"gesture_index={[ca[i]['scroll']['gesture_index'] for i in top]}; equal={not any(vp(top[0],j) for j in top)}",not any(vp(top[0],j) for j in top))
row("bottom captures incl. 3 ineffective gestures","same viewport",f"gesture_index={[ca[i]['scroll']['gesture_index'] for i in bot]}; equal={not any(vp(bot[0],j) for j in bot)}",not any(vp(bot[0],j) for j in bot))
row("down:2 then up:2 returns to the start","C19 viewport == C14 == C1",f"{not vp(19,14)} {not vp(19,1)}",not vp(19,14) and not vp(19,1))
row("different visible items distinguishable","top != bottom != middle",f"{vp(1,6)} {vp(1,4)} {vp(4,6)} {vp(15,16)}",vp(1,6) and vp(1,4) and vp(4,6) and vp(15,16))
fl=[x["effective"] for s in st(n)["steps"] if "gestures" in s for x in s["gestures"]]
row("ineffective gestures flagged (at the top: 1; at the bottom: 3)","effective=false for gestures at an end that move nothing",str(fl),fl[0] is False and fl[4:7]==[False,False,False] and fl[1:4]==[True]*3)
print("anchor shifts (px, relative, down +):",[ca[i]["scroll"]["position"].get("shift_px") for i in (4,5,6,11,12,13)])
a=snap("F1-main-counters",1); outs=[(cm(a,x)["class"],cm(a,x)["differs_in"]) for x in (snap("F7-observe-after-launch",1),snap("F9-observe-after-restart",1),snap("F9-observe-after-restart",2))]
row("main screen after stop+launch and restart vs the first capture","only the counter can differ (it restarts at 1 after each launch, so equal or content-only are both correct)",str(outs),all((c=="equivalent" and not d) or (c=="content-only" and d==["outside_content"]) for c,d in outs))
bad=[r for r in rows if not r[3]]; print(f"\n{len(rows)-len(bad)}/{len(rows)} expectations met")
json.dump([{"name":r[0],"expected":r[1],"observed":r[2],"met":r[3]} for r in rows],open(G+"/03-final/expected-vs-observed.json","w"),indent=1)
