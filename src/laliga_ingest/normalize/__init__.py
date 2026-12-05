"""Pure parsing and normalization helpers (functional core).

No I/O here: these functions take parsed API responses and return normalised
values, so they are trivially testable.
"""

from laliga_ingest.normalize import fdorg, playerelo

__all__ = ["fdorg", "playerelo"]
