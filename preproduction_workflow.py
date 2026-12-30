"""Single-entry preproduction orchestration.

Selects an unused real problem-bank record, creates an unapproved Studio project,
and stores a structured director's package in studio_events. Read-only toward
Audience Graph. Does not spend credits, invent evidence or publish content.
"""
from __future__ import annotations

from autonomous_editor import idea_from_problem
from content_studio import clean_idea
from strategy_constructor import compose
from preproduction_contract import build_package
from preproduction_voice import make_voice_plan, SPEECH


def pick_problem(bank, projects):
    used=set()
    for project in projects:
        note=str((project.get("idea") or {}).get("source_note") or "")
        if note.startswith("Банк проблем "):
            used.add(note.split(";",1)[0].replace("Банк проблем ","").strip())
    candidates=[]
    for p in bank:
        if p.get("state")=="archived" or p.get("id") in used:continue
        try:
            draft=compose(p)
        except (ValueError, KeyError, TypeError):
            continue
        evidence=p.get("evidence_status")
        origin=p.get("source_type")
        independently_sourced=origin not in ("matrix","editorial") and evidence in ("verified","observed") and bool(p.get("source_url"))
        specific=draft.get("story_origin")=="problem_specific_draft"
        # Do not silently substitute a generic product storyboard for an unsupported problem.
        if not specific:continue
        score=(4 if independently_sourced else 0)+(2 if specific else 0)+(1 if p.get("state")=="approved" else 0)
        candidates.append((score,str(p.get("id") or ""),p,draft))
    candidates.sort(key=lambda t:(-t[0],t[1]))
    if not candidates:return None
    _,_,problem,draft=candidates[0]
    return problem,draft


def construct(bank,projects):
    selection=pick_problem(bank,projects)
    if not selection:
        return {"available":False,"reason":"В банке нет новых подходящих проблем; проверьте архив и источники."}
    problem,draft=selection
    voice=make_voice_plan(str(problem.get("id")),draft["storyboard"])
    if voice.get("available"):
        # Time is determined by the story and authored lines, never a fixed 14s/6-shot template.
        # Estimate 12 visible Russian characters per second plus a breathing margin.
        frames=draft["storyboard"]
        elapsed=0.0
        lines=SPEECH[str(problem["id"])]
        for frame,line in zip(frames,lines):
            written=line.strip()
            needed=round(max(1.0 if not written else 1.65,
                             (len(written)/12.0+0.35) if written else 1.0),2)
            frame["start"]=round(elapsed,2)
            elapsed=round(elapsed+needed,2)
            frame["end"]=elapsed
        draft["operations"][10]["result"]["duration_sec"]=round(elapsed,2)
        draft["operations"][10]["result"]["frames"]=frames
        voice=make_voice_plan(str(problem.get("id")),frames)
    pkg=build_package(draft,voice)
    idea=clean_idea(idea_from_problem(problem))
    sections=pkg["sections"]
    script=sections["script"]
    director=sections["director"]
    story=sections["storyboard"]
    sound=sections["sound"]
    qa=sections["qa"]
    plans=[]
    for shot in story["shots"]:
        plans.append(
            f'Кадр {shot["number"]}: {shot["start"]}–{shot["end"]} с; '
            f'{shot["purpose"]}; {shot["action"]}; '
            f'план {shot["shot_size"]}; камера: {shot["camera"]}.'
        )
    notes=("Content Standard v0.3 — незавершённый редакционный черновик. "
           "Обязательные подтверждения:\n"+"\n".join("- "+x for x in pkg["gaps"]))
    pre={
      "direction":"bridge",
      "hook":script["hook_action"],
      "scenario":"\n".join(plans),
      "characters":director["characters"],
      "locations":director["location"],
      "visual_plan":"\n".join(plans),
      "technical_proof":"; ".join(director["technical_checks"]),
      "audio_plan":"\n".join(
        f'Кадр {x["frame"]}: '+(x.get("speech_text") or "[осознанная тишина/текст не написан]")+
        "; эффект: "+x["sfx"] for x in sound["frame_audio"]
      ),
      "product_integration":str(sections["idea"]["product"]["name"]),
      "timing":str(story["duration_sec"])+" с, 9:16",
      "budget":"Платная генерация запрещена до согласования.",
      "qa_notes":notes[:11000],
      "approved":False,
    }
    return {"available":True,"problem":problem,"idea":idea,
            "preproduction":pre,"package":pkg,"strategy":draft,
            "note":"Создан неутверждённый пакет с явными блокирующими пробелами; редакционный черновик."}
