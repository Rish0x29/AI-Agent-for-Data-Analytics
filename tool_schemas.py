TOOL_SCHEMAS = [
    {
        "name": "load_dataset",
        "description": (
            "Load a data file into memory and register it under a given name. "
            "Supports CSV, JSON, Excel (.xlsx/.xls), and SQLite (.db/.sqlite) files. "
            "The dataset name can then be used in other tools."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "File path to the dataset (absolute or relative)."
                },
                "name": {
                    "type": "string",
                    "description": "Short identifier to register this dataset under (e.g. 'sales', 'products')."
                }
            },
            "required": ["path", "name"]
        }
    },
    {
        "name": "describe_dataset",
        "description": (
            "Show the structure of a loaded dataset: column names, data types, "
            "shape, null counts, and a small sample of rows."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the loaded dataset to describe."
                }
            },
            "required": ["name"]
        }
    },
    {
        "name": "get_statistics",
        "description": (
            "Compute descriptive statistics for a dataset: min, max, mean, median, "
            "standard deviation, skewness, kurtosis for numeric columns; "
            "value counts for categorical columns."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the loaded dataset."
                },
                "columns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of columns to analyse. Defaults to all columns."
                }
            },
            "required": ["name"]
        }
    },
    {
        "name": "filter_data",
        "description": (
            "Filter rows of a dataset using a pandas query string and save the result "
            "as a new dataset. The query uses pandas .query() syntax, e.g. "
            "'revenue > 1000 and region == \"West\"' or 'units_sold >= 100'. "
            "Do NOT use SQL WHERE syntax."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the source dataset."
                },
                "query": {
                    "type": "string",
                    "description": "Pandas query string, e.g. 'sales > 500 and region == \"East\"'."
                },
                "result_name": {
                    "type": "string",
                    "description": "Name to register the filtered dataset under."
                }
            },
            "required": ["name", "query", "result_name"]
        }
    },
    {
        "name": "aggregate_data",
        "description": (
            "Group a dataset by one or more columns and aggregate others. "
            "Returns the aggregated result."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the loaded dataset."
                },
                "group_by": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of column names to group by."
                },
                "agg_map": {
                    "type": "object",
                    "description": "Mapping of column name to aggregation function.",
                    "additionalProperties": {
                        "type": "string",
                        "enum": ["sum", "mean", "min", "max", "count", "std", "median"]
                    }
                }
            },
            "required": ["name", "group_by", "agg_map"]
        }
    },
    {
        "name": "run_sql_query",
        "description": (
            "Run a SQL query using DuckDB. All datasets loaded with load_dataset are "
            "available as SQL tables using the name given to load_dataset. "
            "You can join multiple datasets, use aggregations, window functions, etc. "
            "Example: SELECT region, SUM(revenue) FROM sales GROUP BY region"
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "SQL query to execute. Table names match dataset names."
                }
            },
            "required": ["sql"]
        }
    },
    {
        "name": "correlation_analysis",
        "description": (
            "Compute pairwise correlations between numeric columns in a dataset. "
            "Returns the full correlation matrix and highlights the strongest relationships."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the loaded dataset."
                },
                "columns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of numeric columns to include. Defaults to all numeric columns."
                },
                "method": {
                    "type": "string",
                    "enum": ["pearson", "spearman", "kendall"],
                    "description": "Correlation method. Default is 'pearson'."
                }
            },
            "required": ["name"]
        }
    }
]
