"""STROYKIT video review: selected JPEG frames, optional audio transcription, K01-K20.
Video bytes are processed transiently; no raw media or credentials are stored.
Sampling cannot prove whole-video continuity, audio quality or technical compliance.
"""
import base64, binascii, json, os, re, uuid, urllib.request, urllib.error
from content_standard import RUBRIC, inspect_project

MAX_FRAMES=8
MAX_IMAGE_BYTES=380_000
MAX_VIDEO_BYTES=18_000_000
API="https://api.openai.com/v1"

def capabilities():
    return {"configured":bool(os.environ.get("OPENAI_API_KEY")),
            "max_frames":MAX_FRAMES,"max_mp4_audio_bytes":MAX_VIDEO_BYTES,
            "consent_required":True,"provider":"OpenAI API",
            "note":"Вызов платный. Оригинальный MP4 не хранится на сервере."}

def _request(url, body, content_type, key):
    req=urllib.request.Request(url,data=body,headers={
        "Authorization":"Bearer "+key,"Content-Type":content_type},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=155) as response:
            return json.loads(response.read(5_000_000).decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code==401:raise ValueError("Ключ API не принят") from None
        if error.code==429:raise ValueError("Достигнут лимит вызовов или бюджета API") from None
        raise RuntimeError("Внешний сервис вернул ошибку "+str(error.code)) from None

def _frames(payload):
    rows=payload.get("frames")
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_FRAMES:
        raise ValueError("Нужно от одного до восьми кадров")
    result=[];prev=-1
    for row in rows:
        if not isinstance(row,dict):raise ValueError("Неверный формат кадра")
        t=row.get("time");v=row.get("jpeg")
        if not isinstance(t,(int,float)) or not 0<=t<=180 or t<prev:
            raise ValueError("Неверные или несортированные таймкоды")
        prev=t
        if not isinstance(v,str) or len(v)>510_000 or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}",v):
            raise ValueError("Кадр должен быть Base64 JPEG до 380 КБ")
        try:b=base64.b64decode(v,validate=True)
        except (ValueError,binascii.Error):raise ValueError("Повреждён JPEG") from None
        if len(b)>MAX_IMAGE_BYTES or len(b)<100 or not b.startswith(b"\xff\xd8"):
            raise ValueError("Не JPEG или слишком большой кадр")
        result.append({"time":round(float(t),2),"jpeg":v})
    return result

def _mp4(payload):
    if not payload.get("include_audio"):return None
    v=payload.get("video_base64")
    if not isinstance(v,str) or len(v)>24_000_100:
        raise ValueError("Распознавание речи доступно для MP4 до 18 МБ")
    try:b=base64.b64decode(v,validate=True)
    except (ValueError,binascii.Error):raise ValueError("Повреждённый MP4") from None
    if len(b)<500 or len(b)>MAX_VIDEO_BYTES or b"ftyp" not in b[:32]:
        raise ValueError("Не MP4 или превышен лимит 18 МБ")
    return b

def _transcribe(mp4,key):
    boundary="----stroykit"+uuid.uuid4().hex;sep=b"--"+boundary.encode("ascii")
    body=(sep+b"\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\ngpt-4o-mini-transcribe\r\n"+
      sep+b"\r\nContent-Disposition: form-data; name=\"file\"; filename=\"original.mp4\"\r\n"+
      b"Content-Type: video/mp4\r\n\r\n"+mp4+b"\r\n"+sep+b"--\r\n")
    return str(_request(API+"/audio/transcriptions",body,"multipart/form-data; boundary="+boundary,key).get("text") or "")[:12_000]

def _output_text(result):
    chunks=[c.get("text","") for item in result.get("output",[]) for c in item.get("content",[])
            if c.get("type")=="output_text"]
    raw="\n".join(chunks).strip()
    if not raw:raise RuntimeError("Модель не вернула текст отчёта")
    if raw.startswith(chr(96)*3):
        raw=raw.strip(chr(96)+" \n")
        if raw.lower().startswith("json"):raw=raw[4:].strip()
    return raw

def _vision(frames,project,transcript,key):
    idea=project.get("idea") or {};pre=project.get("preproduction") or {}
    ctx={"idea":{k:str(idea.get(k,""))[:800] for k in ("problem","universal_interest","source_note","product_id")},
         "preproduction":{k:str(pre.get(k,""))[:1700] for k in
            ("hook","scenario","visual_plan","technical_proof","product_integration","audio_plan")}}
    rubric=[{"id":cid,"criterion":row["name"],"requirement":row["requirement"]} for cid,row in RUBRIC.items()]
    prompt=("Ты — строгий технический видеоредактор СТРОЙКИТ. Перед тобой лишь отдельные кадры MP4 "
       "с таймкодами и (возможно) текст распознанной речи. НЕ утверждай, что видел движение между кадрами "
       "или слышал музыку. Используй 20 критериев K01–K20. Отвечай только JSON объектом "
       "{criteria:[{id,status,evidence,fix}],summary,limitations}. "
       "Статус pass или fail ставь ТОЛЬКО если на изображении с конкретным таймкодом или в тексте "
       "есть прямое свидетельство. Иначе not_checked. У каждого pass/fail evidence должен быть "
       "конкретный проверяемый факт с таймкодом, не меньше 16 символов. "
       "Не отмечай pass для K14 (целостность всего видео), K15 (техническая достоверность), "
       "K16 (монтажный темп), K17 (всё аудио) при разрежённых стоп-кадрах. "
       "Если видна конкретная ошибка K14/K15 — можешь поставить fail. "
       "Речь в транскрипте не доказывает корректное сведение звука. "
       "Не выдумывай скрытые крепления, расчёты, свойства товаров, кадры, слова и эффект для аудитории. "
       "Исправления конкретные, без неподтверждённых обещаний. "
       "Список: "+json.dumps(rubric,ensure_ascii=False)+
       "\nПроект: "+json.dumps(ctx,ensure_ascii=False)+
       "\nТранскрипт: "+(transcript or "Не получен")[:10_000])
    contents=[{"type":"input_text","text":prompt}]
    for frame in frames:
        contents.append({"type":"input_text","text":"Кадр MP4, таймкод "+str(frame["time"])+" сек."})
        contents.append({"type":"input_image","image_url":"data:image/jpeg;base64,"+frame["jpeg"],"detail":"low"})
    model=os.environ.get("STROYKIT_VISION_MODEL","gpt-4.1-mini")
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,64}",model):raise ValueError("Неверная конфигурация модели")
    data={"model":model,"store":False,"max_output_tokens":4000,
          "input":[{"role":"user","content":contents}]}
    response=_request(API+"/responses",json.dumps(data,ensure_ascii=False).encode("utf-8"),
                      "application/json",key)
    try:out=json.loads(_output_text(response))
    except (ValueError,TypeError):raise RuntimeError("Анализатор вернул невалидный JSON") from None
    if not isinstance(out,dict) or not isinstance(out.get("criteria"),list):
        raise RuntimeError("Некорректная структура результатов")
    return out

def analyze(payload,project=None):
    if payload.get("approved_paid_analysis") is not True:
        raise ValueError("Требуется подтверждение платного анализа")
    key=os.environ.get("OPENAI_API_KEY","").strip()
    if not key:raise RuntimeError("OPENAI_API_KEY не настроен в Render")
    frames=_frames(payload);mp4=_mp4(payload)
    project=project if isinstance(project,dict) else {}
    transcript=None; audio_status="not_provided"
    if mp4:
        try:
            transcript=_transcribe(mp4,key);audio_status="transcribed"
        except Exception:
            audio_status="transcription_unavailable"
    parsed=_vision(frames,project,transcript,key)
    observations={}
    for c in parsed.get("criteria",[]):
        if not isinstance(c,dict):continue
        cid=c.get("id")
        if cid not in RUBRIC or cid in observations:continue
        status=c.get("status")
        if status not in ("pass","fail"):continue
        evidence=str(c.get("evidence") or "")[:1200]
        if len(evidence)<16:continue
        # Samples and transcript cannot certify complete motion or audio.
        if status=="pass" and cid in ("K14","K15","K16","K17"):continue
        # Claims of real buyer evidence require independently verified sources, not sampled video.
        if cid=="K01" and status=="pass":continue
        # Spoken words alone do not prove sound design or synchronization.
        if cid=="K17" and status=="fail" and not mp4:continue
        observations[cid]={"status":status,"evidence":evidence}
    virtual={**project}
    production=dict(virtual.get("production") or {})
    production.setdefault("silent_video_url","uploaded-for-transient-review")
    if mp4:production.setdefault("final_video_url","uploaded-for-transient-review")
    virtual["production"]=production
    qa=inspect_project(virtual,observations=observations,video_inspected=True,external_video=True)
    return {
        "rubric":"v0.3","frames_analyzed":[f["time"] for f in frames],
        "audio_status":audio_status,"transcript":transcript,
        "summary":str(parsed.get("summary") or "")[:1800],
        "limitations":str(parsed.get("limitations") or "")[:1800],
        "qa":qa,
        "next_fixes":[{"id":c["id"],"fix":c["fix"],"evidence":c["evidence"],"critical":c["critical"]}
                      for c in qa["criteria"] if c["status"]=="fail"],
        "release_ready":False,
        "note":"Кадры — выборка, аудио распознано только по речи. Полный QA требует просмотра исходного MP4."
    }
