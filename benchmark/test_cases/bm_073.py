"""Search with complexity and type issues."""


def search(index, query, filters, sort, limit):
    results = []
    for doc in index:
        if doc is not None:
            if isinstance(doc, dict):
                score = 0
                for term in query.split():
                    content = str(doc.get("content", "")).lower()
                    title = str(doc.get("title", "")).lower()
                    if term.lower() in content:
                        score += 1
                    if term.lower() in title:
                        score += 3
                    if doc.get("tags"):
                        for tag in doc["tags"]:
                            if term.lower() in tag.lower():
                                score += 2
                if score > 0:
                    if filters:
                        for fk, fv in filters.items():
                            if fk in doc and doc[fk] != fv:
                                score = 0
                    if score > 0:
                        results.append({"doc": doc, "score": score})
    results.sort(key=lambda x: x["score"], reverse=True)
    if limit:
        results = results[:limit]
    return results


def rank(results: list) -> list[str]:
    return [r["doc"]["title"] for r in results]


titles: list[int] = rank([])
count: str = len([])
