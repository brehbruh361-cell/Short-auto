import os
import re
import json
import time
import base64
import random
import asyncio
import subprocess
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(".")
VIDEO_FILE = ROOT / "shorts_raw.mp4"
FINAL_FILE = ROOT / "shorts.mp4"
AUDIO_FILE = ROOT / "voice.mp3"
SRT_FILE = ROOT / "captions.srt"
THUMB_FILE = ROOT / "thumbnail.jpg"

STATE_FILE = ROOT / "provider_state.json"

def load_provider_index():
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return max(0, int(state.get("next_index", 0)))
    except Exception:
        return 0

def save_provider_index(next_index):
    STATE_FILE.write_text(
        json.dumps({"next_index": int(next_index)}, indent=2),
        encoding="utf-8"
    )

TOPICS = [
    ("Sejarah teknologi", "Bagaimana mesin jahit mengubah kehidupan manusia"),
    ("Misteri sejarah", "Mekanisme Antikythera, komputer kuno dari Yunani"),
    ("Sains sehari-hari", "Kenapa pesawat besar bisa tetap terbang"),
    ("Teknologi", "Bagaimana layar sentuh mengenali jari kita"),
    ("Sejarah", "Penemuan tak sengaja yang mengubah dunia"),
    ("Alam", "Bagaimana gurita bisa mengubah warna tubuhnya"),
    ("Rekayasa", "Bagaimana jembatan gantung menahan beban besar"),
    ("Antariksa", "Apa yang terjadi jika manusia jatuh ke Jupiter"),
    ("Tubuh manusia", "Bagaimana otak membentuk sebuah ingatan"),
    ("Benda sehari-hari", "Cara kerja kulkas dari dalam"),
]

def log(message):
    print(f"[SHORTS-AUTO] {message}", flush=True)

def extract_json(text):
    text = text.strip()
    text = re.sub(r"^\x60\x60\x60(?:json)?", "", text, flags=re.I).strip()
    text = re.sub(r"\x60\x60\x60$", "", text).strip()
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        return json.loads(text[start:end + 1])
    raise ValueError("AI tidak mengembalikan JSON yang valid")

def make_content(excluded_topics=None):
    excluded_topics = excluded_topics or set()
    choices = [item for item in TOPICS if item[1] not in excluded_topics] or TOPICS
    topic_type, topic = random.choice(choices)
    fallback = {
        "title": topic[:85],
        "description": f"Fakta menarik tentang {topic.lower()}. #shorts #edukasi",
        "narration": f"Pernah kepikiran {topic.lower()}? Ini penjelasan singkat yang mungkin belum kamu tahu. Yuk lihat bagaimana hal ini bekerja dan kenapa bisa terjadi.",
        "video_prompt": f"Create a vertical 9:16 cinematic educational documentary video about {topic}. Show realistic visual demonstrations, connected shots, smooth camera movement, accurate physical details, dramatic natural lighting. No text, no subtitles, no logos, no watermark.",
    }
    api_key = os.getenv("AGNES_API_KEY")
    if not api_key:
        log("AGNES_API_KEY belum dipasang; memakai ide cadangan.")
        return fallback

    log("Membuat ide, naskah, judul, dan prompt dengan Agnes AI...")
    try:
        response = requests.post(
            "https://apihub.agnes-ai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "agnes-3.0-flash",
                "messages": [
                    {"role": "system", "content": "You are a professional YouTube Shorts educational producer. Return ONLY valid JSON with keys title, description, narration, video_prompt. Indonesian language. Title max 85 characters. Narration 20-30 Indonesian words, engaging hook first, factual and easy to understand. video_prompt must be detailed English prompt for a vertical 9:16 cinematic educational video, visually coherent, no text, no subtitles, no logos, no watermark. Pick a fresh topic from science, history, technology, engineering, nature, mysteries or everyday objects. Avoid repeating obvious topics."},
                    {"role": "user", "content": f"Create one original short video idea in category {topic_type}; inspiration topic: {topic}. Make it visually interesting and explain one clear thing."}
                ],
                "temperature": 0.9,
                "max_tokens": 700
            },
            timeout=90
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        data = extract_json(content)
        for field in ("title", "description", "narration", "video_prompt"):
            if not data.get(field):
                raise ValueError(f"Field AI kosong: {field}")
        data["title"] = str(data["title"])[:95]
        data["description"] = str(data["description"])[:4500]
        data["narration"] = str(data["narration"])
        data["video_prompt"] = str(data["video_prompt"])
        return data
    except Exception as exc:
        log(f"Agnes text gagal; lanjut memakai ide cadangan: {exc}")
        return fallback

def poll_agnes(video_id, api_key, model):
    url = "https://apihub.agnes-ai.com/agnesapi"
    for _ in range(80):
        time.sleep(15)
        response = requests.get(url, headers={"Authorization": f"Bearer {api_key}"},
                                params={"video_id": video_id, "model_name": model},
                                timeout=60)
        response.raise_for_status()
        data = response.json()
        status = str(data.get("status", "")).lower()
        log(f"Agnes status: {status or 'menunggu'}")
        if status in ("completed", "succeeded", "success", "done"):
            output = data.get("url") or data.get("video_url") or data.get("output", {}).get("url")
            if not output:
                output = data.get("remixed_from_video_id")
            if not output:
                raise RuntimeError(f"Agnes selesai tetapi URL video tidak ditemukan: {data}")
            return output
        if status in ("failed", "error", "cancelled", "canceled"):
            raise RuntimeError(f"Agnes gagal: {data.get('error')}")
    raise TimeoutError("Agnes belum selesai dalam 20 menit; lanjut ke generator cadangan")

def generate_agnes(prompt):
    key = os.getenv("AGNES_API_KEY")
    if not key:
        raise RuntimeError("AGNES_API_KEY belum dipasang")
    model = (os.getenv("AGNES_VIDEO_MODEL") or "").strip() or "agnes-video-2.5-flash"
    log(f"Mencoba generator video Agnes AI: {model}...")
    response = requests.post(
        "https://apihub.agnes-ai.com/v1/videos",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "prompt": prompt,
            "mode": "text",
            "seconds": "12",
            "size": "720P",
            "aspect_ratio": "9:16",
            "n": 1
        },
        timeout=120
    )
    if not response.ok:
        raise RuntimeError(f"Agnes HTTP {response.status_code}: {response.text[:1200]}")
    data = response.json()
    video_id = data.get("video_id") or data.get("id") or data.get("task_id")
    if not video_id:
        raise RuntimeError(f"Respons Agnes tidak berisi video_id: {data}")
    return poll_agnes(video_id, key, model)

def generate_replicate(prompt):
    token = os.getenv("REPLICATE_API_TOKEN")
    if not token:
        raise RuntimeError("REPLICATE_API_TOKEN belum dipasang")
    log("Mencoba Replicate minimax/video-01 (jatah free trial jika masih tersedia)...")
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Prefer": "wait=60"
    }
    response = requests.post(
        "https://api.replicate.com/v1/models/minimax/video-01/predictions",
        headers=headers,
        json={"input": {"prompt": prompt}},
        timeout=120
    )
    if not response.ok:
        raise RuntimeError(f"Replicate HTTP {response.status_code}: {response.text[:900]}")
    task = response.json()
    task_id = task.get("id")
    if not task_id:
        raise RuntimeError(f"Replicate tidak mengembalikan prediction ID: {task}")
    for _ in range(180):
        status = str(task.get("status", "")).lower()
        if status == "succeeded":
            output = task.get("output")
            if isinstance(output, list):
                output = next((item for item in output if isinstance(item, str) and item.startswith("http")), None)
            elif isinstance(output, dict):
                output = output.get("url") or output.get("video")
            if not isinstance(output, str) or not output.startswith("http"):
                raise RuntimeError(f"Replicate selesai tetapi URL output tidak ditemukan: {output}")
            return output
        if status in ("failed", "canceled"):
            raise RuntimeError(f"Replicate gagal: {task.get('error')}")
        time.sleep(10)
        poll = requests.get(
            f"https://api.replicate.com/v1/predictions/{task_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=60
        )
        poll.raise_for_status()
        task = poll.json()
    raise TimeoutError("Replicate belum selesai setelah 30 menit")


def make_first_frame(prompt):
    image = Image.new("RGB", (720, 1280), (12, 18, 35))
    draw = ImageDraw.Draw(image)
    draw.ellipse((80, 220, 640, 780), fill=(27, 70, 105), outline=(80, 190, 220), width=8)
    draw.ellipse((190, 330, 530, 670), fill=(19, 42, 72), outline=(145, 100, 220), width=7)
    draw.arc((120, 280, 600, 850), 15, 300, fill=(255, 190, 90), width=10)
    draw.rectangle((0, 1040, 720, 1280), fill=(7, 13, 25))
    path = ROOT / "first_frame.png"
    image.save(path)
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")

def generate_bigmodel(prompt, model):
    key = os.getenv("BIGMODEL_API_KEY")
    max_cost = float(os.getenv("BIGMODEL_MAX_COST_USD", "0") or "0")
    if not key or max_cost <= 0:
        raise RuntimeError("BigModel belum diaktifkan: perlu BIGMODEL_API_KEY dan BIGMODEL_MAX_COST_USD di atas 0")
    log("Mengecek estimasi biaya BigModel sebelum membuat video...")
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    body = {
        "model": model,
        "prompt": prompt,
        "image": make_first_frame(prompt),
        "seconds": 10,
        "resolution": "480p",
        "aspect_ratio": "9:16"
    }
    quote_response = requests.post("https://bigmodel.io/v1/videos", headers=headers,
                                   json={**body, "dry_run": True}, timeout=120)
    quote_response.raise_for_status()
    quote = quote_response.json()
    estimate = float(quote.get("estimated_cost_usd", 999999))
    log(f"Estimasi BigModel: USD {estimate:.4f}; batas yang diizinkan: USD {max_cost:.4f}")
    if estimate > max_cost:
        raise RuntimeError("Estimasi BigModel melebihi BIGMODEL_MAX_COST_USD; dilewati agar tidak membebani saldo.")
    task_response = requests.post(
        "https://bigmodel.io/v1/videos",
        headers={**headers, "Idempotency-Key": f"shorts-{int(time.time())}"},
        json=body, timeout=120
    )
    task_response.raise_for_status()
    task = task_response.json()
    task_id = task.get("id")
    if not task_id:
        raise RuntimeError(f"BigModel tidak mengembalikan ID task: {task}")
    for _ in range(180):
        status_response = requests.get(f"https://bigmodel.io/v1/videos/{task_id}",
                                       headers=headers, timeout=60)
        status_response.raise_for_status()
        task = status_response.json()
        status = str(task.get("status", "")).lower()
        log(f"BigModel status: {status}")
        if status == "succeeded":
            url = task.get("output", {}).get("url")
            if not url:
                raise RuntimeError("BigModel selesai tetapi URL output kosong")
            return url
        if status in ("failed", "canceled", "cancelled"):
            raise RuntimeError(f"BigModel gagal: {task.get('error')}")
        time.sleep(10)
    raise TimeoutError("BigModel melewati batas waktu tunggu 30 menit")

def download_video(url):
    response = requests.get(url, timeout=180, stream=True)
    response.raise_for_status()
    with open(VIDEO_FILE, "wb") as output:
        for chunk in response.iter_content(1024 * 1024):
            if chunk:
                output.write(chunk)
    if VIDEO_FILE.stat().st_size < 10000:
        raise RuntimeError("File video hasil generator terlalu kecil atau tidak valid")

def generate_free_motion_video(prompt):
    """Free local fallback: create an animated educational motion-graphic video without a paid video API."""
    log("Beralih ke generator motion-graphic gratis (tanpa API video)...")
    from PIL import Image, ImageDraw, ImageFont
    import textwrap

    w, h = 720, 1280
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    try:
        title_font = ImageFont.truetype(font_path, 48)
        small_font = ImageFont.truetype(font_path, 28)
    except Exception:
        title_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    clean = re.sub(r"[^A-Za-z0-9À-ÿ ,:?-]", " ", prompt)
    words = [x for x in re.split(r"[,.;:]", clean) if len(x.strip()) > 8]
    topic = (words[0].strip() if words else "Fakta menarik hari ini")[:58]
    cards = [
        ("TAHUKAH KAMU?", topic),
        ("BAGAIMANA CARANYA?", "Semuanya dimulai dari prinsip sederhana"),
        ("INI YANG TERJADI", "Bagian-bagian bekerja saling terhubung"),
        ("KESIMPULAN", "Hal sederhana bisa mengubah dunia"),
    ]
    frames_dir = ROOT / "motion_frames"
    frames_dir.mkdir(exist_ok=True)
    for i, (heading, body) in enumerate(cards):
        img = Image.new("RGB", (w, h), (8 + i*3, 15 + i*4, 34 + i*5))
        d = ImageDraw.Draw(img)
        for y in range(0, h, 8):
            shade = int(18 + 24*y/h)
            d.line((0, y, w, y), fill=(8, shade, min(90, shade*2)), width=8)
        d.ellipse((70, 230, 650, 810), outline=(45, 180, 220), width=8)
        d.ellipse((160, 320, 560, 720), outline=(130, 90, 220), width=6)
        d.arc((100, 260, 620, 790), 15, 300, fill=(255, 190, 90), width=9)
        d.rounded_rectangle((42, 890, 678, 1190), radius=30, fill=(5, 12, 27), outline=(55, 120, 170), width=3)
        d.text((55, 110), heading, font=small_font, fill=(90, 220, 245))
        lines = textwrap.wrap(body, width=23)
        y = 955
        for line in lines[:4]:
            d.text((70, y), line, font=title_font, fill=(245, 248, 255), stroke_width=1)
            y += 65
        img.save(frames_dir / f"card_{i:02d}.png")
    concat = ROOT / "motion_concat.txt"
    concat.write_text("".join(f"file '{(frames_dir / f'card_{i:02d}.png').resolve()}'\nduration 3\n" for i in range(4)) +
                      f"file '{(frames_dir / 'card_03.png').resolve()}'\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
                    "-r", "30", "-c:v", "libx264", "-preset", "ultrafast", "-t", "12",
                    str(VIDEO_FILE)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not VIDEO_FILE.exists() or VIDEO_FILE.stat().st_size < 10000:
        raise RuntimeError("Generator motion-graphic gratis gagal membuat video")
    return "Free Motion Graphics"

def generate_video(prompt):
    providers = []
    if os.getenv("AGNES_API_KEY"):
        providers.append(("Agnes AI", lambda: generate_agnes(prompt)))
    if os.getenv("REPLICATE_API_TOKEN"):
        providers.append(("Replicate MiniMax Video-01", lambda: generate_replicate(prompt)))
    if os.getenv("BIGMODEL_API_KEY") and float(os.getenv("BIGMODEL_MAX_COST_USD", "0") or "0") > 0:
        model_list = os.getenv("BIGMODEL_VIDEO_MODELS", os.getenv("BIGMODEL_VIDEO_MODEL", "seedance-2.0-fast"))
        for model_name in [m.strip() for m in model_list.split(",") if m.strip()]:
            providers.append((f"BigModel/{model_name}", lambda model_name=model_name: generate_bigmodel(prompt, model_name)))
    start_index = load_provider_index() % max(1, len(providers))
    ordered = providers[start_index:] + providers[:start_index]
    errors = []
    for offset, (name, generator) in enumerate(ordered):
        try:
            log(f"Mencoba generator: {name}")
            url = generator()
            download_video(url)
            next_index = (start_index + offset + 1) % max(1, len(providers))
            save_provider_index(next_index)
            log(f"Video berhasil dibuat oleh {name}.")
            return name
        except Exception as exc:
            message = str(exc)
            log(f"{name} gagal/dilewati: {message[:500]}")
            errors.append(f"{name}: {message[:300]}")

    # Always retain an automatic no-API fallback when hosted video services are unavailable.
    provider = generate_free_motion_video(prompt)
    log("Generator gratis lokal berhasil dipakai sebagai cadangan.")
    return provider

def make_voice_and_subtitles(narration):
    try:
        import edge_tts
        voice = os.getenv("TTS_VOICE", "id-ID-ArdiNeural")
        async def create_voice():
            communicate = edge_tts.Communicate(narration, voice, rate="+4%")
            await communicate.save(str(AUDIO_FILE))
        asyncio.run(create_voice())
        sentences = re.split(r"(?<=[.!?])\s+", narration.strip())
        sentences = [s for s in sentences if s]
        duration = 10.0
        try:
            probe = subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(VIDEO_FILE)
            ], text=True)
            duration = max(1.0, float(probe.strip()))
        except Exception:
            pass
        block = duration / max(1, len(sentences))
        def stamp(value):
            ms = int(value * 1000)
            h, ms = divmod(ms, 3600000)
            m, ms = divmod(ms, 60000)
            s, ms = divmod(ms, 1000)
            return f"{h:02}:{m:02}:{s:02},{ms:03}"
        with open(SRT_FILE, "w", encoding="utf-8") as f:
            for i, sentence in enumerate(sentences):
                f.write(f"{i+1}\n{stamp(i*block)} --> {stamp(min(duration, (i+1)*block))}\n{sentence}\n\n")
        return True
    except Exception as exc:
        log(f"TTS/subtitle dilewati karena error: {exc}")
        return False

def assemble_video(has_voice):
    filters = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    if SRT_FILE.exists():
        filters += ",subtitles=captions.srt:force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=120'"
    command = ["ffmpeg", "-y", "-i", str(VIDEO_FILE)]
    if has_voice and AUDIO_FILE.exists():
        command += ["-i", str(AUDIO_FILE), "-map", "0:v:0", "-map", "1:a:0", "-shortest"]
    else:
        command += ["-map", "0:v:0", "-an"]
    command += ["-vf", filters, "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(FINAL_FILE)]
    subprocess.run(command, check=True)
    subprocess.run(["ffmpeg", "-y", "-ss", "1", "-i", str(FINAL_FILE),
                    "-frames:v", "1", "-q:v", "2", str(THUMB_FILE)], check=True)

def safe_filename(value):
    value = re.sub(r"[^A-Za-z0-9À-ÿ_-]+", "_", str(value)).strip("_")
    return (value[:70] or "short")


def main():
    if not os.getenv("AGNES_API_KEY") and not os.getenv("BIGMODEL_API_KEY") and not os.getenv("REPLICATE_API_TOKEN"):
        raise RuntimeError("Belum ada generator video aktif. Tambahkan AGNES_API_KEY atau BIGMODEL_API_KEY di GitHub Secrets.")

    try:
        batch_size = int(os.getenv("BATCH_SIZE", "5"))
    except ValueError:
        batch_size = 5
    batch_size = max(1, min(5, batch_size))

    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    batch_dir = ROOT / "batch_output" / f"shorts_{stamp}"
    batch_dir.mkdir(parents=True, exist_ok=True)
    used_topics = set()
    completed = []
    failed = []

    log(f"MODE BATCH: target {batch_size} video. Upload YouTube otomatis DIMATIKAN.")
    for index in range(1, batch_size + 1):
        log(f"========== VIDEO {index}/{batch_size} ==========")
        for path in (VIDEO_FILE, FINAL_FILE, AUDIO_FILE, SRT_FILE, THUMB_FILE):
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass
        try:
            content = make_content(used_topics)
            used_topics.add(content.get("title", ""))
            log("IDE: " + content["title"])
            provider = generate_video(content["video_prompt"])
            has_voice = False
            try:
                has_voice = make_voice_and_subtitles(content["narration"])
            except Exception as exc:
                log(f"Audio/subtitle gagal: {exc}")
            assemble_video(has_voice)

            stem = f"{index:02d}_{safe_filename(content['title'])}"
            video_path = batch_dir / f"{stem}.mp4"
            shutil.copy2(FINAL_FILE, video_path)
            if SRT_FILE.exists():
                shutil.copy2(SRT_FILE, batch_dir / f"{stem}.srt")
            if THUMB_FILE.exists():
                shutil.copy2(THUMB_FILE, batch_dir / f"{stem}_thumbnail.jpg")
            metadata = {
                "title": content["title"],
                "description": content["description"],
                "narration": content["narration"],
                "video_provider": provider,
                "video_file": video_path.name,
                "format": "MP4 9:16",
                "youtube_upload": "manual_by_user"
            }
            (batch_dir / f"{stem}.json").write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            completed.append(video_path.name)
            log(f"VIDEO {index} BERHASIL: {video_path}")
        except Exception as exc:
            failed.append({"index": index, "error": str(exc)[:500]})
            log(f"VIDEO {index} GAGAL: {str(exc)[:500]}. Lanjut ke video berikutnya.")

    summary = {
        "requested": batch_size,
        "completed": len(completed),
        "failed": failed,
        "videos": completed,
        "youtube_upload": "disabled"
    }
    (batch_dir / "BATCH_SUMMARY.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    zip_path = batch_dir.parent / f"Shorts_Batch_{stamp}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path in sorted(batch_dir.iterdir()):
            if file_path.is_file():
                archive.write(file_path, arcname=file_path.name)

    log(f"SELESAI: {len(completed)}/{batch_size} video berhasil.")
    log(f"FILE ZIP UNTUK DIUNDUH: {zip_path}")
    if not completed:
        raise RuntimeError("Semua video dalam batch gagal dibuat. Periksa log generator di atas.")

if __name__ == "__main__":
    main()
