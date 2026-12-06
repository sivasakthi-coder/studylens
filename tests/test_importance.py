import pandas as pd

from core.importance import data_quality, topic_frequency


def make_df():
    rows = [
        # id, paper, year, marks, topic_id, unit, topic
        (1, "p2021", "2021", 2, 1, "Unit I", "Pipelining"),
        (2, "p2022", "2022", 13, 1, "Unit I", "Pipelining"),
        (3, "p2023", "2023", 13, 1, "Unit I", "Pipelining"),
        (4, "p2023", "2023", 2, 2, "Unit II", "Cache"),
        (5, "p2022", "2022", 2, None, None, None),
    ]
    return pd.DataFrame(rows, columns=["id", "paper", "year", "marks", "topic_id", "unit", "topic"])


def test_ranking_uses_repeat_count():
    freq = topic_frequency(make_df())
    assert freq.iloc[0]["topic"] == "Pipelining"
    assert freq.iloc[0]["papers"] == 3
    assert freq.iloc[0]["total_marks"] == 28
    assert freq.iloc[0]["priority"] == "High"
    assert freq.iloc[1]["topic"] == "Cache"


def test_unmapped_questions_are_not_counted():
    freq = topic_frequency(make_df())
    assert freq["questions"].sum() == 4


def test_small_data_is_flagged_not_hidden():
    small = make_df()[make_df()["paper"] == "p2021"]
    assert topic_frequency(small).iloc[0]["priority"] == "Not enough data"
    assert any("paper" in w for w in data_quality(small))


def test_empty_input():
    empty = pd.DataFrame(columns=["id", "paper", "year", "marks", "topic_id", "unit", "topic"])
    assert topic_frequency(empty).empty
    assert data_quality(empty) == ["No questions saved yet."]