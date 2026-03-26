#%%
from pathlib import Path
import pandas as pd


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = (
        out.columns.astype(str).str.strip().str.lower().str.replace(" ", "_", regex=False)
    )
    return out


def convert_types(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"], errors="coerce")
    for col in ["price", "numofshares", "average_price", "num_of_ticker"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    return out


def clean_positions_data(df: pd.DataFrame) -> pd.DataFrame:
    """Q1: return cleaned dataframe only."""
    work = convert_types(standardize_columns(df))

    key_cols = [c for c in ["date", "bbgticker"] if c in work.columns]
    if key_cols:
        work = work.drop_duplicates(subset=key_cols, keep="first")

    required_cols = [c for c in ["date", "bbgticker", "price", "numofshares"] if c in work.columns]
    if required_cols:
        work = work.dropna(subset=required_cols)

    return work.reset_index(drop=True)


def override_values(
    df_original: pd.DataFrame,
    df_override: pd.DataFrame,
    original_id_col: str,
    override_id_col: str,
    original_value_col: str,
    override_value_col: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Q2: update original values and return merge audit."""
    updated = df_original.copy()

    override = df_override[[override_id_col, override_value_col]].copy().rename(
        columns={override_id_col: "__override_id__", override_value_col: "__override_value__"}
    )

    merged = updated.merge(
        override,
        left_on=original_id_col,
        right_on="__override_id__",
        how="left",
        indicator=True,
    )

    merged[original_value_col] = merged["__override_value__"].where(
        merged["_merge"] == "both", merged[original_value_col]
    )

    merge_audit_df = merged[[original_id_col, "_merge"]].copy()
    updated_df = merged[df_original.columns].copy()
    return updated_df, merge_audit_df


def range_check(df: pd.DataFrame, col: str, min_val: float, max_val: float) -> pd.DataFrame:
    if col not in df.columns:
        return pd.DataFrame(columns=df.columns)
    mask = df[col].lt(min_val) | df[col].gt(max_val) | df[col].isna()
    return df.loc[mask].copy()


def non_desc(df: pd.DataFrame, col: str) -> pd.DataFrame:
    if col not in df.columns:
        return pd.DataFrame(columns=df.columns)
    prev = df[col].shift(1)
    mask = prev.notna() & df[col].lt(prev)
    return df.loc[mask].copy()


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "OA_A1" if (base_dir / "OA_A1").exists() else base_dir

    raw_positions_df = pd.read_csv(data_dir / "Holdings_raw.csv")
    raw_map_df = pd.read_csv(data_dir / "ticker_map.csv")
    abc_df = pd.read_csv(data_dir / "ABC_ticker_record.csv")

    cleaned_df = clean_positions_data(raw_positions_df)

    updated_df, merge_audit_df = override_values(
        cleaned_df,
        raw_map_df,
        original_id_col="bbgticker",
        override_id_col="parentticker",
        original_value_col="price",
        override_value_col="price",
    )

    abc_sorted = abc_df.sort_values("date").reset_index(drop=True)
    range_flags_df = range_check(abc_sorted, col="average_price", min_val=100.0, max_val=300.0)
    non_desc_flags_df = non_desc(abc_sorted, col="num_of_ticker")

    out_dir = data_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(out_dir / "a1_1_clean_positions.csv", index=False)
    updated_df.to_csv(out_dir / "a1_2_override_values.csv", index=False)
    merge_audit_df.to_csv(out_dir / "a1_2_merge_audit.csv", index=False)
    range_flags_df.to_csv(out_dir / "a1_3_range_flags.csv", index=False)
    non_desc_flags_df.to_csv(out_dir / "a1_3_non_desc_flags.csv", index=False)

    print("A1.1 cleaned rows:", len(cleaned_df))
    print("A1.2 output rows:", len(updated_df), "| audit rows:", len(merge_audit_df))
    print("A1.3 range flags:", len(range_flags_df), "| non-desc flags:", len(non_desc_flags_df))


if __name__ == "__main__":
    main()
# %%
