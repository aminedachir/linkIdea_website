"""Server-side pagination helpers: ?page=&per_page= parsing lives in the query schemas
(max per_page is enforced there); this builds the response envelope."""
from math import ceil

DEFAULT_PER_PAGE = 20
MAX_PER_PAGE = 100


def pagination_meta(page: int, per_page: int, total: int) -> dict:
    return {"page": page, "per_page": per_page, "total": total, "pages": ceil(total / per_page) if total else 0}
