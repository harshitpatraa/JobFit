from app.nlp.jd_parser import parse_job_description

BACKEND_JD = """Backend Engineer Intern

Responsibilities
- Build and maintain REST APIs using Python and FastAPI
- Design PostgreSQL schemas and optimise slow queries
- Deploy services with Docker and CI/CD pipelines

Requirements
- 1+ years of experience building backend services
- Strong knowledge of Python, SQL and PostgreSQL
- Experience with Docker and Kubernetes
- Understanding of data structures and algorithms

Nice to have
- Redis caching experience
- Familiarity with Terraform
"""

DS_JD = """Data Scientist

Requirements
- 3+ years of experience in machine learning and statistics
- Proficiency in Python, PyTorch, TensorFlow and scikit-learn
- Experience with NLP, computer vision and Hugging Face transformers
- Build and deploy deep learning models for forecasting and recommendation
"""


def _match(client, name, data, jd):
    return client.post("/api/v1/match", files={"file": (name, data)}, data={"job_description": jd})


def test_jd_parser_splits_required_and_preferred():
    jd = parse_job_description(BACKEND_JD)
    assert jd.title == "Backend Engineer Intern"
    assert {"Python", "FastAPI", "PostgreSQL", "Docker", "Kubernetes", "SQL"} <= set(jd.required_skills)
    assert set(jd.preferred_skills) == {"Redis", "Terraform"}
    assert jd.required_years == 1.0
    assert jd.keywords and "python" not in jd.keywords


def test_good_match_and_gaps(client, sample_text):
    r = _match(client, "r.txt", sample_text.encode(), BACKEND_JD)
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["match_percent"] >= 65
    assert "Kubernetes" in [g["skill"] for g in b["missing_required"]]
    assert "Terraform" in [g["skill"] for g in b["missing_preferred"]]
    assert "Redis" in b["matching_skills"]
    assert b["embedding_backend"] == "tfidf"
    assert b["requirement_coverage"] and b["keyword_heatmap"]
    assert 0 < b["experience_gap"]["gap_years"] < 1  # ~3 months of 1 year required


def test_bad_match_scores_lower(client, sample_text):
    good = _match(client, "r.txt", sample_text.encode(), BACKEND_JD).json()["match_percent"]
    bad = _match(client, "r.txt", sample_text.encode(), DS_JD).json()
    assert bad["match_percent"] < good - 25
    assert "PyTorch" in [g["skill"] for g in bad["missing_required"]]
    assert bad["experience_gap"]["gap_years"] > 2


def test_rank_orders_and_isolates_errors(client, sample_text):
    weak = b"Jane Roe\njane@x.com\nSKILLS\nExcel, PowerPoint\nPROJECTS\nMade slides for class presentations about history topics\n"
    files = [("files", ("weak.txt", weak)), ("files", ("good.txt", sample_text.encode())),
             ("files", ("bad.exe", b"zzz"))]
    r = client.post("/api/v1/match/rank", files=files, data={"job_description": BACKEND_JD})
    assert r.status_code == 200
    rows = r.json()
    assert [x["filename"] for x in rows] == ["good.txt", "weak.txt", "bad.exe"]
    assert rows[0]["rank"] == 1 and rows[2]["error"]


def test_jd_validation(client, sample_text):
    assert _match(client, "r.txt", sample_text.encode(), "too short").status_code == 422
