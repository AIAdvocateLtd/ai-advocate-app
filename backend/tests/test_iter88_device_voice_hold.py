# Iteration 88: Phase 2 per-source release switches (device media ON, device voice OFF) + privacy guard state (live preview API)
import os
import pytest, requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
USER = {"email": "test@advocate.app", "password": "Test12345!"}
ADMIN = {"email": "admin@aiadvocate.co.uk", "password": "AdminLex2026!"}
MAGIC = "[Text extracted on the customer's device]"


def _login(creds):
    r = requests.post(f"{BASE_URL}/api/auth/login", json=creds, timeout=30)
    if r.status_code != 200 or "access_token" not in r.json():
        pytest.skip(f"login failed {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def user_h():
    return _login(USER)


@pytest.fixture(scope="module")
def admin_h():
    return _login(ADMIN)


def _dev_file(kind, body="Tenancy agreement start date 1 March 2025. The landlord must return the deposit."):
    head = f'{MAGIC} {kind} "letter.png" · SHA-256 of the original: {"a" * 64}\n'
    return ("letter.txt", (head + body).encode(), "text/plain")


# Privacy guard state
def test_privacy_guard_state():
    r = requests.get(f"{BASE_URL}/api/privacy/guard", timeout=30)
    assert r.status_code == 200
    assert r.json() == {"enabled": True, "device_media": True, "device_voice": False, "extra_languages": False}


# Voice OFF: device-text labelled audio is refused by the upload guard
def test_voice_transcribe_audio_device_text_held(user_h):
    r = requests.post(f"{BASE_URL}/api/voice/transcribe", headers={**user_h, "X-AA-Device-Text": "1"},
                      files={"audio": _dev_file("audio")}, data={"language": "auto"}, timeout=60)
    assert r.status_code == 422
    assert "privacy" in r.json()["detail"].lower()


def test_lex_upload_audio_device_text_held(user_h):
    r = requests.post(f"{BASE_URL}/api/lex/upload", headers={**user_h, "X-AA-Device-Text": "1"},
                      files={"file": _dev_file("audio")}, timeout=60)
    assert r.status_code == 422


# Raw audio bytes never pass, header or not
def test_raw_audio_held(user_h):
    wav = b"RIFF" + b"\x00" * 40
    for hdr in ({}, {"X-AA-Device-Text": "1"}):
        r = requests.post(f"{BASE_URL}/api/voice/transcribe", headers={**user_h, **hdr},
                          files={"audio": ("rec.wav", wav, "audio/wav")}, timeout=60)
        assert r.status_code == 422, hdr


# Raw image never passes
def test_raw_image_held(user_h):
    r = requests.post(f"{BASE_URL}/api/lex/upload", headers={**user_h, "X-AA-Device-Text": "1"},
                      files={"file": ("p.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 50, "image/png")}, timeout=60)
    assert r.status_code == 422


# Media ON: device-text labelled image passes the guard on /lex/upload
def test_lex_upload_image_device_text_passes(user_h):
    r = requests.post(f"{BASE_URL}/api/lex/upload", headers={**user_h, "X-AA-Device-Text": "1"},
                      files={"file": _dev_file("image")}, timeout=90)
    assert r.status_code in (200, 402), r.text[:300]
    if r.status_code == 200:
        doc_id = r.json().get("doc_id")
        assert doc_id
        from pymongo import MongoClient  # remove only the doc this test created
        load_dotenv("/app/backend/.env")
        MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]].lex_uploads.delete_one({"id": doc_id})


# Image device text with sensitive specific health detail is refused (strict screen)
def test_device_text_with_restricted_detail_held(user_h):
    r = requests.post(f"{BASE_URL}/api/lex/upload", headers={**user_h, "X-AA-Device-Text": "1"},
                      files={"file": _dev_file("image", "I was diagnosed with HIV and convicted of theft in 2019.")}, timeout=60)
    assert r.status_code == 422


# Admin release flags: voice + extra languages off, device media on
def test_admin_release_flags(admin_h):
    r = requests.get(f"{BASE_URL}/api/admin/release-flags", headers=admin_h, timeout=30)
    assert r.status_code == 200
    d = r.json()
    assert d["phase2_device_media"]["enabled"] is True
    assert not d.get("phase2_device_voice", {}).get("enabled")
    assert not d.get("privacy_extra_languages", {}).get("enabled")


# Language hold on Lex JSON pathway
@pytest.mark.parametrize("msg", [
    "Bună ziua, proprietarul meu nu vrea să-mi returneze garanția. Ce drepturi am conform legii?",
    "Laba diena, mano nuomotojas nenori grąžinti užstato. Kokias teises aš turiu pagal įstatymą?",
    "નમસ્તે, મારા મકાનમાલિક મારી ડિપોઝિટ પાછી આપતા નથી. મારા કાયદાકીય અધિકારો શું છે?",
])
def test_language_hold(user_h, msg):
    r = requests.post(f"{BASE_URL}/api/lex/chat", headers=user_h, json={"message": msg, "session_id": "zz-test-iter88"}, timeout=60)
    assert r.status_code == 422, (r.status_code, r.text[:200])
    assert "language" in r.json()["detail"].lower()
