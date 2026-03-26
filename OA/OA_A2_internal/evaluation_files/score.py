#!/usr/bin/env python3
# coding: utf-8

import argparse
import os
import sys
from collections import Counter
from typing import Dict, List, Tuple

import pandas as pd


def _to_signature(value):
    """Normalize a cell value into a stable comparable representation."""
    if pd.isna(value):
        return "<NA>"
    if isinstance(value, float):
        return round(value, 8)
    if isinstance(value, (int, bool)):
        return value
    return str(value).strip()


def _normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize dataframe for robust comparison across harmless formatting differences."""
    out = df.copy()
    out.columns = [str(c).strip() for c in out.columns]

    for col in out.columns:
        # First clean strings, then try numeric conversion where possible.
        out[col] = out[col].apply(lambda x: str(x).strip() if isinstance(x, str) else x)
        try:
            out[col] = pd.to_numeric(out[col])
        except Exception:
            pass
    return out


def _row_multiset(df: pd.DataFrame) -> Counter:
    rows = [tuple(_to_signature(v) for v in row) for row in df.itertuples(index=False, name=None)]
    return Counter(rows)


def _prf1_from_multisets(actual_counter: Counter, pred_counter: Counter) -> Tuple[float, float, float]:
    tp = 0
    for row_sig, actual_count in actual_counter.items():
        tp += min(actual_count, pred_counter.get(row_sig, 0))

    actual_total = sum(actual_counter.values())
    pred_total = sum(pred_counter.values())

    precision = tp / pred_total if pred_total else 0.0
    recall = tp / actual_total if actual_total else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return precision, recall, f1


def _row_accuracy(actual_df: pd.DataFrame, pred_df: pd.DataFrame) -> float:
    """Order-insensitive exact row accuracy after canonical sort."""
    if actual_df.shape != pred_df.shape:
        return 0.0
    if list(actual_df.columns) != list(pred_df.columns):
        return 0.0

    actual_rows = sorted([tuple(_to_signature(v) for v in row) for row in actual_df.itertuples(index=False, name=None)])
    pred_rows = sorted([tuple(_to_signature(v) for v in row) for row in pred_df.itertuples(index=False, name=None)])

    if not actual_rows:
        return 1.0
    match_count = sum(1 for a, b in zip(actual_rows, pred_rows) if a == b)
    return match_count / len(actual_rows)


def compare_frames(actual_df: pd.DataFrame, pred_df: pd.DataFrame, label: str) -> Dict[str, float]:
    result = {
        "accuracy": 0.0,
        "precision": 0.0,
        "recall": 0.0,
        "f1": 0.0,
        "exact_match": 0.0,
        "valid": 0.0,
    }

    actual_df = _normalize_df(actual_df)
    pred_df = _normalize_df(pred_df)

    if list(actual_df.columns) != list(pred_df.columns):
        print(f"[{label}] Columns mismatch")
        print(f"[{label}] expected={actual_df.columns.tolist()}")
        print(f"[{label}] got={pred_df.columns.tolist()}")
        return result

    actual_counter = _row_multiset(actual_df)
    pred_counter = _row_multiset(pred_df)
    precision, recall, f1 = _prf1_from_multisets(actual_counter, pred_counter)
    accuracy = _row_accuracy(actual_df, pred_df)
    exact_match = 1.0 if (accuracy == 1.0 and actual_df.shape == pred_df.shape) else 0.0

    result.update(
        {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "exact_match": exact_match,
            "valid": 1.0,
        }
    )
    return result


def _safe_read_csv(path: str, label: str) -> pd.DataFrame:
    if not path:
        raise FileNotFoundError(f"[{label}] empty path")
    if not os.path.exists(path):
        raise FileNotFoundError(f"[{label}] file not found: {path}")
    return pd.read_csv(path)


def _fmt_pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def parse_args(argv: List[str]):
    parser = argparse.ArgumentParser(description="Custom grader for OA A2 (Q1 + Q2)")
    parser.add_argument("q1_actual_pos", nargs="?", default=None)
    parser.add_argument("q1_submission_pos", nargs="?", default=None)
    parser.add_argument("q2_actual_pos", nargs="?", default=None)
    parser.add_argument("q2_submission_pos", nargs="?", default=None)

    parser.add_argument("--q1-actual", dest="q1_actual", default=None)
    parser.add_argument("--q1-submission", dest="q1_submission", default=None)
    parser.add_argument("--q2-actual", dest="q2_actual", default=None)
    parser.add_argument("--q2-submission", dest="q2_submission", default=None)
    parser.add_argument("--w1", type=float, default=70.0, help="Weight for Q1")
    parser.add_argument("--w2", type=float, default=30.0, help="Weight for Q2")

    args = parser.parse_args(argv)

    # Priority: named args > positional args > env vars > defaults.
    args.q1_actual = (
        args.q1_actual
        or args.q1_actual_pos
        or os.environ.get("Q1_ACTUAL")
        or "evaluation_files/answer_q1.csv"
    )
    args.q1_submission = (
        args.q1_submission
        or args.q1_submission_pos
        or os.environ.get("Q1_SUBMISSION")
        or "q1_output.csv"
    )
    args.q2_actual = (
        args.q2_actual
        or args.q2_actual_pos
        or os.environ.get("Q2_ACTUAL")
        or "evaluation_files/df_chosen_answer.csv"
    )
    args.q2_submission = (
        args.q2_submission
        or args.q2_submission_pos
        or os.environ.get("Q2_SUBMISSION")
        or "df_chosen.csv"
    )

    return args


def main():
    try:
        args = parse_args(sys.argv[1:])

        scores = {}
        available_weights = 0.0
        weighted_score = 0.0

        # Q1 scoring
        try:
            q1_actual = _safe_read_csv(args.q1_actual, "Q1 actual")
            q1_sub = _safe_read_csv(args.q1_submission, "Q1 submission")
            q1_scores = compare_frames(q1_actual, q1_sub, "Q1")
            scores["Q1"] = q1_scores
            if q1_scores["valid"] > 0:
                weighted_score += q1_scores["f1"] * args.w1
                available_weights += args.w1
        except Exception as q1_err:
            print(f"[Q1] {q1_err}")
            scores["Q1"] = {"accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0, "exact_match": 0.0, "valid": 0.0}

        # Q2 scoring
        try:
            q2_actual = _safe_read_csv(args.q2_actual, "Q2 actual")
            q2_sub = _safe_read_csv(args.q2_submission, "Q2 submission")
            q2_scores = compare_frames(q2_actual, q2_sub, "Q2")
            scores["Q2"] = q2_scores
            if q2_scores["valid"] > 0:
                weighted_score += q2_scores["f1"] * args.w2
                available_weights += args.w2
        except Exception as q2_err:
            print(f"[Q2] {q2_err}")
            scores["Q2"] = {"accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0, "exact_match": 0.0, "valid": 0.0}

        if available_weights == 0:
            final_score = 0.0
        else:
            final_score = weighted_score / available_weights

        # Optional detail logs for audit/debugging.
        for q in ("Q1", "Q2"):
            s = scores[q]
            print(
                f"[{q}] acc={_fmt_pct(s['accuracy'])}, prec={_fmt_pct(s['precision'])}, "
                f"rec={_fmt_pct(s['recall'])}, f1={_fmt_pct(s['f1'])}, exact={int(s['exact_match'])}"
            )

        print(f"FS_SCORE:{final_score * 100:.2f} %")
    except Exception as e:
        print(f"Fatal scoring error: {e}")
        print("FS_SCORE:0 %")


if __name__ == "__main__":
    main()
