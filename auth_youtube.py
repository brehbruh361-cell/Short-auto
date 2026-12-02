import json
import os
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_FILE = Path("client_secret.json")
TOKEN_FILE = Path("youtube_token.json")


def main():
    if not CLIENT_FILE.exists():
        raise SystemExit(
            "File client_secret.json tidak ditemukan. Unduh OAuth Client JSON "
            "tipe Desktop app dari Google Cloud, lalu letakkan di folder ini."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_FILE), SCOPES)
    credentials = flow.run_local_server(
        host="127.0.0.1",
        port=0,
        authorization_prompt_message="Buka link ini untuk login Google: {url}",
        success_message="Login YouTube berhasil. Kamu boleh menutup tab ini.",
        open_browser=True,
        access_type="offline",
        prompt="consent",
    )

    if not credentials.refresh_token:
        raise SystemExit(
            "Google tidak mengirim refresh token. Cabut akses aplikasi dari akun Google, "
            "lalu jalankan ulang dan pilih Izinkan."
        )

    TOKEN_FILE.write_text(
        credentials.to_json(),
        encoding="utf-8",
    )
    try:
        os.chmod(TOKEN_FILE, 0o600)
    except OSError:
        pass

    client = json.loads(CLIENT_FILE.read_text(encoding="utf-8"))
    client_data = client.get("installed") or client.get("web") or {}
    print("\nLOGIN BERHASIL. Tambahkan 3 GitHub Actions Secrets berikut:")
    print("\nYOUTUBE_CLIENT_ID=" + str(client_data.get("client_id", "")))
    print("\nYOUTUBE_CLIENT_SECRET=" + str(client_data.get("client_secret", "")))
    print("\nYOUTUBE_REFRESH_TOKEN=" + credentials.refresh_token)
    print("\nJangan kirim nilai-nilai ini ke chat atau commit ke GitHub.")
    print("File token lokal tersimpan di youtube_token.json; simpan dengan aman.")


if __name__ == "__main__":
    main()
