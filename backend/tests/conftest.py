import io
import os

os.environ.setdefault("EMBEDDING_BACKEND", "tfidf")  # tests never download models
for _k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "LLM_PROVIDER", "LLM_MODEL"):
    os.environ.pop(_k, None)  # tests never call a real LLM API
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["GOOGLE_CLIENT_ID"] = "test-client-id.apps.googleusercontent.com"

import pytest
from docx import Document
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

import app.models as _models  # noqa: F401  (registers tables on Base)
from app.database.base import Base
from app.database.session import get_db, make_engine
from app.main import app
from app.middleware.ratelimit import forgot_limiter, login_limiter
from app.services.mailer import get_mailer
from sqlalchemy.orm import sessionmaker

SAMPLE = """Harshit Sharma
harshit@example.com | +91 98765 43210 | github.com/harshit | linkedin.com/in/harshit-s

SUMMARY
Backend-focused B.Tech student with strong DSA fundamentals.

EDUCATION
Maharaja Surajmal Institute of Technology, Delhi
B.Tech in Computer Science, 2024 - 2028   CGPA: 8.7/10

SKILLS
Languages: Python, Java, C++, SQL
Frameworks: FastAPI, Spring Boot, React, Node.js
Databases: PostgreSQL, MongoDB, Redis
Tools: Git, Docker, Postman, AWS

EXPERIENCE
Backend Intern
Acme Tech Pvt Ltd | Jun 2025 - Aug 2025
• Built REST APIs with FastAPI serving 5000+ daily requests
• Reduced query latency by 40% by adding PostgreSQL indexes
• Deployed services with Docker and GitHub Actions CI/CD

PROJECTS
Job Application Tracker
• Developed a MERN stack app with JWT auth and 200+ test users
• Implemented Redis caching, cutting API response time by 35%
Student Management System
• Designed a Spring Boot service with Hibernate and MySQL
• Wrote 40+ JUnit tests achieving 85% coverage

ACHIEVEMENTS
• Solved 500+ problems on LeetCode
"""


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture
def sample_text() -> str:
    return SAMPLE


@pytest.fixture
def sample_docx() -> bytes:
    doc = Document()
    for line in SAMPLE.split("\n"):
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture
def sample_pdf() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in SAMPLE.split("\n"):
        c.drawString(40, y, line.replace("•", "-"))
        y -= 14
    c.save()
    return buf.getvalue()


class CaptureMailer:
    def __init__(self):
        self.sent: list[tuple[str, str, str]] = []

    def send(self, to, subject, body):
        self.sent.append((to, subject, body))

    def last_token(self) -> str:
        import re
        from urllib.parse import unquote
        return unquote(re.search(r"token=(\S+)", self.sent[-1][2]).group(1))


@pytest.fixture(autouse=True)
def fresh_db():
    """Every test gets an empty in-memory database, a capturing mailer and reset rate limiters."""
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, expire_on_commit=False)
    mailer = CaptureMailer()

    def _db():
        db = maker()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_mailer] = lambda: mailer
    login_limiter.clear(); forgot_limiter.clear()
    yield mailer
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_mailer, None)
    engine.dispose()


@pytest.fixture
def mailer(fresh_db):
    return fresh_db
