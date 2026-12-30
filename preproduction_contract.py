"""STROYKIT Preproduction Package v1.0.

One explicit approval artifact derived from the 14-operation strategy draft.
Completeness is not creative success: no pass without actual verification.
No video generation and no changes to Audience Graph.
"""
from __future__ import annotations

import re
from typing import Any
from preproduction_staging import apply_staging

REQUIRED_FRAME_FIELDS=(
 "number","start","end","purpose","composition","action","camera",
 "continuity","sound","transition",
)
SECTIONS=(
 ("idea","Паспорт идеи"),
 ("script","Сценарий и драматургия"),
 ("director","Персонажи, локации и технические ограничения"),
 ("storyboard","Покадровый режиссёрский план"),
 ("sound","Озвучка, музыка и эффекты"),
 ("qa","Content Standard v0.3"),
)
# These are context-based suggestions, not claims about the source video.
CAMERA={
 "Неожиданное событие":[
  ("общий план","Фиксированная камера со стороны наблюдателя; одновременно видны опасная зона и объект."),
  ("средний план","Тот же горизонт и локация; без приближения в момент быстрого опасного движения."),
  ("общий план","Вернуться к исходной оси камеры, чтобы зритель увидел связь объекта и последствия."),
  ("технический средний план","Перейти к отдельному техническому ракурсу с неизменной геометрией конструкции."),
  ("общий финальный план","Повторить исходную композицию, показав результат или корректное устройство."),
 ],
 "Бытовой конфликт":[
  ("общий план","Фиксировать обе стороны ситуации в едином пространстве."),
  ("чередование средних планов","Сохранять линии взгляда и пространственное положение персонажей."),
  ("общий план","Показать объект конфликта с обеими позициями персонажей."),
  ("крупный технический план","Подробно показать различающийся параметр без искажения конструкции."),
  ("общий план","Вернуться к той же пространственной оси для развязки."),
 ],
 "Визуальный эксперимент":[
  ("крупный сравнительный план","Показать оба образца при одном масштабе, освещении и условиях."),
  ("макроплан","Изолировать один физически наблюдаемый параметр."),
  ("крупный сравнительный план","Постоянные геометрия, освещение, профиль и интенсивность воздействия."),
  ("макроплан с фиксированным ракурсом","Показать причинный механизм, не скрывая путь действия."),
  ("средний сравнительный план","Вернуть два узла в один кадр без подмены условий."),
 ],
 "Скрытая причина":[
  ("общий план","Показать внешний объект в исходном виде."),
  ("крупный план","Визуально обозначить конкретный нерешённый технический вопрос."),
  ("объёмный технический разрез","Открыть только нужный узел, оставив геометрию несущих деталей прежней."),
  ("средний технический план","Демонстрировать проверяемое решение в том же узле."),
  ("общий план","Вернуться к исходному внешнему виду объекта."),
 ],
 "Визуальная трансформация":[
  ("общий план","Зафиксировать ракурс, дистанцию и освещение исходного объекта."),
  ("средний план","Показать проблемную деталь без изменения окружающей геометрии."),
  ("крупный план","Показать проверку или подготовку, если этого требует изделие."),
  ("крупный план","Показать реальное действие на той же поверхности."),
  ("повтор общего плана","Сопоставить результат с исходником при том же свете и ракурсе."),
 ],
 "Практическое открытие":[
  ("средний план","Показать конкретное неудобство в понятной бытовой ситуации."),
  ("общий план сверху","Сделать расположение объектов измеримым и наглядным."),
  ("фиксированный средний план","Оставить размеры, границы участка или узла постоянными."),
  ("технический план","Показать проверяемую последовательность решения."),
  ("общий финальный план","Продемонстрировать результат тем же действием, что в начале."),
 ],
}

def _str(v: Any)->str:
    return str(v or "").strip()

def _draft_audio(shot: dict)->dict:
    # Existing story-specific sound is retained. The final TTS script is NOT invented.
    return {"frame":shot["number"],"range_sec":[shot["start"],shot["end"]],
            "speech_text":"","speech_status":"requires_written_line_or_deliberate_silence",
            "sfx":shot.get("sound") or "Нет",
            "music":"Уточнить темп и лицензирование после согласования монтажа.",
            "pause":"Уточнить в сценарии"}

def build_package(strategy: dict, voice: dict | None=None)->dict:
    if not isinstance(strategy,dict) or not isinstance(strategy.get("operations"),list):
        raise ValueError("Нужен корректный результат 14-операционного конструктора")
    results={step["id"]:step["result"] for step in strategy["operations"]}
    frames=list(strategy.get("storyboard") or [])
    camera_plan=CAMERA.get(strategy.get("mechanic"),[])
    storyboard=[]
    for i,frame in enumerate(frames):
        camera_size,camera_action=(camera_plan[i] if i<len(camera_plan) else
                                    ("средний план","Ракурс назначается по смыслу действия."))
        storyboard.append({
            **frame,
            "shot_size":camera_size,
            "camera":camera_action,
            "object_state_before":"Требуется конкретизация исходного состояния всех движущихся предметов.",
            "object_state_after":"Требуется конкретизация положения всех объектов после действия.",
            "visible_proof":"Действие и механизм должны быть технически проверены до утверждения.",
            "on_screen_text":"Отсутствует, кроме утверждённых титров и плашки магазина.",
            "safe_area":"Титры и плашка в пределах безопасной зоны платформы.",
            "shot_status":"draft_requires_precise_staging",
        })
    storyboard=apply_staging(strategy.get("problem_id"),storyboard)
    voice=voice if isinstance(voice,dict) and voice.get("available") else {}
    voice_lines=voice.get("lines") or []
    voice_by_frame={int(item.get("frame") or 0):item for item in voice_lines}
    story=results["07"];idea=results["04"];technical=results["08"]
    origin=str(strategy.get("story_origin") or "unknown")
    output={
      "version":"preproduction-v1.0",
      "source_problem_id":strategy.get("problem_id"),
      "title":strategy.get("title"),
      "status":"draft_requires_completion",
      "sections":{
       "idea":{
          "problem":results["01"],
          "product":results["02"],
          "universal_interest":results["03"]["universal_interest"],
          "main_idea":idea["main_idea"],
          "mechanic":results["05"],
          "source_status":results["01"]["evidence_status"],
       },
       "script":{
          "SCQA":results["06"]["scqa"],
          "hook_action":story["storyline"][0]["action"] if story["storyline"] else "",
          "storyline":story["storyline"],
          "ending_action":story["ending"],
          "exact_narration":voice.get("full_text",""),
          "narration_status":voice.get("status","not_written"),
          "individuality":origin,
          "screenwriting_status":"editorial_outline_not_final_script"
       },
       "director":{
          "characters":results["09"]["characters"],
          "location":results["10"]["location"],
          "product_consistency":"Только продукты и совместимые исполнения СТРОЙКИТ.",
          "technical_checks":technical["technical_checks"],
          "technical_evidence_status":technical["proof_status"],
          "format":"9:16",
          "brand":"СтройКит; текст в безопасной зоне, без запрещённых прямых офферов."
       },
       "storyboard":{
          "duration_sec":results["11"]["duration_sec"],
          "shots":storyboard,
          "total_shots":len(storyboard)
       },
       "sound":{
          "frame_audio":[{**_draft_audio(x),
                            "speech_text":voice_by_frame.get(x["number"],{}).get("text",""),
                            "speech_status":voice_by_frame.get(x["number"],{}).get("speech_state","requires_written_line_or_deliberate_silence"),
                            "timing_fit":voice_by_frame.get(x["number"],{}).get("timing_fit","not_checked")}
                            for x in storyboard],
          "narration_status":voice.get("status","not_written"),
          "full_text":voice.get("full_text",""),
          "timing_conflict":bool(voice.get("has_timing_conflicts",False)),
          "final_music":"not_selected"
       },
       "qa":{
          "rubric":"v0.3",
          "preproduction_checks":strategy.get("qa"),
          "video_only_checks":"Выполняются только после производства, не отмечаются как прошедшие.",
          "publication_allowed":False
       }
      }
    }
    output["gaps"]=validate_package(output)
    output["ready_for_approval"]=not output["gaps"]
    return output

def validate_package(pkg: dict)->list[str]:
    """Strict and legible blockers; no false QA pass from presence of text."""
    sections=pkg.get("sections") or {}
    gaps=[]
    idea=sections.get("idea") or {}
    if idea.get("source_status")!="supported_observation":
        gaps.append("Подтвердить проблему по первоисточнику; гипотезу нельзя объявлять фактом.")
    script=sections.get("script") or {}
    if script.get("individuality")!="problem_specific_draft":
        gaps.append("Адаптировать сценарий под конкретную проблему — сейчас шаблон по товару.")
    if not _str(script.get("exact_narration")):
        gaps.append("Написать индивидуальный текст озвучки или зафиксировать сознательное решение без диктора.")
    elif script.get("narration_status")!="recording_ready_verified":
        gaps.append("Проверить и утвердить текст озвучки по смыслу, длительности и произношению.")
    if (sections.get("sound") or {}).get("timing_conflict"):
        gaps.append("Устранить несовпадение длительности реплик и кадров.")
    director=sections.get("director") or {}
    if director.get("technical_evidence_status")!="verified_by_instructions":
        gaps.append("Проверить технические узлы и применимость товара по инструкции и исходникам.")
    shots=(sections.get("storyboard") or {}).get("shots") or []
    if not shots:gaps.append("Нет покадровой раскадровки.")
    unstaged=[]
    for shot in shots:
        num=shot.get("number")
        if not all(_str(shot.get(key)) for key in ("composition","action","camera","continuity")):
            gaps.append("Кадр "+str(num)+": нет действия, композиции или правил непрерывности.")
        if shot.get("shot_status")!="verified":
            unstaged.append(str(num))
        if (shot.get("end") or 0)<=(shot.get("start") or 0):
            gaps.append("Кадр "+str(num)+": неверная длительность.")
    if unstaged:
        gaps.append("Проверить и утвердить режиссёрские действия и техническую непрерывность кадров: "+", ".join(unstaged)+".")
    if (sections.get("qa") or {}).get("preproduction_checks",{}).get("failed"):
        gaps.append("Исправить непройденные критерии Content Standard v0.3.")
    return gaps
