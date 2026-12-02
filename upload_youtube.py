import json
import os
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(".")
OUTPUT = ROOT / "batch_output"
STATE = ROOT / "youtube_uploaded.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def required(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"GitHub Secret {name} belum diatur.")
    return value


def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"uploaded": {}}


def main():
    credentials = Credentials(
        token=None,
        refresh_token=required("YOUTUBE_REFRESH_TOKEN"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=required("YOUTUBE_CLIENT_ID"),
        client_secret=required("YOUTUBE_CLIENT_SECRET"),
        scopes=SCOPES,
    )
    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
    state = load_state()
    uploaded = state.setdefault("uploaded", {})

    folders = sorted((p for p in OUTPUT.glob("shorts_*") if p.is_dir()), key=lambda p: p.name)
    if not folders:
        raise RuntimeError("Folder batch_output/shorts_* tidak ditemukan.")

    batch = folders[-1]
    videos = sorted(batch.glob("*.mp4"))
    if not videos:
        raise RuntimeError(f"Tidak ada MP4 di {batch}")

    success = 0
    for video in videos:
        key = f"{batch.name}/{video.name}"
        if key in uploaded:
            print(f"[YOUTUBE] Lewati video yang sudah pernah diunggah: {video.name}")
            continue

        meta_path = video.with_suffix(".json")
        metadata = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        title = str(metadata.get("title") or video.stem)[:100]
        description = str(metadata.get("description") or "Video Shorts edukasi Indonesia.")[:5000]
        body = {
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": "27",
                "tags": ["shorts", "edukasi", "fakta", "Indonesia"],
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False,
            },
        }
        print(f"[YOUTUBE] Mengunggah sebagai PUBLIK: {title}")
        media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                print(f"[YOUTUBE] Progres {video.name}: {int(status.progress() * 100)}%")
        video_id = response["id"]
        uploaded[key] = {
            "video_id": video_id,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "title": title,
        }
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        success += 1
        print(f"[YOUTUBE] BERHASIL: https://www.youtube.com/watch?v={video_id}")

    print(f"[YOUTUBE] Selesai. Video baru diunggah: {success}")


if __name__ == "__main__":
    main()
