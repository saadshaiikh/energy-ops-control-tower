from dataclasses import dataclass
from typing import Iterable

import pandas as pd


@dataclass
class ValidationIssue:
    level: str
    message: str


def validate_observations(df: pd.DataFrame) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if df.empty:
        issues.append(ValidationIssue("error", "No observations returned"))
        return issues

    if df["value"].isna().any():
        issues.append(ValidationIssue("warning", "Missing values detected"))

    dupes = df.duplicated(subset=["series_id", "observation_date"]).sum()
    if dupes > 0:
        issues.append(ValidationIssue("warning", f"Duplicate observations: {dupes}"))

    if df["observation_date"].isna().any():
        issues.append(ValidationIssue("error", "Invalid dates detected"))

    return issues


def summarize_issues(issues: Iterable[ValidationIssue]) -> str:
    return "; ".join(f"{i.level}: {i.message}" for i in issues)
