"""Editorially written speech drafts for specific STROYKIT problem variants.

These are draft words for future approval, NOT tested voiceover, established
technical claims, buyer quotes or generated speech. No paid APIs.
Each line aligns with one storyboard beat. Empty line = intentional silence.
"""
from __future__ import annotations

SPEECH={
 "PB001":[
  "Вот он — долгожданный выходной.",
  "Но забор опять напоминает о себе.",
  "",
  "Дерево и металл требуют разного ухода.",
  "А какой забор выбрали бы вы?"
 ],
 "PB002":[
  "Кажется, забор почти закрытый?",
  "А теперь шагните в сторону.",
  "",
  "Всё зависит от профиля и шага планок.",
  "Проверьте видимость до установки."
 ],
 "PB004":[
  "Уверены, что машина стоит в безопасном месте?",
  "",
  "Снег с крыши может сойти неожиданно.",
  "Зону под скатом надо учитывать заранее.",
  "Снегозадержание подбирают по расчёту."
 ],
 "PB010":[
  "Корзина красивая. Но подойдёт ли она блоку?",
  "Вот почему нельзя забывать о зазорах.",
  "Сначала измеряем сам блок.",
  "Потом проверяем размеры и доступ.",
  "И только после этого выбираем корзину."
 ],
 "PB013":[
  "Мечтали об огороде, а ходите кругами?",
  "",
  "Посмотрите на дорожки сверху.",
  "Грядки лучше планировать вместе с проходами.",
  "Чтобы к посадкам можно было подойти."
 ],
 "PB014":[
  "Куда поставить первые грядки?",
  "Вот так проход быстро превращается в лабиринт.",
  "",
  "Сначала планируем доступ к посадкам.",
  "А уже потом выбираем размеры грядок."
 ],
 "PB016":[
  "Два оттенка выглядят одинаково?",
  "При одном свете разница уже заметна.",
  "",
  "Сначала сверяем покрытие и цвет.",
  "Пробу делаем на незаметном участке."
 ],
 "PB017":[
  "Почти закончили? А саморез точно тот?",
  "Похожие крепежи могут решать разные задачи.",
  "",
  "Проверьте основание и материал.",
  "И только после этого подбирайте крепёж."
 ],
 "PB019":[
  "Дом обновили. Кажется, всё готово.",
  "А теперь посмотрите на ограждение.",
  "",
  "Металлический штакетник — один из вариантов.",
  "Сравните внешний вид и конфигурацию."
 ],
 "PB020":[
  "Кажется, снегозадержатель простой деталью?",
  "Но кровля у всех разная.",
  "Тип покрытия, уклон и нагрузка имеют значение.",
  "Систему устанавливают по расчёту.",
  "Сначала проверьте параметры крыши."
 ],
}

def make_voice_plan(problem_id: str, frames: list[dict]):
    lines=SPEECH.get(str(problem_id))
    if not lines or len(lines)!=len(frames):
        return {"available":False,"status":"requires_individual_script",
                "reason":"Нет индивидуального текста озвучки для этой проблемной ситуации"}
    result=[];all_lines=[]
    for frame,phrase in zip(frames,lines):
        seconds=float(frame["end"])-float(frame["start"])
        line=phrase.strip()
        if line:all_lines.append(line)
        # 12 characters per second is a deliberately conservative script-level heuristic,
        # not a claim about a particular TTS voice.
        length_ok=len(line)<=max(16,int(seconds*12)) if line else True
        result.append({
            "frame":frame["number"],
            "start":frame["start"],"end":frame["end"],
            "text":line,
            "delivery":"спокойно и понятно; без синхронизации рта, если нет готовой озвучки",
            "speech_state":"draft_text" if line else "intentional_silence",
            "timing_fit":"estimated_fit" if length_ok else "requires_shortening_or_retiming",
            "sfx":frame.get("sound",""),
        })
    return {
        "available":True,
        "status":"editorial_draft_needs_readthrough",
        "full_text":" ".join(all_lines),
        "lines":result,
        "has_timing_conflicts":any(x["timing_fit"]=="requires_shortening_or_retiming" for x in result),
        "note":"Текст написан под конкретную ситуацию. До записи требуется проверка произношения и длины TTS."
    }
