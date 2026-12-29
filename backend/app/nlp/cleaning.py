"""Text normalisation: unicode, bullets, whitespace, hyphenated line breaks."""
import re
import unicodedata
from dataclasses import dataclass, field

BULLET_CHARS = "•●▪■◦‣▸►○·*"
_BULLET_RE = re.compile(rf"^\s*([{re.escape(BULLET_CHARS)}]|[-–—])\s+")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass
class CleanResult:
    text: str
    bullet_markers: set[str] = field(default_factory=set)


def clean_text(raw: str) -> CleanResult:
    text = unicodedata.normalize("NFKC", raw)
    text = _CONTROL_RE.sub("", text).replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # re-join hyphenated words

    markers: set[str] = set()
    lines: list[str] = []
    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        m = _BULLET_RE.match(line)
        if m:
            markers.add(m.group(1))
            line = "• " + line[m.end():].strip()
        lines.append(line)

    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return CleanResult(text=text, bullet_markers=markers)
