import json
import math
import pandas as pd
import duckdb
from config import MAX_PREVIEW_ROWS, MAX_SQL_RESULT_ROWS, SUPPORTED_EXTENSIONS
from pathlib import Path

# Module-level dataset registry
DATASETS: dict[str, pd.DataFrame] = {}


def _df_preview(df: pd.DataFrame, n: int = MAX_PREVIEW_ROWS) -> list[dict]:
    """Return the first n rows as JSON-safe records."""
    return json.loads(df.head(n).to_json(orient="records", date_format="iso"))


def _safe_float(val) -> float | str:
    """Convert numpy/pandas scalars to JSON-safe Python floats."""
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return str(f)
        return f
    except (TypeError, ValueError):
        return str(val)


def load_dataset(path: str, name: str) -> dict:
    ext = Path(path).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        return {"error": f"Unsupported file type '{ext}'. Supported: {sorted(SUPPORTED_EXTENSIONS)}"}

    try:
        if ext == ".csv":
            df = pd.read_csv(path)
        elif ext == ".json":
            try:
                df = pd.read_json(path)
            except ValueError:
                df = pd.read_json(path, orient="records")
        elif ext in (".xlsx", ".xls"):
            xl = pd.ExcelFile(path, engine="openpyxl")
            sheet_names = xl.sheet_names
            df = xl.parse(sheet_names[0])
            extra = {"available_sheets": sheet_names}
        elif ext in (".db", ".sqlite"):
            conn = duckdb.connect(path)
            tables = conn.execute("SHOW TABLES").fetchdf()
            if tables.empty:
                return {"error": f"No tables found in SQLite database '{path}'."}
            table_name = tables.iloc[0, 0]
            df = conn.execute(f"SELECT * FROM {table_name}").fetchdf()
            conn.close()
            extra = {"tables_in_db": tables["name"].tolist()}
        else:
            return {"error": f"Unhandled extension '{ext}'."}

        DATASETS[name] = df
        result = {
            "name": name,
            "rows": len(df),
            "columns": list(df.columns),
            "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            "preview": _df_preview(df, 3),
        }
        if ext in (".xlsx", ".xls") and "extra" in dir():
            result.update(extra)
        if ext in (".db", ".sqlite") and "extra" in dir():
            result.update(extra)
        return result
    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}


def describe_dataset(name: str) -> dict:
    if name not in DATASETS:
        return {"error": f"Dataset '{name}' not loaded. Use load_dataset first."}
    df = DATASETS[name]
    null_counts = {col: int(df[col].isna().sum()) for col in df.columns}
    return {
        "name": name,
        "shape": {"rows": len(df), "columns": len(df.columns)},
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "null_counts": null_counts,
        "sample_rows": _df_preview(df, 5),
    }


def get_statistics(name: str, columns: list[str] | None = None) -> dict:
    if name not in DATASETS:
        return {"error": f"Dataset '{name}' not loaded."}
    df = DATASETS[name]

    if columns:
        missing = [c for c in columns if c not in df.columns]
        if missing:
            return {"error": f"Columns not found: {missing}"}
        df = df[columns]

    numeric_stats = {}
    categorical_stats = {}

    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            s = df[col].dropna()
            numeric_stats[col] = {
                "count": int(s.count()),
                "mean": _safe_float(s.mean()),
                "median": _safe_float(s.median()),
                "std": _safe_float(s.std()),
                "min": _safe_float(s.min()),
                "max": _safe_float(s.max()),
                "skewness": _safe_float(s.skew()),
                "kurtosis": _safe_float(s.kurt()),
                "null_count": int(df[col].isna().sum()),
            }
        else:
            vc = df[col].value_counts().head(10)
            categorical_stats[col] = {
                "unique_values": int(df[col].nunique()),
                "null_count": int(df[col].isna().sum()),
                "top_values": {str(k): int(v) for k, v in vc.items()},
            }

    return {
        "name": name,
        "numeric_columns": numeric_stats,
        "categorical_columns": categorical_stats,
    }


def filter_data(name: str, query: str, result_name: str) -> dict:
    if name not in DATASETS:
        return {"error": f"Dataset '{name}' not loaded."}
    df = DATASETS[name]
    try:
        filtered = df.query(query)
        DATASETS[result_name] = filtered.reset_index(drop=True)
        return {
            "result_name": result_name,
            "original_rows": len(df),
            "filtered_rows": len(filtered),
            "preview": _df_preview(filtered, 5),
        }
    except Exception as e:
        return {"error": str(e), "hint": "Use pandas query syntax, e.g. 'column > value'"}


def aggregate_data(name: str, group_by: list[str], agg_map: dict[str, str]) -> dict:
    if name not in DATASETS:
        return {"error": f"Dataset '{name}' not loaded."}
    df = DATASETS[name]

    missing_cols = [c for c in group_by + list(agg_map.keys()) if c not in df.columns]
    if missing_cols:
        return {"error": f"Columns not found: {missing_cols}"}

    try:
        result = df.groupby(group_by).agg(agg_map).reset_index()
        result.columns = [
            f"{col}_{func}" if col not in group_by else col
            for col, func in zip(result.columns, [""] * len(group_by) + list(agg_map.values()))
        ]
        # Flatten MultiIndex if present
        if isinstance(result.columns, pd.MultiIndex):
            result.columns = ["_".join(filter(None, col)) for col in result.columns]
        return {
            "rows": len(result),
            "columns": list(result.columns),
            "data": _df_preview(result, MAX_PREVIEW_ROWS),
        }
    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}


def run_sql_query(sql: str) -> dict:
    if not DATASETS:
        return {"error": "No datasets loaded. Use load_dataset first."}
    try:
        conn = duckdb.connect()
        for ds_name, df in DATASETS.items():
            conn.register(ds_name, df)
        result_df = conn.execute(sql).fetchdf()
        conn.close()

        if len(result_df) > MAX_SQL_RESULT_ROWS:
            truncated = True
            result_df = result_df.head(MAX_SQL_RESULT_ROWS)
        else:
            truncated = False

        return {
            "row_count": len(result_df),
            "truncated": truncated,
            "columns": list(result_df.columns),
            "data": _df_preview(result_df, MAX_SQL_RESULT_ROWS),
        }
    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}


def correlation_analysis(
    name: str,
    columns: list[str] | None = None,
    method: str = "pearson",
) -> dict:
    if name not in DATASETS:
        return {"error": f"Dataset '{name}' not loaded."}
    df = DATASETS[name]

    numeric_df = df.select_dtypes(include="number")
    if columns:
        missing = [c for c in columns if c not in df.columns]
        if missing:
            return {"error": f"Columns not found: {missing}"}
        numeric_df = df[columns].select_dtypes(include="number")

    if numeric_df.empty or len(numeric_df.columns) < 2:
        return {"error": "Need at least 2 numeric columns for correlation analysis."}

    try:
        corr = numeric_df.corr(method=method)
        matrix = {
            col: {row: _safe_float(val) for row, val in corr[col].items()}
            for col in corr.columns
        }

        # Find top correlations (upper triangle only, excluding self)
        pairs = []
        cols = list(corr.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                val = corr.iloc[i, j]
                if not math.isnan(val):
                    pairs.append((cols[i], cols[j], _safe_float(val)))
        pairs.sort(key=lambda x: abs(x[2]) if isinstance(x[2], float) else 0, reverse=True)
        top_pairs = [
            {"col_a": a, "col_b": b, "correlation": r}
            for a, b, r in pairs[:5]
        ]

        return {
            "method": method,
            "columns_analysed": list(numeric_df.columns),
            "matrix": matrix,
            "top_correlations": top_pairs,
        }
    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}


TOOL_REGISTRY = {
    "load_dataset": load_dataset,
    "describe_dataset": describe_dataset,
    "get_statistics": get_statistics,
    "filter_data": filter_data,
    "aggregate_data": aggregate_data,
    "run_sql_query": run_sql_query,
    "correlation_analysis": correlation_analysis,
}


def dispatch(tool_name: str, tool_input: dict) -> dict:
    fn = TOOL_REGISTRY.get(tool_name)
    if fn is None:
        return {"error": f"Unknown tool: '{tool_name}'. Available: {list(TOOL_REGISTRY)}"}
    try:
        return fn(**tool_input)
    except TypeError as e:
        return {"error": f"Invalid arguments for '{tool_name}': {e}"}
    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}
