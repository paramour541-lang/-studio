"""STROYKIT Content Standard v0.3.

One rubric is shared by script production and video review.
A rule may be PASSED, FAILED, NOT_CHECKED or NOT_APPLICABLE.
Only evidence-backed semantic judgments can pass; an absent video never passes.
No scores predict reach or sales.
"""
from __future__ import annotations

from typing import Any
import re

CRITERIA = (
    ("K01","Достоверность проблемы","Фитцпатрик","Основание ситуации имеет проверяемый источник.","Указать первоисточник и статус подтверждения.",True,"idea"),
    ("K02","Конкретность ситуации","Фитцпатрик","Понятны событие, затруднение и последствия.","Уточнить исходное событие и последствия.",False,"idea"),
    ("K03","Единство идеи","Андерсон","Прослеживается одна главная мысль.","Убрать посторонние темы и сформулировать одну мысль.",False,"preproduction"),
    ("K04","Смысловое открытие","Андерсон","История оставляет новое понимание.","Добавить объяснение механизма или полезный вывод.",False,"preproduction"),
    ("K05","Хук","Хизы","Начало даёт конкретную причину смотреть дальше.","Переписать первые секунды вокруг конкретного конфликта.",False,"preproduction"),
    ("K06","Доступность холодному зрителю","Бергер","Сюжет понятен без знания товара.","Убрать жаргон из начала и показать узнаваемую ситуацию.",False,"preproduction"),
    ("K07","Механизм вовлечения","Бергер","Есть осмысленная интрига, юмор, удивление или иной приём.","Выбрать механизм вовлечения, соответствующий ситуации.",False,"preproduction"),
    ("K08","Механизм распространения","Бергер","Указан содержательный повод сохранить или переслать.","Добавить самостоятельную пользу или повод передать ролик другому.",False,"preproduction"),
    ("K09","Сценарная логика","SCQA","Причины и следствия в сюжете связаны.","Исправить логические разрывы между событиями.",False,"preproduction"),
    ("K10","Управление ожиданием","SCQA","Обещание начала создаёт ожидание раскрытия.","Сформировать вопрос или наблюдение, требующее объяснения.",False,"preproduction"),
    ("K11","Развязка","SCQA","Финал выполняет обещание начала.","Добавить недостающее объяснение или показ результата.",False,"preproduction"),
    ("K12","Якорь запоминания","Хизы","Есть конкретный образ, контраст, действие или фраза.","Добавить один смысловой запоминающийся элемент.",False,"preproduction"),
    ("K13","Визуальная ясность","Рейнольдс","В каждом кадре ясно читается смысловое действие.","Укрупнить главное действие, убрать визуальный шум.",False,"preproduction"),
    ("K14","Непрерывность","Рейнольдс","Персонажи, конструкции и локации сохраняют непрерывность.","Исправить геометрию, внешний вид и соответствие кадров.",True,"production"),
    ("K15","Техническая достоверность","Рейнольдс","Механизм и применение товара корректны.","Перестроить неверный технический узел и проверить по инструкции.",True,"production"),
    ("K16","Монтажный ритм","Хизы","Темп и длина кадров поддерживают сюжет.","Сократить паузы и перераспределить время между сценами.",False,"production"),
    ("K17","Аудиоряд","Рейнольдс","Речь, музыка и эффекты поддерживают действие.","Исправить уровни, паузы и синхронизацию.",False,"production"),
    ("K18","Роль продукта","Андерсон","Товар органично связан с решением.","Показать функцию продукта в цепочке причины и результата.",False,"preproduction"),
    ("K19","Понятность продукта","SCQA","Указаны назначение и применимость товара.","Объяснить пользу и границы применения без обещаний.",True,"preproduction"),
    ("K20","Завершение и идентификация","Рейнольдс","Понятны финал, бренд и допустимое действие.","Доработать финал, бренд-плашку и безопасные зоны.",False,"production"),
)
ALLOWED_STATUSES = frozenset(("pass","fail","not_checked","not_applicable"))
CRITICAL = frozenset(c[0] for c in CRITERIA if c[5])
RUBRIC = {c[0]:dict(id=c[0],name=c[1],concept=c[2],requirement=c[3],
                    fix=c[4],critical=c[5],phase=c[6]) for c in CRITERIA}

def catalog():
    return {"version":"0.3","criteria":list(RUBRIC.values()),
            "policy":"Только проверенные критерии получают прошёл/не прошёл. Отсутствие видео или основания = не проверено. Критические ошибки блокируют выпуск."}

def _str(v: Any) -> str:
    return str(v or "").strip()

def _substantial(v: Any, minimum: int=20) -> bool:
    return len(_str(v)) >= minimum

def inspect_project(project: dict, observations: dict | None = None, video_inspected: bool=False, external_video: bool=False) -> dict:
    """No imagined inspection of MP4.

    Structural presence can be checked automatically. Semantic/video quality is NOT_CHECKED
    until evidence-based observations are supplied from a separate reviewing agent.
    The reviewing agent may pass/fail only with a specific excerpt or timestamp.
    """
    if not isinstance(project,dict):
        raise ValueError("project must be object")
    if observations is None:
        observations={}
    if not isinstance(observations,dict) or set(observations)-set(RUBRIC):
        raise ValueError("Unknown observation code")
    idea=project.get("idea") or {}
    pre=project.get("preproduction") or {}
    prod=project.get("production") or {}
    pub=project.get("publication") or {}
    if not all(isinstance(x,dict) for x in (idea,pre,prod,pub)):
        raise ValueError("Invalid project sections")
    # These are deterministic completeness checks, not judgments of narrative quality.
    prerequisites={
        "K01":(_substantial(idea.get("source_note"),15) and
               any(token in _str(idea.get("source_note")).lower() for token in ("http","источник","матриц","банк проблем"))),
        "K02":_substantial(idea.get("problem"),25),
        "K03":_substantial(idea.get("problem"),25) and _substantial(pre.get("scenario"),60),
        "K04":_substantial(pre.get("scenario"),60) and _substantial(pre.get("technical_proof"),30),
        "K05":_substantial(pre.get("hook"),12),
        "K06":_substantial(idea.get("universal_interest"),20),
        "K07":_substantial(pre.get("scenario"),60),
        "K08":_substantial(idea.get("view_action"),10),
        "K09":_substantial(pre.get("scenario"),60),
        "K10":_substantial(pre.get("hook"),12) and _substantial(pre.get("scenario"),60),
        "K11":_substantial(pre.get("scenario"),60),
        "K12":_substantial(pre.get("visual_plan"),40),
        "K13":_substantial(pre.get("visual_plan"),40),
        "K14":_substantial(pre.get("visual_plan"),40) and bool(prod.get("final_video_url") or prod.get("silent_video_url")),
        "K15":_substantial(pre.get("technical_proof"),30),
        "K16":_substantial(pre.get("timing"),5) and bool(prod.get("final_video_url") or prod.get("silent_video_url")),
        "K17":_substantial(pre.get("audio_plan"),20) and bool(prod.get("final_video_url")),
        "K18":_substantial(pre.get("product_integration"),20),
        "K19":_substantial(pre.get("technical_proof"),30) and _substantial(pre.get("product_integration"),20),
        "K20":_substantial(pre.get("product_integration"),20) and bool(prod.get("final_video_url")),
    }
    output=[]
    for cid,definition in RUBRIC.items():
        obs=observations.get(cid)
        status="not_checked"
        note="Нужна содержательная проверка сценария или видеодоказательство; автопрохождение запрещено."
        evidence=""
        if not prerequisites[cid] and not (external_video and isinstance(obs,dict)):
            if external_video:
                status="not_checked"
                note="Внешнее видео: нет достаточного доказательства по выборочным кадрам."
            elif definition["phase"]=="production" and not video_inspected:
                status="not_checked"
                note="Проверка ждёт готовый MP4 и достоверный анализ кадров или звука."
            else:
                status="fail"
                note="Недостаточно исходных материалов: "+definition["fix"]
        elif isinstance(obs,dict):
            status_value=obs.get("status")
            evidence=_str(obs.get("evidence"))
            if status_value=="not_applicable":
                if cid in CRITICAL:
                    raise ValueError(cid+": критический критерий нельзя отключить")
                if not _substantial(evidence,12):
                    raise ValueError(cid+": обоснуйте неприменимость")
                status="not_applicable";note="Не применимо к этому формату"
            elif status_value in ("pass","fail"):
                # Production observations must come from actual inspection.
                if definition["phase"]=="production" and not video_inspected:
                    status="not_checked";note="Нет подтверждённого просмотра видео или анализа аудио"
                elif len(evidence)<16:
                    status="not_checked";note="Для оценки необходимо конкретное обоснование или таймкод"
                else:
                    status=status_value
                    note="Подтверждено проверкой" if status=="pass" else definition["fix"]
        output.append({**definition,"status":status,"evidence":evidence,"note":note})
    completed=[x for x in output if x["status"] in ("pass","fail")]
    failed=[x for x in output if x["status"]=="fail"]
    pending=[x for x in output if x["status"]=="not_checked"]
    critical_failed=[x["id"] for x in failed if x["critical"]]
    critical_pending=[x["id"] for x in pending if x["critical"]]
    return {"version":"0.3","project_id":project.get("id"),"criteria":output,
        "evaluated":len(completed),"passed":sum(x["status"]=="pass" for x in completed),
        "failed":len(failed),"not_checked":len(pending),
        "not_applicable":sum(x["status"]=="not_applicable" for x in output),
        "critical_failed":critical_failed,"critical_not_checked":critical_pending,
        "release_ready":not failed and not pending,
        "next_fixes":[{"id":x["id"],"fix":x["fix"],"critical":x["critical"]} for x in failed],
        "note":"Проверка структуры не доказывает качества. Без проверенного видео критерии продакшна не проходят автоматически; фактическая эффективность оценивается отдельно."}
