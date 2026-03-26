#%%
from pathlib import Path
import pandas as pd


def clean_positions_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Q1
    Input:
        df: raw positions dataframe
    Output:
        cleaned_df: cleaned dataframe after all processing
    Notes:
        - Put ALL Q1 cleaning logic inside this function.
        - Standardize columns, convert dtypes, handle invalid rows, duplicates, etc.
    """
    raise NotImplementedError("TODO: implement clean_positions_data")


def override_values(
    df_original: pd.DataFrame,
    df_override: pd.DataFrame,
    original_id_col: str,
    override_id_col: str,
    original_value_col: str,
    override_value_col: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Q2 override function (user-friendly signature)

    Input:
        df_original: original dataframe
        df_override: override dataframe
        original_id_col: key column in df_original (e.g. bbgticker)
        override_id_col: key column in df_override (e.g. parentticker)
        original_value_col: value column in df_original (e.g. price)
        override_value_col: value column in df_override (e.g. price)

    Output:
        updated_df: same schema as df_original, with updated original_value_col
        merge_audit_df: must contain original_id_col and _merge status
    """
    raise NotImplementedError("TODO: implement override_values")


def range_check(df: pd.DataFrame, col: str, min_val: float, max_val: float) -> pd.DataFrame:
    """
    Q3 function 1
    Return full rows where df[col] is outside [min_val, max_val].
    """
    raise NotImplementedError("TODO: implement range_check")


def non_desc(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """
    Q3 function 2 (simplified)
    Input:
        df: target dataframe in desired checking order
        col: target column for non-decreasing check
    Output:
        full rows where this column is not non-decreasing
        compared with previous row
    """
    raise NotImplementedError("TODO: implement non_desc")


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "OA_A1" if (base_dir / "OA_A1").exists() else base_dir

    raw_positions_df = pd.read_csv(data_dir / "Holdings_raw.csv")
    raw_map_df = pd.read_csv(data_dir / "ticker_map.csv")
    abc_df = pd.read_csv(data_dir / "ABC_ticker_record.csv")

    print("Loaded input files:")
    print("- Holdings_raw:", raw_positions_df.shape)
    print("- ticker_map:", raw_map_df.shape)
    print("- ABC_ticker_record:", abc_df.shape)

    try:
        cleaned_df = clean_positions_data(raw_positions_df)
        print("Q1 done:", cleaned_df.shape)
    except NotImplementedError as e:
        print(e)
        cleaned_df = None

    try:
        if cleaned_df is None:
            raise NotImplementedError("Q2 skipped: implement Q1 first")

        # TODO choose your mapping columns
        # updated_df, merge_audit_df = override_values(
        #     cleaned_df, raw_map_df,
        #     original_id_col="bbgticker",
        #     override_id_col="parentticker",
        #     original_value_col="price",
        #     override_value_col="price",
        # )
        # merge_audit_df.to_csv(data_dir / "a1_2_merge_audit.csv", index=False)
        raise NotImplementedError("TODO: implement Q2 call and export merge audit")
    except NotImplementedError as e:
        print(e)

    try:
        range_flags_df = range_check(abc_df, col="average_price", min_val=100.0, max_val=300.0)
        non_desc_flags_df = non_desc(abc_df, col="num_of_ticker")
        print("Q3 done:", range_flags_df.shape, non_desc_flags_df.shape)
    except NotImplementedError as e:
        print(e)


if __name__ == "__main__":
    main()
# %%
