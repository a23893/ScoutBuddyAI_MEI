import unicodedata

_SPECIAL_LETTERS = str.maketrans({
    "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th",
    "ø": "o", "Ø": "O", "ß": "ss", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ı": "i",
})


def search_key(name: str) -> str:
    """Lower case, no accents, no punctuation.

    Must match the player_name_search column created by scripts/build_database.py.
    """
    text = unicodedata.normalize("NFKD", name.translate(_SPECIAL_LETTERS))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    text = text.replace("-", " ").replace("\u2019", "").replace("'", "").replace(".", "")
    return " ".join(text.split())
