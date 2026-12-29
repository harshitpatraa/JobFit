def _post(client, name, data, path="/api/v1/resume/analyze"):
    return client.post(path, files={"file": (name, data)})


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_analyze_txt(client, sample_text):
    r = _post(client, "resume.txt", sample_text.encode())
    assert r.status_code == 200
    body = r.json()
    assert len(body["ats"]["subscores"]) == 13
    assert 60 <= body["ats"]["overall"] <= 100
    assert abs(sum(s["weight"] for s in body["ats"]["subscores"]) - 1.0) < 1e-6


def test_analyze_docx_and_pdf(client, sample_docx, sample_pdf):
    for name, data in (("r.docx", sample_docx), ("r.pdf", sample_pdf)):
        r = _post(client, name, data)
        assert r.status_code == 200, r.text
        assert r.json()["parsed"]["contact"]["email"] == "harshit@example.com"


def test_parse_endpoint(client, sample_text):
    r = _post(client, "resume.md", sample_text.encode(), "/api/v1/resume/parse")
    assert r.status_code == 200 and "ats" not in r.json()


def test_weak_resume_scores_lower(client, sample_text):
    weak = "john doe\nI worked on stuff and was responsible for things.\nworked on website\n" * 3
    good = _post(client, "a.txt", sample_text.encode()).json()["ats"]["overall"]
    bad = _post(client, "b.txt", weak.encode()).json()["ats"]["overall"]
    assert bad < good - 20


def test_errors(client):
    assert _post(client, "x.exe", b"data").status_code == 415
    assert _post(client, "x.txt", b"hi").status_code == 422
    assert _post(client, "x.pdf", b"not a pdf at all").status_code == 422
    big = b"a" * (5 * 1024 * 1024 + 1)
    assert _post(client, "x.txt", big).status_code == 413
