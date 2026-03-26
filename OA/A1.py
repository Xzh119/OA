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
    Q2
    Output:
        updated_df: same schema as df_original
        merge_audit_df: includes original_id_col and _merge status
    """
    raise NotImplementedError("TODO: implement override_values")


def range_check(df: pd.DataFrame, col: str, min_val: float, max_val: float) -> pd.DataFrame:
    """Q3 function 1: return out-of-range rows."""
    raise NotImplementedError("TODO: implement range_check")


def non_desc(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Q3 function 2: return rows violating non-decreasing check."""
    raise NotImplementedError("TODO: implement non_desc")


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / 'OA_A1' if (base_dir / 'OA_A1').exists() else base_dir

    raw_positions_df = pd.read_csv(data_dir / 'Holdings_raw.csv')
    raw_map_df = pd.read_csv(data_dir / 'ticker_map.csv')
    abc_df = pd.read_csv(data_dir / 'ABC_ticker_record.csv')

    print('Loaded input files:')
    print('- Holdings_raw:', raw_positions_df.shape)
    print('- ticker_map:', raw_map_df.shape)
    print('- ABC_ticker_record:', abc_df.shape)

    cleaned_df = None
    updated_df = None
    merge_audit_df = None
    range_flags_df = None
    non_desc_flags_df = None

    # Q1
    try:
        cleaned_df = clean_positions_data(raw_positions_df)
        cleaned_df.to_csv(data_dir / 'a1_1_clean_positions.csv', index=False)
        print('Q1 done and saved: a1_1_clean_positions.csv')
    except NotImplementedError as e:
        print(e)

    # Q2
    try:
        if cleaned_df is None:
            raise NotImplementedError('Q2 skipped: implement Q1 first')

        updated_df, merge_audit_df = override_values(
            cleaned_df,
            raw_map_df,
            original_id_col='bbgticker',
            override_id_col='parentticker',
            original_value_col='price',
            override_value_col='price',
        )
        updated_df.to_csv(data_dir / 'a1_2_override_values.csv', index=False)
        merge_audit_df.to_csv(data_dir / 'a1_2_merge_audit.csv', index=False)
        print('Q2 done and saved: a1_2_override_values.csv, a1_2_merge_audit.csv')
    except NotImplementedError as e:
        print(e)

    # Q3
    try:
        range_flags_df = range_check(abc_df, col='average_price', min_val=100.0, max_val=300.0)
        non_desc_flags_df = non_desc(abc_df, col='num_of_ticker')
        range_flags_df.to_csv(data_dir / 'a1_3_range_flags.csv', index=False)
        non_desc_flags_df.to_csv(data_dir / 'a1_3_non_desc_flags.csv', index=False)
        print('Q3 done and saved: a1_3_range_flags.csv, a1_3_non_desc_flags.csv')
    except NotImplementedError as e:
        print(e)


if __name__ == '__main__':
    main()
# %%
