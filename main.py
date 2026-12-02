import math, random, os, subprocess
from PIL import Image, ImageDraw, ImageFont
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials

# --- SETUP YOUTUBE ---
creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
    token_uri="https://oauth2.googleapis.com/token",
    client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"])
youtube = build("youtube", "v3", credentials=creds)

# --- 1. AI ANALISIS VIDEO LO YANG RAME ---
print("AI lagi ngintip video lo...")
# Ambil 10 video terakhir
res = youtube.search().list(part="snippet", forMine=True, type="video", maxResults=10, order="date").execute()
video_ids = [i["id"]["videoId"] for i in res.get("items", [])]

terame_judul = "Stickman kepleset"
max_view = 0
if video_ids:
    stats = youtube.videos().list(part="snippet,statistics", id=",".join(video_ids)).execute()
    for v in stats.get("items", []):
        views = int(v["statistics"].get("viewCount", 0))
        print(f"Video: {v['snippet']['title']} - {views} views")
        if views > max_view:
            max_view = views
            terame_judul = v["snippet"]["title"]

print(f"PALING RAME: {terame_judul} ({max_view} views)")

# --- 2. AI BIKIN IDE BARU DARI YANG RAME ---
# Kalau yang rame ada kata "kepleset", besok bikin yang mirip tapi baru
if "kepleset" in terame_judul.lower() or "jatuh" in terame_judul.lower():
    tema = ["kepleset kulit pisang", "kepleset di tangga", "kepleset sabun", "kepleset es batu"]
elif "gelut" in terame_judul.lower() or "pintu" in terame_judul.lower():
    tema = ["gelut sama pintu", "gelut sama kursi", "gelut sama kipas angin", "gelut sama kulkas"]
elif "parkour" in terame_judul.lower():
    tema = ["parkour gagal di atap", "parkour gagal di pagar", "parkour gagal di meja"]
else:
    tema = ["kepleset kulit pisang", "gelut sama pintu", "dikejar bola raksasa", "parkour gagal total"]

judul_baru = f"Stickman {random.choice(tema)} Part {random.randint(2,99)}"
print(f"IDE BARU DARI AI: {judul_baru}")

# --- 3. AI BIKIN VIDEO STICKMAN ---
W, H = 1080, 1920
FPS, DURASI = 30, 15
os.makedirs("frames", exist_ok=True)
for i in range(FPS*DURASI):
    img = Image.new("RGB", (W,H), "white")
    d = ImageDraw.Draw(img)
    t = i / FPS
    d.line([(0,1500),(W,1500)], fill="black", width=5)
    x = 200 + i*4
    if x > W: x = W-200
    y = 1300 if t>=6 else 1100 + math.sin(t*8)*20
    cx, cy = x, y
    d.ellipse([cx-40, cy-120, cx+40, cy-40], outline="black", width=6)
    d.line([(cx, cy-40),(cx, cy+80)], fill="black", width=6)
    d.line([(cx, cy),(cx-60, cy+60)], fill="black", width=6)
    d.line([(cx, cy),(cx+60, cy+60)], fill="black", width=6)
    d.line([(cx, cy+80),(cx-50, cy+180)], fill="black", width=6)
    d.line([(cx, cy+80),(cx+50, cy+180)], fill="black", width=6)
    if t < 6:
        d.ellipse([600,1450,700,1500], fill="yellow", outline="black")
    try: font = ImageFont.truetype("DejaVuSans-Bold.ttf", 45)
    except: font = ImageFont.load_default()
    d.text((50,100), judul_baru, fill="black", font=font)
    img.save(f"frames/f{i:04d}.png")

subprocess.run(["ffmpeg","-y","-framerate","30","-i","frames/f%04d.png","-c:v","libx264","-pix_fmt","yuv420p","shorts.mp4"], check=True)

# --- 4. AUTO UPLOAD ---
req = youtube.videos().insert(part="snippet,status",
    body={"snippet":{"title": judul_baru+" #shorts #stickman #funny","description": f"Terinspirasi dari video rame: {terame_judul}","categoryId":"23"},
    "status":{"privacyStatus":"public","madeForKids":False}},
    media_body=MediaFileUpload("shorts.mp4"))
print(req.execute())
print("BERES! AI UDAH ANALISIS + BIKIN + UPLOAD!")
