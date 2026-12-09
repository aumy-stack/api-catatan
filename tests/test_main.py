import os

# Harus diatur sebelum main diimpor
os.environ["API_KEY"] = "rahasia-test"

import pytest
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)
H = {"X-API-Key": "rahasia-test"}
BARU = {"judul": "Belajar deploy", "isi": "Vercel", "tag": ["Deploy", "python"]}


@pytest.fixture(autouse=True)
def bersihkan_data():
    main.db.clear()
    main._next_id = 1
    os.environ["API_KEY"] = "rahasia-test"


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_buat_dan_baca():
    r = client.post("/catatan", json=BARU, headers=H)
    assert r.status_code == 201
    data = r.json()
    assert data["id"] == 1
    assert data["tag"] == ["deploy", "python"]

    r = client.get("/catatan/1")
    assert r.status_code == 200
    assert r.json()["judul"] == "Belajar deploy"


def test_tanpa_api_key_ditolak():
    r = client.post("/catatan", json=BARU)
    assert r.status_code == 401


def test_api_key_salah_ditolak():
    r = client.post("/catatan", json=BARU, headers={"X-API-Key": "kunci-salah"})
    assert r.status_code == 401


def test_server_tanpa_api_key_terkonfigurasi(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    r = client.post("/catatan", json=BARU, headers=H)
    assert r.status_code == 503


def test_validasi_judul_terlalu_pendek():
    r = client.post("/catatan", json={"judul": "ab"}, headers=H)
    assert r.status_code == 422


def test_catatan_tidak_ada():
    r = client.get("/catatan/99")
    assert r.status_code == 404


def test_ubah_catatan():
    client.post("/catatan", json=BARU, headers=H)
    r = client.put(
        "/catatan/1",
        json={"judul": "Judul baru", "isi": "Isi baru", "tag": ["update"]},
        headers=H,
    )
    assert r.status_code == 200
    assert r.json()["id"] == 1
    assert r.json()["judul"] == "Judul baru"


def test_hapus_catatan():
    client.post("/catatan", json=BARU, headers=H)
    r = client.delete("/catatan/1", headers=H)
    assert r.status_code == 204
    r_cek = client.get("/catatan/1")
    assert r_cek.status_code == 404


def test_filter_tag_dan_pencarian():
    client.post(
        "/catatan",
        json={"judul": "Dasar Python", "isi": "Variabel", "tag": ["python"]},
        headers=H,
    )
    client.post(
        "/catatan",
        json={"judul": "Deploy API", "isi": "FastAPI cloud", "tag": ["deploy"]},
        headers=H,
    )

    r_tag = client.get("/catatan", params={"tag": "python"})
    assert r_tag.status_code == 200
    assert len(r_tag.json()) == 1
    assert r_tag.json()[0]["judul"] == "Dasar Python"

    r_q = client.get("/catatan", params={"q": "deploy"})
    assert r_q.status_code == 200
    assert len(r_q.json()) == 1
    assert r_q.json()[0]["judul"] == "Deploy API"


def test_pagination():
    client.post("/catatan", json={"judul": "Catatan satu"}, headers=H)
    client.post("/catatan", json={"judul": "Catatan dua"}, headers=H)
    client.post("/catatan", json={"judul": "Catatan tiga"}, headers=H)

    r = client.get("/catatan", params={"skip": 1, "limit": 1})
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["id"] == 2
    assert data[0]["judul"] == "Catatan dua"
    
    
    