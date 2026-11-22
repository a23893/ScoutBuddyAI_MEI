import logging
import re
from functools import lru_cache

from app.core.config import settings

logger = logging.getLogger("uvicorn.error")

_LINE = re.compile(r"^- `([^`]+)` : (.+)$")
_TAGS = ("(per 90 minutes)", "(season total)")
MAX_DESCRIPTION_LENGTH = 80


@lru_cache
def load_statistic_descriptions() -> dict[str, str]:
    """Statistic name -> short description, read from Data/colunas.md. Empty if the file is not found."""
    path = settings.columns_doc_path
    if not path.exists():
        logger.warning("Column dictionary not found at %s, the LLM will only see statistic names", path)
        return {}

    descriptions = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## Removed"):
            break  # what follows are columns that are not in the database
        match = _LINE.match(line)
        if match:
            descriptions[match.group(1)] = shorten(match.group(2))
    return descriptions


def shorten(description: str) -> str:
    """Keep the start of the description and the (per 90 minutes) or (season total) tag."""
    tag = next((t for t in _TAGS if description.endswith(t)), "")
    text = description[:-len(tag)].strip() if tag else description
    text = text.split(" Note:")[0].strip()
    if len(text) > MAX_DESCRIPTION_LENGTH:
        text = text[:MAX_DESCRIPTION_LENGTH].rsplit(" ", 1)[0] + "..."
    return f"{text} {tag}".strip()
