"""Retrieval evaluation — same labeled cases, no claims about legal accuracy."""


def evaluate(index, test_cases):
    rows = []
    details = []
    for mode in ("naive", "hybrid", "advanced"):
        relevant_count = outside_count = hit1 = hit3 = rr = abstained = 0
        elapsed = 0.0
        for query, relevant in test_cases:
            ret = index.retrieve(query, mode, k=3)
            ids = [h["id"] for h in ret["hits"]]
            elapsed += ret["trace"]["ms"]
            position = next((i + 1 for i, v in enumerate(ids) if v in relevant), None)
            if relevant:
                relevant_count += 1
                hit1 += int(position == 1)
                hit3 += int(position is not None)
                rr += 1 / position if position else 0
            else:
                outside_count += 1
                abstained += int(not ids)
            details.append(
                {
                    "method": mode,
                    "query": query,
                    "expected": relevant,
                    "retrieved": ids,
                    "correct": bool(position) if relevant else not ids,
                }
            )
        rows.append(
            {
                "method": mode,
                "Hit@1": hit1 / max(1, relevant_count),
                "Hit@3": hit3 / max(1, relevant_count),
                "MRR": rr / max(1, relevant_count),
                "Out-of-scope abstention": f"{abstained}/{outside_count}",
                "mean_ms": elapsed / max(1, len(test_cases)),
            }
        )
    return rows, details
