from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import config


def _service():
    creds = Credentials(
        token=None,
        refresh_token=config.YT_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=config.YT_CLIENT_ID,
        client_secret=config.YT_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def upload(path, story):
    title = story["title"].strip()
    if len(title) > 88:
        title = title[:88]
    title += " #Shorts"
    desc = story["description"].strip() + "\n\n#Shorts #" + "  #".join(
        t.replace(" ", "") for t in story["tags"][:5])
    body = {
        "snippet": {
            "title": title,
            "description": desc,
            "tags": [t for t in story["tags"]][:15],
            "categoryId": "24",
        },
        "status": {
            "privacyStatus": config.PRIVACY,
            "selfDeclaredMadeForKids": config.MADE_FOR_KIDS,
        },
    }
    media = MediaFileUpload(str(path), mimetype="video/mp4", chunksize=-1, resumable=True)
    req = _service().videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    print(f"[upload] done: https://youtu.be/{resp['id']}")
    return resp["id"]
