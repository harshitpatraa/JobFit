"""Skill taxonomy. Keys are canonical names; ALIASES map variants to canonical."""
import re

TAXONOMY: dict[str, list[str]] = {
    "programming_languages": [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "Kotlin",
        "Swift", "PHP", "Ruby", "Scala", "SQL", "Bash", "MATLAB", "Dart",
    ],
    "frameworks": [
        "FastAPI", "Django", "Flask", "Spring Boot", "Spring", "Express.js", "React", "Next.js",
        "Angular", "Vue.js", "Node.js", "Tailwind CSS", "Redux", "Hibernate", "REST API",
        "GraphQL", "Celery", "Streamlit", "Bootstrap",
    ],
    "databases": [
        "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Oracle", "Elasticsearch",
        "Firebase", "Supabase", "DynamoDB", "Cassandra",
    ],
    "cloud_devops": [
        "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Jenkins", "GitHub Actions",
        "CI/CD", "Nginx", "Linux", "Vercel", "Heroku",
    ],
    "ai_ml": [
        "Machine Learning", "Deep Learning", "NLP", "Computer Vision", "PyTorch", "TensorFlow",
        "scikit-learn", "spaCy", "Hugging Face", "Transformers", "LangChain", "OpenAI",
        "Pandas", "NumPy", "OpenCV", "LLM", "RAG",
    ],
    "tools": [
        "Git", "GitHub", "Postman", "Jira", "VS Code", "IntelliJ", "Figma", "Swagger",
        "Maven", "Gradle", "JUnit", "Pytest", "Selenium", "Kafka", "RabbitMQ",
    ],
    "cs_fundamentals": [
        "Data Structures", "Algorithms", "DSA", "OOP", "System Design", "DBMS",
        "Operating Systems", "Computer Networks", "Design Patterns", "Microservices",
    ],
    "soft_skills": [
        "Leadership", "Communication", "Teamwork", "Problem Solving", "Time Management",
        "Collaboration", "Adaptability", "Critical Thinking", "Mentoring",
    ],
}

ALIASES: dict[str, str] = {
    "js": "JavaScript", "ts": "TypeScript", "golang": "Go", "postgres": "PostgreSQL",
    "mongo": "MongoDB", "node": "Node.js", "nodejs": "Node.js", "express": "Express.js",
    "reactjs": "React", "react.js": "React", "vue": "Vue.js", "k8s": "Kubernetes",
    "sklearn": "scikit-learn", "scikit learn": "scikit-learn", "huggingface": "Hugging Face",
    "amazon web services": "AWS", "google cloud": "GCP", "springboot": "Spring Boot",
    "restful api": "REST API", "restful apis": "REST API", "rest apis": "REST API",
    "natural language processing": "NLP", "oops": "OOP", "object oriented programming": "OOP",
    "object-oriented programming": "OOP", "ci cd": "CI/CD", "tailwind": "Tailwind CSS",
    "large language models": "LLM", "problem-solving": "Problem Solving",
}

CATEGORY_OF: dict[str, str] = {s: cat for cat, skills in TAXONOMY.items() for s in skills}


def _compile(term: str) -> re.Pattern[str]:
    # Boundaries that tolerate C++, C#, Node.js, CI/CD.
    return re.compile(rf"(?<![\w+#.]){re.escape(term.lower())}(?![\w+#])", re.IGNORECASE)


SKILL_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    *((skill, _compile(skill)) for skill in CATEGORY_OF),
    *((canonical, _compile(alias)) for alias, canonical in ALIASES.items()),
]

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "created", "engineered", "architected",
    "led", "managed", "optimized", "improved", "reduced", "increased", "automated", "deployed",
    "launched", "integrated", "migrated", "refactored", "analyzed", "streamlined", "delivered",
    "established", "spearheaded", "mentored", "collaborated", "resolved", "enhanced", "authored",
    "configured", "constructed", "devised", "drove", "executed", "formulated", "generated",
    "initiated", "introduced", "maintained", "orchestrated", "produced", "secured", "scaled",
    "solved", "tested", "trained", "won", "achieved", "organized", "coordinated", "published",
}
WEAK_OPENERS = (
    "responsible for", "worked on", "worked with", "helped", "assisted", "involved in",
    "duties included", "tasked with", "participated in", "contributed to", "was part of",
)
