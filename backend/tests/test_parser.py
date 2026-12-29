from app.nlp.cleaning import clean_text
from app.nlp.parser import parse_resume, range_months


def _parse(text):
    return parse_resume(clean_text(text).text)


def test_contact(sample_text):
    c = _parse(sample_text).contact
    assert c.name == "Harshit Sharma"
    assert c.email == "harshit@example.com"
    assert c.phone and "98765" in c.phone
    assert "github.com/harshit" in c.github
    assert "linkedin.com/in/harshit-s" in c.linkedin


def test_sections_and_skills(sample_text):
    p = _parse(sample_text)
    assert {"education", "skills", "experience", "projects"} <= set(p.sections_found)
    flat = {s for v in p.skills.values() for s in v}
    assert {"Python", "C++", "FastAPI", "Spring Boot", "PostgreSQL", "Docker", "CI/CD"} <= flat
    assert "Java" in p.skills["programming_languages"]
    assert "JavaScript" not in flat  # 'Java' must not match 'JavaScript' and vice versa


def test_experience_projects_education(sample_text):
    p = _parse(sample_text)
    assert len(p.experience) == 1 and len(p.experience[0].bullets) == 3
    assert p.experience[0].months == 3
    assert len(p.projects) == 2 and all(len(e.bullets) == 2 for e in p.projects)
    assert p.education[0].gpa == "8.7/10"
    assert p.has_degree


def test_range_months():
    assert range_months("Jan 2024 - Jun 2024") == 6
    assert range_months("06/2023 – 08/2023") == 3
    assert range_months("no dates here") == 0


def test_cleaning_normalises_bullets_and_hyphenation():
    r = clean_text("● Built  an\u00a0API\n▪ Used dock-\ner")
    assert r.text.split("\n")[0] == "• Built an API"
    assert "docker" in r.text
    assert r.bullet_markers == {"●", "▪"}
