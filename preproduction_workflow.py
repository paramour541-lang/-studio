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
    pkg=build_package(draft)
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
        f'Кадр {x["frame"]}: {x["sfx"]}' for x in sound["frame_audio"]
      )+"\nТекст озвучки пока не готов.",
      "product_integration":str(sections["idea"]["product"]["name"]),
      "timing":str(story["duration_sec"])+" с, 9:16",
      "budget":"Платная генерация запрещена до согласования.",
      "qa_notes":notes[:11000],
      "approved":False,
    }
    return {"available":True,"problem":problem,"idea":idea,
            "preproduction":pre,"package":pkg,"strategy":draft,
            "note":"Создан неутверждённый пакет с явными блокирующими пробелами; редакционный черновик."}
