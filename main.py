import urllib.request, urllib.parse, random, os
from PIL import Image, ImageDraw, ImageFont

# 1. GENERATE IDE
stok = ['Coklat + Marshmallow di Microwave 60 Detik', 'Mie Instan di Microwave', 'Popcorn Microwave Meledak']
try:
    url = 'https://text.pollinations.ai/' + urllib.parse.quote('Kasih 1 ide Shorts microwave viral, yang aman, jangan yang berbahaya')
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=30) as r:
        ide = r.read().decode('utf-8')[:300]
except:
    ide = random.choice(stok)
print("IDE:", ide)
open('ide.txt','w').write(ide)

# 2. BIKIN VIDEO 1080x1920, 10 DETIK, BACKGROUND HITAM + TEKS
img = Image.new('RGB', (1080, 1920), color=(0,0,0))
d = ImageDraw.Draw(img)
# potong teks biar muat
teks = ide[:80]
d.text((80, 900), teks, fill=(255,255,255))
img.save('frame.png')
os.system("ffmpeg -y -loop 1 -i frame.png -t 10 -vf scale=1080:1920 -c:v libx264 -pix_fmt yuv420p shorts.mp4")

# 3. UPLOAD KE YOUTUBE
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

creds = Credentials(
    None,
    refresh_token=os.environ['YT_REFRESH_TOKEN'],
    token_uri='https://oauth2.googleapis.com/token',
    client_id=os.environ['YT_CLIENT_ID'],
    client_secret=os.environ['YT_CLIENT_SECRET'],
)
yt = build('youtube','v3',credentials=creds)
req = yt.videos().insert(
    part="snippet,status",
    body={
        "snippet": {"title": ide[:90] + " #shorts", "description": ide, "categoryId": "22"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    },
    media_body=MediaFileUpload('shorts.mp4', resumable=True)
)
res = req.execute()
print("UPLOADED:", f"https://youtu.be/{res['id']}")
