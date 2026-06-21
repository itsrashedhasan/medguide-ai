
import os
import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from pydantic import BaseModel
from gtts import gTTS
from sqlalchemy.ext.asyncio import AsyncSession

from .auth import get_current_user
from .db import get_db, VoiceRec, Chat
from .models.biobert import answer_question

enable_whisper = os.getenv("ENABLE_WHISPER", "true").lower() == "true"
if enable_whisper:
    try:
        import whisper
        _whisper_model = whisper.load_model("base")
    except Exception:
        _whisper_model = None
else:
    _whisper_model = None

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

router = APIRouter(prefix="/api", tags=["voice"])

class TTSIn(BaseModel):
    text: str

@router.post("/chat/voice")
async def chat_voice(file: UploadFile = File(...), payload=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ext = os.path.splitext(file.filename)[1].lower() or ".webm"
    if ext not in [".wav", ".mp3", ".m4a", ".webm", ".ogg"]:
        raise HTTPException(400, detail="Unsupported audio type")

    fname = f"aud_{uuid.uuid4().hex}{ext}"
    fpath = os.path.join(UPLOAD_DIR, fname)
    with open(fpath, "wb") as f:
        f.write(await file.read())

    if _whisper_model is not None:
        try:
            result = _whisper_model.transcribe(fpath, fp16=False)
            transcript = result.get("text", "").strip()
        except Exception:
            transcript = "Transcription unavailable."
    else:
        transcript = "Transcription unavailable (Whisper disabled or not installed)."

    if transcript:
        answer = answer_question(transcript)
    else:
        answer = (
            "I couldn't understand the audio. Try again with clearer recording."
            "\n\nThis is not medical advice. If symptoms are severe, see a clinician."
        )

    vrec = VoiceRec(
        user_id=int(payload["sub"]),
        transcript=transcript,
        audio_path=f"/static/uploads/{fname}",
    )
    db.add(vrec)
    crec = Chat(
        user_id=int(payload["sub"]),
        question=transcript,
        answer=answer
    )
    db.add(crec)
    await db.commit()

    return {"transcript": transcript, "answer": answer}

@router.post("/tts")
async def tts(body: TTSIn, payload=Depends(get_current_user)):
    text = (body.text or "").strip()
    if not text:
        raise HTTPException(400, detail="Text is empty")

    outname = f"tts_{uuid.uuid4().hex}.mp3"
    outpath = os.path.join(UPLOAD_DIR, outname)
    try:
        gTTS(text).save(outpath)
    except Exception as e:
        raise HTTPException(500, detail=f"TTS failed: {e}")
    return {"audio_url": f"/static/uploads/{outname}"}
