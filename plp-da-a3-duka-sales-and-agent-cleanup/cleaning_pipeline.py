"""Reusable cleaning pipeline for the mobile money agent transaction extract."""
import numpy as np
import pandas as pd

TXN_TYPES = {"deposit": "Deposit", "withdrawal": "Withdrawal"}
IQR_MULTIPLIER = 1.5


def iqr_bounds(values):
    """Return the (lower, upper) IQR fences for a numeric Series, ignoring NaN."""
    q1, q3 = values.quantile([0.25, 0.75])
    spread = IQR_MULTIPLIER * (q3 - q1)
    return q1 - spread, q3 + spread


def clean_agent_data(txns, agents):
    """Clean the agent transaction extract and merge it with the agent register.

    Parameters
    ----------
    txns : pandas.DataFrame
        Raw transactions: txn_id, agent_id, txn_type, amount, txn_date.
    agents : pandas.DataFrame
        Agent register: agent_id, county, onboarded.

    Returns
    -------
    clean_df : pandas.DataFrame
        One row per txn_id with standardised types, numeric amount, datetime
        txn_date, agent county and onboarded date, and the flags
        amount_imputed, is_outlier and unknown_agent.
    log : pandas.DataFrame
        One row per cleaning step: step, rows_affected, rows_after, action.

    The inputs are not modified. No transaction is dropped except duplicates.
    """
    df = txns.copy()
    register = agents.copy()
    log = []

    def record(step, affected, action):
        log.append({"step": step, "rows_affected": int(affected),
                    "rows_after": len(df), "action": action})

    record("Load raw extract", 0, "Copied the input; nothing changed")

    # 1. Tidy identifiers
    for col in ["txn_id", "agent_id"]:
        df[col] = df[col].astype(str).str.strip().str.upper()
    register["agent_id"] = register["agent_id"].astype(str).str.strip().str.upper()

    # 2. Consistency: exactly two transaction types
    original = df["txn_type"].astype(str)
    df["txn_type"] = original.str.strip().str.lower().map(TXN_TYPES)
    if df["txn_type"].isna().any():
        bad = sorted(original[df["txn_type"].isna()].unique())
        raise ValueError(f"Unrecognised txn_type values: {bad}")
    record("Standardise txn_type", (original != df["txn_type"]).sum(),
           "Stripped spaces, ignored case, mapped to Deposit / Withdrawal")

    # 3. Validity: amount to numeric (blank, 'N/A' and non-positive become NaN)
    amount = pd.to_numeric(df["amount"].astype(str).str.strip(), errors="coerce")
    amount = amount.where(amount > 0)
    df["amount"] = amount.astype(float)
    record("Convert amount to numeric", amount.isna().sum(),
           "Blank, 'N/A' and non-positive values set to missing")

    # 4. Validity: one date format
    dates = df["txn_date"].astype(str).str.strip()
    slashed = dates.str.contains("/", regex=False)
    df["txn_date"] = pd.to_datetime(dates.str.replace("/", "-", regex=False),
                                    format="%Y-%m-%d", errors="coerce")
    record("Parse txn_date", slashed.sum(),
           f"Converted YYYY/MM/DD to datetime; "
           f"{int(df['txn_date'].isna().sum())} unparseable")

    # 5. Uniqueness: one row per txn_id.
    # Copies must agree on everything except agent_id. Where they differ on
    # agent_id, keep the copy whose agent exists in the register.
    other_cols = ["txn_type", "amount", "txn_date"]
    conflicts = df.groupby("txn_id")[other_cols].nunique(dropna=False)
    if (conflicts > 1).any().any():
        raise ValueError("Duplicate txn_id rows disagree on type, amount or date")
    agent_versions = df.groupby("txn_id")["agent_id"].nunique()
    n_conflicting = int((agent_versions > 1).sum())

    before = len(df)
    known = df["agent_id"].isin(register["agent_id"])
    keep_order = known.sort_values(ascending=False, kind="stable").index
    kept = df.loc[keep_order].drop_duplicates(subset="txn_id", keep="first").index
    df = df.loc[kept.sort_values()].reset_index(drop=True)
    record("Remove duplicate txn_id", before - len(df),
           f"Kept one row per txn_id; {n_conflicting} pair(s) differed on agent_id "
           "and the registered agent was kept")

    # 6. Completeness: flag, then impute with the median of the same txn_type
    df["amount_imputed"] = df["amount"].isna()
    medians = df.groupby("txn_type")["amount"].median()
    observed = df.loc[~df["amount_imputed"], "amount"]
    lower, upper = iqr_bounds(observed)  # fences come from observed values only
    df["amount"] = df["amount"].fillna(df["txn_type"].map(medians))
    record("Impute missing amount", df["amount_imputed"].sum(),
           "Median by txn_type: "
           + ", ".join(f"{k} = {v:,.1f}" for k, v in medians.items()))

    # 7. Outliers: flag only, never delete
    df["is_outlier"] = ((df["amount"] < lower) | (df["amount"] > upper)) \
        & ~df["amount_imputed"]
    record("Flag IQR outliers", df["is_outlier"].sum(),
           f"Outside {lower:,.1f} to {upper:,.1f}; flagged, not removed")

    # 8. Merge: left join keeps every transaction
    rows_before = len(df)
    df = df.merge(register, on="agent_id", how="left",
                  validate="many_to_one", indicator=True)
    df["unknown_agent"] = df.pop("_merge") == "left_only"
    df["county"] = df["county"].fillna("Unknown")
    df["onboarded"] = pd.to_datetime(df["onboarded"])
    if len(df) != rows_before:
        raise ValueError("Merge changed the number of rows")
    record("Left join agent register", df["unknown_agent"].sum(),
           "Unregistered agent IDs kept with county = 'Unknown'")

    return df, pd.DataFrame(log)
