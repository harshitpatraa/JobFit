from tests.test_auth import PW, hdr, register
from tests.test_match import BACKEND_JD


def analyze(client, text, tok=None, name="r.txt"):
    return client.post("/api/v1/resume/analyze", files={"file": (name, text.encode())}, headers=hdr(tok) if tok else {})


def test_anonymous_analysis_is_not_saved(client, sample_text):
    r = analyze(client, sample_text)
    assert r.status_code == 200 and r.json()["id"] is None
    assert client.get("/api/v1/history").status_code == 401


def test_signed_in_analysis_is_saved_and_listed(client, sample_text):
    tok = register(client).json()["access_token"]
    r = analyze(client, sample_text, tok)
    aid = r.json()["id"]
    assert aid is not None
    items = client.get("/api/v1/history", headers=hdr(tok)).json()
    assert len(items) == 1 and items[0]["overall"] == r.json()["ats"]["overall"] and items[0]["candidate_name"] == "Harshit Sharma"
    one = client.get(f"/api/v1/history/{aid}", headers=hdr(tok)).json()
    assert len(one["ats"]["subscores"]) == 13 and one["parsed"]["contact"]["email"] == "harshit@example.com"


def test_match_attaches_to_own_analysis_only(client, sample_text):
    a = register(client, "a@example.com").json()["access_token"]
    b = register(client, "b@example.com").json()["access_token"]
    aid = analyze(client, sample_text, a).json()["id"]
    files = {"file": ("r.txt", sample_text.encode())}
    ok = client.post("/api/v1/match", files=files, data={"job_description": BACKEND_JD, "analysis_id": aid}, headers=hdr(a))
    assert ok.status_code == 200
    # B tries to attach a match to A's analysis: still works for B, but nothing is attached
    other = client.post("/api/v1/match", files=files, data={"job_description": BACKEND_JD, "analysis_id": aid}, headers=hdr(b))
    assert other.status_code == 200
    matches = client.get(f"/api/v1/history/{aid}", headers=hdr(a)).json()["matches"]
    assert len(matches) == 1 and matches[0]["job_title"] == "Backend Engineer Intern"
    assert client.get("/api/v1/history", headers=hdr(a)).json()[0]["match_count"] == 1


def test_users_cannot_see_or_delete_each_others_data(client, sample_text):
    a = register(client, "a@example.com").json()["access_token"]
    b = register(client, "b@example.com").json()["access_token"]
    aid = analyze(client, sample_text, a).json()["id"]
    assert client.get(f"/api/v1/history/{aid}", headers=hdr(b)).status_code == 404
    assert client.delete(f"/api/v1/history/{aid}", headers=hdr(b)).status_code == 404
    assert client.get("/api/v1/history", headers=hdr(b)).json() == []
    assert client.delete(f"/api/v1/history/{aid}", headers=hdr(a)).status_code == 200
    assert client.get(f"/api/v1/history/{aid}", headers=hdr(a)).status_code == 404


def test_compare_shows_improvement(client, sample_text):
    tok = register(client).json()["access_token"]
    weak = "Harshit Sharma\nharshit@example.com\nSKILLS\nPython\nPROJECTS\nWorked on website\n"
    first = analyze(client, weak, tok).json()["id"]
    second = analyze(client, sample_text, tok).json()["id"]
    c = client.get(f"/api/v1/history/compare?base={first}&other={second}", headers=hdr(tok)).json()
    assert c["overall_change"] > 20 and len(c["subscores"]) == 13
    assert c["overall_change"] == c["overall_after"] - c["overall_before"]
    assert client.get(f"/api/v1/history/compare?base={first}&other=9999", headers=hdr(tok)).status_code == 404


def test_bad_token_on_analyze_is_rejected_not_ignored(client, sample_text):
    assert analyze(client, sample_text, "garbage").status_code == 400
