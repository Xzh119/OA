#!/usr/bin/env python3
# coding: utf-8

import argparse
import os
import sys
from collections import Counter
from typing import Dict, List, Tuple

import pandas as pd


def _to_signature(value):
    if pd.isna(value):
        return "<NA>"
    if isinstance(value, float):
        return round(value, 8)
    if isinstance(value, (int, bool)):
        return value
    return str(value).strip()


def _normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip().lower() for c in out.columns]
    for col in out.columns:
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


def compare_frames(actual_df: pd.DataFrame, pred_df: pd.DataFrame, label: str) -> Dict[str, float]:
    result = {"precision": 0.0, "recall": 0.0, "f1": 0.0, "valid": 0.0}
    actual_df = _normalize_df(actual_df)
    pred_df = _normalize_df(pred_df)

    if list(actual_df.columns) != list(pred_df.columns):
        print(f"[{label}] Columns mismatch")
        print(f"[{label}] expected={actual_df.columns.tolist()}")
        print(f"[{label}] got={pred_df.columns.tolist()}")
        return result

    p, r, f1 = _prf1_from_multisets(_row_multiset(actual_df), _row_multiset(pred_df))
    result.update({"precision": p, "recall": r, "f1": f1, "valid": 1.0})
    return result


def _changed_rows(df: pd.DataFrame, base_df: pd.DataFrame, key_col: str, value_col: str) -> pd.DataFrame:
    if key_col not in df.columns or value_col not in df.columns:
        return pd.DataFrame(columns=[key_col, value_col])
    if key_col not in base_df.columns or value_col not in base_df.columns:
        return pd.DataFrame(columns=[key_col, value_col])

    base_key_value = base_df[[key_col, value_col]].drop_duplicates(subset=[key_col], keep="first").copy()
    merged = df[[key_col, value_col]].merge(
        base_key_value.rename(columns={value_col: "__base_value__"}),
        on=key_col,
        how="left",
    )
    changed = merged[merged["__base_value__"].notna() & (merged[value_col] != merged["__base_value__"])]
    return changed[[key_col, value_col]].copy()


def compare_q2_with_focus(
    actual_df: pd.DataFrame,
    pred_df: pd.DataFrame,
    baseline_df: pd.DataFrame,
    key_col: str = "bbgticker",
    value_col: str = "price",
) -> Dict[str, float]:
    out = {
        "overall_f1": 0.0,
        "changed_f1": 0.0,
        "changed_precision": 0.0,
        "changed_recall": 0.0,
        "focus_f1": 0.0,
        "valid": 0.0,
    }
    actual_df = _normalize_df(actual_df)
    pred_df = _normalize_df(pred_df)
    baseline_df = _normalize_df(baseline_df)

    if list(actual_df.columns) != list(pred_df.columns):
        return out

    overall_p, overall_r, overall_f1 = _prf1_from_multisets(_row_multiset(actual_df), _row_multiset(pred_df))
    _ = (overall_p, overall_r)  # for readability

    actual_changed = _changed_rows(actual_df, baseline_df, key_col=key_col, value_col=value_col)
    pred_changed = _changed_rows(pred_df, baseline_df, key_col=key_col, value_col=value_col)
    ch_p, ch_r, ch_f1 = _prf1_from_multisets(_row_multiset(actual_changed), _row_multiset(pred_changed))

    # Heavily weight changed subset to prevent inflated score on unchanged majority.
    focus_f1 = 0.25 * overall_f1 + 0.75 * ch_f1

    out.update(
        {
            "overall_f1": overall_f1,
            "changed_f1": ch_f1,
            "changed_precision": ch_p,
            "changed_recall": ch_r,
            "focus_f1": focus_f1,
            "valid": 1.0,
        }
    )
    return out


def _safe_read_csv(path: str, label: str) -> pd.DataFrame:
    if not path:
        raise FileNotFoundError(f"[{label}] empty path")
    if not os.path.exists(path):
        raise FileNotFoundError(f"[{label}] file not found: {path}")
    return pd.read_csv(path)


def _fmt_pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def parse_args(argv: List[str]):
    parser = argparse.ArgumentParser(description="Custom grader for OA A1")
    parser.add_argument("q1_actual_pos", nargs="?", default=None)
    parser.add_argument("q1_submission_pos", nargs="?", default=None)
    parser.add_argument("q2_actual_pos", nargs="?", default=None)
    parser.add_argument("q2_submission_pos", nargs="?", default=None)
    parser.add_argument("q3r_actual_pos", nargs="?", default=None)
    parser.add_argument("q3r_submission_pos", nargs="?", default=None)
    parser.add_argument("q3n_actual_pos", nargs="?", default=None)
    parser.add_argument("q3n_submission_pos", nargs="?", default=None)

    parser.add_argument("--q1-actual", dest="q1_actual", default=None)
    parser.add_argument("--q1-submission", dest="q1_submission", default=None)
    parser.add_argument("--q2-actual", dest="q2_actual", default=None)
    parser.add_argument("--q2-submission", dest="q2_submission", default=None)
    parser.add_argument("--q3r-actual", dest="q3r_actual", default=None)
    parser.add_argument("--q3r-submission", dest="q3r_submission", default=None)
    parser.add_argument("--q3n-actual", dest="q3n_actual", default=None)
    parser.add_argument("--q3n-submission", dest="q3n_submission", default=None)
    parser.add_argument("--q2-baseline", dest="q2_baseline", default=None)
    parser.add_argument("--w1", type=float, default=25.0)
    parser.add_argument("--w2", type=float, default=45.0)
    parser.add_argument("--w3r", type=float, default=15.0)
    parser.add_argument("--w3n", type=float, default=15.0)
    args = parser.parse_args(argv)

    args.q1_actual = args.q1_actual or args.q1_actual_pos or os.environ.get("Q1_ACTUAL") or "evaluation_files/answer_a1_1_clean_positions.csv"
    args.q1_submission = args.q1_submission or args.q1_submission_pos or os.environ.get("Q1_SUBMISSION") or "a1_1_clean_positions.csv"
    args.q2_actual = args.q2_actual or args.q2_actual_pos or os.environ.get("Q2_ACTUAL") or "evaluation_files/answer_a1_2_override_values.csv"
    args.q2_submission = args.q2_submission or args.q2_submission_pos or os.environ.get("Q2_SUBMISSION") or "a1_2_override_values.csv"
    args.q3r_actual = args.q3r_actual or args.q3r_actual_pos or os.environ.get("Q3R_ACTUAL") or "evaluation_files/answer_a1_3_range_flags.csv"
    args.q3r_submission = args.q3r_submission or args.q3r_submission_pos or os.environ.get("Q3R_SUBMISSION") or "a1_3_range_flags.csv"
    args.q3n_actual = args.q3n_actual or args.q3n_actual_pos or os.environ.get("Q3N_ACTUAL") or "evaluation_files/answer_a1_3_non_desc_flags.csv"
    args.q3n_submission = args.q3n_submission or args.q3n_submission_pos or os.environ.get("Q3N_SUBMISSION") or "a1_3_non_desc_flags.csv"
    args.q2_baseline = args.q2_baseline or os.environ.get("Q2_BASELINE") or "Holdings_raw.csv"
    return args


def main():
    try:
        args = parse_args(sys.argv[1:])
        scores = {}
        weighted_score = 0.0
        available_weights = 0.0

        # Q1
        try:
            q1_actual = _safe_read_csv(args.q1_actual, "Q1 actual")
            q1_sub = _safe_read_csv(args.q1_submission, "Q1 submission")
            q1 = compare_frames(q1_actual, q1_sub, "Q1")
            scores["Q1"] = q1
            if q1["valid"] > 0:
                weighted_score += q1["f1"] * args.w1
                available_weights += args.w1
        except Exception as e:
            print(f"[Q1] {e}")
            scores["Q1"] = {"f1": 0.0, "valid": 0.0}

        # Q2 (focus score)
        try:
            q2_actual = _safe_read_csv(args.q2_actual, "Q2 actual")
            q2_sub = _safe_read_csv(args.q2_submission, "Q2 submission")
            q2_base = _safe_read_csv(args.q2_baseline, "Q2 baseline")
            q2 = compare_q2_with_focus(q2_actual, q2_sub, q2_base, key_col="bbgticker", value_col="price")
            scores["Q2"] = q2
            if q2["valid"] > 0:
                weighted_score += q2["focus_f1"] * args.w2
                available_weights += args.w2
        except Exception as e:
            print(f"[Q2] {e}")
            scores["Q2"] = {"focus_f1": 0.0, "valid": 0.0}

        # Q3 range
        try:
            q3r_actual = _safe_read_csv(args.q3r_actual, "Q3 range actual")
            q3r_sub = _safe_read_csv(args.q3r_submission, "Q3 range submission")
            q3r = compare_frames(q3r_actual, q3r_sub, "Q3-range")
            scores["Q3R"] = q3r
            if q3r["valid"] > 0:
                weighted_score += q3r["f1"] * args.w3r
                available_weights += args.w3r
        except Exception as e:
            print(f"[Q3-range] {e}")
            scores["Q3R"] = {"f1": 0.0, "valid": 0.0}

        # Q3 non-desc
        try:
            q3n_actual = _safe_read_csv(args.q3n_actual, "Q3 non-desc actual")
            q3n_sub = _safe_read_csv(args.q3n_submission, "Q3 non-desc submission")
            q3n = compare_frames(q3n_actual, q3n_sub, "Q3-non-desc")
            scores["Q3N"] = q3n
            if q3n["valid"] > 0:
                weighted_score += q3n["f1"] * args.w3n
                available_weights += args.w3n
        except Exception as e:
            print(f"[Q3-non-desc] {e}")
            scores["Q3N"] = {"f1": 0.0, "valid": 0.0}

        final_score = (weighted_score / available_weights) if available_weights else 0.0

        print(f"[Q1] f1={_fmt_pct(scores['Q1'].get('f1', 0.0))}")
        print(
            "[Q2] overall_f1="
            f"{_fmt_pct(scores['Q2'].get('overall_f1', 0.0))}, "
            "changed_f1="
            f"{_fmt_pct(scores['Q2'].get('changed_f1', 0.0))}, "
            "focus_f1="
            f"{_fmt_pct(scores['Q2'].get('focus_f1', 0.0))}"
        )
        print(f"[Q3-range] f1={_fmt_pct(scores['Q3R'].get('f1', 0.0))}")
        print(f"[Q3-non-desc] f1={_fmt_pct(scores['Q3N'].get('f1', 0.0))}")
        print(f"FS_SCORE:{final_score * 100:.2f} %")
    except Exception as e:
        print(f"Fatal scoring error: {e}")
        print("FS_SCORE:0 %")


if __name__ == "__main__":
    main()
