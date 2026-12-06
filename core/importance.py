"""Importance ranking. Based ONLY on how often topics/questions repeat in the real papers.

Nothing here asks an AI to guess importance.
"""
import pandas as pd

FREQ_COLUMNS = ["rank", "unit", "topic", "papers", "questions", "years", "total_marks", "priority"]


def data_quality(df):
    """Return a list of warning strings about how reliable the ranking is."""
    warnings = []
    if df.empty:
        return ["No questions saved yet."]
    n_papers = df["paper"].nunique()
    if n_papers < 3:
        warnings.append(
            f"Only {n_papers} paper(s) uploaded. Upload at least 3-5 years for a reliable ranking."
        )
    mapped = df["topic_id"].notna().mean()
    if mapped < 0.6:
        warnings.append(
            f"Only {mapped:.0%} of questions are mapped to a topic. Run mapping or correct it manually."
        )
    return warnings


def topic_frequency(df):
    """One row per topic: in how many papers it appeared, how many questions, which years."""
    if df.empty or df["topic_id"].notna().sum() == 0:
        return pd.DataFrame(columns=FREQ_COLUMNS)
    mapped = df[df["topic_id"].notna()].copy()
    mapped["year"] = mapped["year"].fillna("Unknown").astype(str)
    mapped["marks_num"] = pd.to_numeric(mapped["marks"], errors="coerce").fillna(0)

    grouped = mapped.groupby(["topic_id", "unit", "topic"], as_index=False).agg(
        papers=("paper", "nunique"),
        questions=("id", "count"),
        years=("year", lambda s: ", ".join(sorted(set(s)))),
        total_marks=("marks_num", "sum"),
    )
    grouped["total_marks"] = grouped["total_marks"].astype(int)
    grouped = grouped.sort_values(
        ["papers", "questions", "total_marks"], ascending=False
    ).reset_index(drop=True)
    grouped.insert(0, "rank", grouped.index + 1)

    total_papers = df["paper"].nunique()
    if total_papers < 3:
        grouped["priority"] = "Not enough data"
    else:
        share = grouped["papers"] / total_papers
        grouped["priority"] = share.apply(lambda s: "High" if s >= 0.6 else ("Medium" if s >= 0.3 else "Low"))
    return grouped[FREQ_COLUMNS]


def find_repeated_questions(df, threshold=0.80):
    """Group near-identical questions across papers. Returns only questions seen 2+ times."""
    if df.empty:
        return pd.DataFrame(columns=["question", "marks", "times", "years", "topic"])
    from core.embeddings import embed  # late import keeps this module light

    questions = df.reset_index(drop=True)
    vectors = embed(questions["text"].tolist())
    clusters = []  # each: {"anchor": vector, "members": [row indexes]}
    for i in range(len(questions)):
        placed = False
        for cluster in clusters:
            if float(vectors[i] @ cluster["anchor"]) >= threshold:
                cluster["members"].append(i)
                placed = True
                break
        if not placed:
            clusters.append({"anchor": vectors[i], "members": [i]})

    rows = []
    for cluster in clusters:
        members = questions.iloc[cluster["members"]]
        if members["paper"].nunique() < 2:
            continue
        first = members.iloc[0]
        marks = pd.to_numeric(members["marks"], errors="coerce").max()
        rows.append(
            {
                "question": first["text"],
                "marks": int(marks) if pd.notna(marks) else None,
                "times": int(members["paper"].nunique()),
                "years": ", ".join(sorted(set(members["year"].fillna("Unknown").astype(str)))),
                "topic": first["topic"] if pd.notna(first["topic"]) else "Not matched",
            }
        )
    result = pd.DataFrame(rows, columns=["question", "marks", "times", "years", "topic"])
    return result.sort_values("times", ascending=False).reset_index(drop=True)