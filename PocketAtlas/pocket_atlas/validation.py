"""
validation.py
-------------
Checks what the user typed before anything is sent to the API.
"""

import re

from pocket_atlas import config

# Letters in any language, spaces, and the punctuation that appears in real
# country names: Côte d'Ivoire, Guinea-Bissau, St. Lucia, Korea (Republic of)
_ALLOWED = re.compile(r"^[^\W\d_]+(?:[ \-'’.,()&][^\W\d_]*)*\.?$", re.UNICODE)


class InvalidQueryError(ValueError):
    """The search text cannot be used. The message is shown to the user."""


def clean_query(text):
    """Return the tidied search text, or raise InvalidQueryError with a friendly message."""
    text = " ".join((text or "").split())        # trim and squash repeated spaces
    if not text:
        raise InvalidQueryError("Type a country name first.")
    if len(text) > config.MAX_QUERY_LENGTH:
        raise InvalidQueryError(f"That is too long – country names are under {config.MAX_QUERY_LENGTH} letters.")
    if len(text) < 2:
        raise InvalidQueryError("Type at least two letters.")
    if not _ALLOWED.match(text):
        raise InvalidQueryError("Country names only use letters, spaces, hyphens and apostrophes.")
    return text
