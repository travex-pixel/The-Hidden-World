from itertools import combinations
from copycat import handover
from factory.common import *
from factory.checks import *
from factory.index import search
from factory.providers import Manual

NUMERALS = "I II III IV V VI VII VIII IX X XI XII".split()


def compile_segments(p, direction, answers):
    if len(answers["segments"]) != 4: raise ValueError("Four segments required")
    assets, states, chapters_by_seg, proofs = {}, [], [], []
    for i,entry in enumerate(answers["segments"]):
        if len(entry["chapters"]) != 3: raise ValueError("The short serial uses three chapters per segment")
        folder=p/"segments"/f"s{i+1}"
        cast, chapters, plan, whitelist, pins, history, times = {}, [], [], {}, {}, [], []
        number, clock = 0, 0.
        start = direction["counter_start"] + sum(direction["increments"][:i])
        expected = start + direction["increments"][i]
        cfg={"_config":{"timebase":"shot","camera_profile":"living","scoreboard":{"label":direction["counter_label"],"start":start,"end":expected}}}
        for j,ch in enumerate(entry["chapters"]):
            times.append(dict(title=ch["title"],seconds=round(clock),source="estimated"))
            clock+=2
            beats=[]
            for line in ch["lines"]:
                number+=1
                bid=f"b{number:03}"
                sp=line["speaker"]
                subject=line["subject"]
                visual=dict(subjects=[subject],location="konoha_village",mood="quiet",shot="medium",query=line.get("query",subject+" quiet portrait"),non_canon=False)
                beat=dict(id=bid,text=line["text"],speaker=sp,register="low",direction="[softly]" if number%2 else "",emotion="softly",pause_class="turn",pause_after_ms=300,visuals=[visual],camera=None,vfx=[],sfx=[])
                if "counter" in line: beat["counter"]={"years":line["counter"]}
                beats.append(beat)
                cast[sp]=dict(description=direction["cast"][sp])
                duration=len(line["text"].split())*60/direction["wpm"]+.3
                picks=search(visual["query"],available=True,history=history,start=clock,story=direction["story"],subject=subject)
                if not picks: raise ValueError(f"{folder.name}/{bid}: no eligible local {subject} reference")
                pick=picks[0]
                key=pick["id"]
                assets[key]={k:pick[k] for k in ("id","path","source_url","dhash")}
                assets[key].update(DOMAIN,sha256=sha(ROOT/pick["path"]),provenance="Repository reference still; underlying anime artwork belongs to its rights holders.",crop="contain")
                whitelist[key]=pick["label"] or dict(who=pick["who"],scene="neutral_portrait",time="neutral")
                pins[bid+"#0"]=dict(asset_id=key,cam_amp=1.0)
                shot=dict(id=key,beat=bid,start=round(clock,3),duration=round(duration,3),text=line["text"],dhash=pick["dhash"],who=pick["who"],crop="contain",cam_amp=1.0,composition="Full reference frame; verify speaking face at final crop.",candidates=[dict(id=r["id"],reason=r["reason"]) for r in picks[:4]])
                history.append(shot)
                plan.append(shot)
                clock+=duration
            chapters.append(dict(id=f"ch{j+1}",numeral=NUMERALS[3*i+j],title=ch["title"],card_seconds=2,music="archive_hushed",music_changes=[],beats=beats))
        script=dict(id=f"{direction['series']}-s{i+1}",domain="anime_naruto",franchise="naruto",title=direction["titles"][0],part=1,segment=i+1,registers=False,beast=False,target_wpm=direction["wpm"],targets=direction["targets"],loops_carried=[],revision=2,cast=cast,chapters=chapters)
        write(folder/"script.json",script)
        write(folder/"plan/cfg_base.json",cfg)
        write(folder/"shot_overrides.json",dict(cfg,**pins))
        write(folder/"whitelist.json",whitelist)
        write(folder/"picture_plan.json",plan)
        (folder/"brief.md").write_text(entry["summary"]+"\n")
        intervals=[]
        for a,b in combinations(range(len(plan)+1),2):
            seconds=plan[b-1]["start"]+plan[b-1]["duration"]-plan[a]["start"]+2.5
            if 40<=seconds<=58:
                intervals.append((a,b,seconds))
        pairs=next(((a,b) for a,b in combinations(intervals,2) if a[1]<=b[0]),None)
        choices=pairs or intervals[:2]
        if len(choices)<2: raise ValueError("Insufficient whole-beat Shorts windows")
        shorts=[dict(name=f"clip{k}",title=[entry["chapters"][k-1]["title"]],ranges=[[plan[a]["beat"],plan[b-1]["beat"]]],estimated_seconds=round(sec,2)) for k,(a,b,sec) in enumerate(choices,1)]
        write(folder/"shorts.json",dict(shorts=shorts))
        states.append(dict(segment=i+1,story=entry["state"],counter=expected))
        chapters_by_seg.append(dict(segment=i+1,duration=round(clock,2),chapters=times))
        ticks=[v for _,v,_ in handover.counter_events(script,start)]
        proofs.append(dict(segment=i+1,start=start,increments=[direction["increments"][i]],spoken=entry["spoken_values"],ticks=ticks))
    write(p/"assets/manifest.json",dict(DOMAIN,assets=assets))
    write(p/"handover/series_state.json",states)
    write(p/"reports/counter_proof.json",proofs)
    write(p/"packaging/chapters.json",chapters_by_seg)
    write(p/"bible_delta.json",dict(DOMAIN,initial=direction["story"],final=states[-1]))
    info=dict(titles=direction["titles"],chosen=direction["titles"][0],rationale=direction["rationale"],concepts=direction["concepts"],question=direction["question"],description=direction["logline"])
    write(p/"packaging/titles.json",info)
    (p/"packaging/thumbnail_concepts.md").write_text("\n".join(c["asset"]+" — "+c["text"]+" — "+c["layout"] for c in info["concepts"])+"\n")
    (p/"packaging/hooks.md").write_text(direction["hook"]+"\n"+"\n".join(direction["arc"])+"\n")
