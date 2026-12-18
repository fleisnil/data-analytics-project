#!/usr/bin/env python3
"""
Regression modelling for predicted public-transport delay.

Models:
- median baseline
- linear regression
- random forest regression
- gradient boosting with absolute-error loss

The final holdout uses later Swiss-local collection dates where possible and
never divides a known OJP collection batch. Model selection uses earlier
expanding windows when available; the final holdout is reserved for evaluation.

Important leakage rule:
The target is predicted_delay_minutes. Estimated departure, the derived
five-minute target and other direct/near-direct target fields are not used as
predictors.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (
    OneHotEncoder,
    StandardScaler,
)


if __package__:
    from . import model_evaluation as evaluation
else:
    import model_evaluation as evaluation

DATASET_PATH = Path("data/processed/analysis_dataset.csv")
TABLE_DIR = Path("results/tables")
FIGURE_DIR = Path("results/figures")
MODEL_DIR = Path("results/model")

TARGET_COLUMN = "predicted_delay_minutes"
TIME_COLUMN = "collection_timestamp"
TRAIN_FRACTION = 0.80
RANDOM_STATE = 42

CATEGORICAL_CANDIDATES = [
    "city",
    "transport_mode",
    "station_type",
    "product_category",
    "weekday",
]

NUMERIC_CANDIDATES = [
    "hour",
    "weekend",
    "temperature_c",
    "precipitation_mm_10min",
    "relative_humidity_pct",
    "wind_speed_kmh_10min",
    "wind_gust_kmh",
    "station_pressure_hpa",
]

WEATHER_FEATURES = set(NUMERIC_CANDIDATES) - {"hour", "weekend"}

EXCLUDED_FEATURES = {
    "predicted_delay_minutes": "Target variable.",
    "estimated_departure": (
        "Direct source of the target; using it would be target leakage."
    ),
    "is_predicted_delayed_5min": (
        "Derived directly from the regression target."
    ),
    "has_realtime": (
        "Target availability indicator rather than an explanatory factor."
    ),
    "minutes_until_departure": (
        "Used to define the 5-15 minute observation window; excluded from "
        "the explanatory feature set."
    ),
    "collection_timestamp": (
        "Used for chronological splitting, not as a predictor."
    ),
    "scheduled_departure": (
        "Raw timestamp is represented by hour/weekday instead."
    ),
    "journey_ref": (
        "High-cardinality journey identifier; excluded to avoid memorisation."
    ),
    "batch_id": (
        "Collection-run identifier; used only to keep batches together in "
        "the time split."
    ),
    "line": (
        "High-cardinality service identifier; excluded from the core model."
    ),
    "public_code": (
        "Service identifier; excluded from the core model."
    ),
    "train_number": (
        "Service identifier; excluded from the core model."
    ),
    "weather_time_gap_minutes": (
        "Join-quality diagnostic rather than a substantive predictor."
    ),
}


def load_dataset(path: Path = DATASET_PATH) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Analysis dataset not found: {path}. "
            "Run sync_collection_data.py and build_dataset.py first."
        )

    return pd.read_csv(path)


def prepare_dataset(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, list[str], list[str]]:
    if TARGET_COLUMN not in df.columns:
        raise ValueError(
            f"Dataset is missing target column: {TARGET_COLUMN}"
        )
    if TIME_COLUMN not in df.columns:
        raise ValueError(
            f"Dataset is missing time column: {TIME_COLUMN}"
        )

    out = df.copy()

    out[TIME_COLUMN] = pd.to_datetime(
        out[TIME_COLUMN],
        format="ISO8601",
        utc=True,
        errors="coerce",
    )
    out[TARGET_COLUMN] = pd.to_numeric(
        out[TARGET_COLUMN],
        errors="coerce",
    )

    if "weekend" in out.columns:
        if out["weekend"].dtype == object:
            out["weekend"] = (
                out["weekend"]
                .astype(str)
                .str.strip()
                .str.lower()
                .map(
                    {
                        "true": 1,
                        "false": 0,
                        "1": 1,
                        "0": 0,
                    }
                )
            )
        else:
            out["weekend"] = pd.to_numeric(
                out["weekend"],
                errors="coerce",
            )

    for column in NUMERIC_CANDIDATES:
        if column in out.columns:
            out[column] = pd.to_numeric(
                out[column],
                errors="coerce",
            )

    available_numeric = [c for c in NUMERIC_CANDIDATES if c in out]
    out[available_numeric] = out[available_numeric].replace([np.inf, -np.inf], np.nan)
    out = out.dropna(subset=[TIME_COLUMN, TARGET_COLUMN]).copy()
    out = out[np.isfinite(out[TARGET_COLUMN])].copy()

    categorical = [
        column
        for column in CATEGORICAL_CANDIDATES
        if column in out.columns
    ]
    numeric = [
        column
        for column in NUMERIC_CANDIDATES
        if column in out.columns
    ]

    if not categorical and not numeric:
        raise ValueError(
            "No configured model features are available in the dataset."
        )

    return out, categorical, numeric


def temporal_split(
    df: pd.DataFrame,
    train_fraction: float = TRAIN_FRACTION,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    return evaluation.chronological_holdout(df, train_fraction)


def make_preprocessor(
    categorical: list[str],
    numeric: list[str],
    *,
    scale_numeric: bool,
) -> ColumnTransformer:
    categorical_pipeline = Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(
                    strategy="most_frequent", keep_empty_features=True
                ),
            ),
            (
                "onehot",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=False,
                ),
            ),
        ]
    )

    numeric_steps = [
        (
            "imputer",
            SimpleImputer(
                strategy="median", keep_empty_features=True
            ),
        ),
    ]

    if scale_numeric:
        numeric_steps.append(
            (
                "scaler",
                StandardScaler(),
            )
        )

    return ColumnTransformer(
        transformers=[
            (
                "categorical",
                categorical_pipeline,
                categorical,
            ),
            (
                "numeric",
                Pipeline(
                    steps=numeric_steps
                ),
                numeric,
            ),
        ],
        remainder="drop",
    )


def build_models(
    categorical: list[str],
    numeric: list[str],
    *,
    random_forest_estimators: int = 400,
    gradient_boosting_estimators: int = 150,
) -> dict[str, object]:
    linear = Pipeline(
        steps=[
            (
                "preprocessor",
                make_preprocessor(
                    categorical,
                    numeric,
                    scale_numeric=True,
                ),
            ),
            (
                "model",
                LinearRegression(),
            ),
        ]
    )

    random_forest = Pipeline(
        steps=[
            (
                "preprocessor",
                make_preprocessor(
                    categorical,
                    numeric,
                    scale_numeric=False,
                ),
            ),
            (
                "model",
                RandomForestRegressor(
                    n_estimators=(
                        random_forest_estimators
                    ),
                    min_samples_leaf=5,
                    random_state=RANDOM_STATE,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    gradient_boosting = Pipeline(
        steps=[
            (
                "preprocessor",
                make_preprocessor(
                    categorical,
                    numeric,
                    scale_numeric=False,
                ),
            ),
            (
                "model",
                GradientBoostingRegressor(
                    loss="absolute_error",
                    n_estimators=(
                        gradient_boosting_estimators
                    ),
                    learning_rate=0.03,
                    max_depth=2,
                    random_state=RANDOM_STATE,
                ),
            ),
        ]
    )

    return {
        "median_baseline": DummyRegressor(
            strategy="median"
        ),
        "linear_regression": linear,
        "random_forest": random_forest,
        "gradient_boosting_mae": (
            gradient_boosting
        ),
    }


def regression_metrics(
    y_true: pd.Series,
    y_pred: np.ndarray,
) -> dict[str, float]:
    return {
        "mae": mean_absolute_error(
            y_true,
            y_pred,
        ),
        "rmse": float(
            np.sqrt(
                mean_squared_error(
                    y_true,
                    y_pred,
                )
            )
        ),
        "r2": r2_score(y_true, y_pred) if len(y_true) >= 2 and y_true.nunique() > 1 else np.nan,
        "mean_error_pred_minus_target": float(np.mean(y_pred - y_true.to_numpy())),
        "p90_absolute_error": float(np.quantile(np.abs(y_pred - y_true.to_numpy()), 0.9)),
    }


def build_split_summary(
    train: pd.DataFrame,
    test: pd.DataFrame,
    split_method: str,
) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "split": "train",
                "split_method": split_method,
                "rows": len(train),
                "time_min": train[
                    TIME_COLUMN
                ].min(),
                "time_max": train[
                    TIME_COLUMN
                ].max(),
                "target_mean": train[
                    TARGET_COLUMN
                ].mean(),
                "target_median": train[
                    TARGET_COLUMN
                ].median(),
            },
            {
                "split": "test",
                "split_method": split_method,
                "rows": len(test),
                "time_min": test[
                    TIME_COLUMN
                ].min(),
                "time_max": test[
                    TIME_COLUMN
                ].max(),
                "target_mean": test[
                    TARGET_COLUMN
                ].mean(),
                "target_median": test[
                    TARGET_COLUMN
                ].median(),
            },
        ]
    )


def build_feature_manifest(
    df: pd.DataFrame,
    categorical: list[str],
    numeric: list[str],
) -> pd.DataFrame:
    rows = []

    for column in categorical:
        rows.append(
            {
                "feature": column,
                "type": "categorical",
                "used": True,
                "reason": (
                    "Core operational/temporal feature."
                ),
            }
        )

    for column in numeric:
        rows.append(
            {
                "feature": column,
                "type": "numeric",
                "used": True,
                "reason": (
                    "Core temporal/weather feature."
                ),
            }
        )

    for column, reason in (
        EXCLUDED_FEATURES.items()
    ):
        if column in df.columns:
            rows.append(
                {
                    "feature": column,
                    "type": "excluded",
                    "used": False,
                    "reason": reason,
                }
            )

    return pd.DataFrame(rows)


def grouped_metrics(
    predictions: pd.DataFrame,
    group_column: str,
    model_names: list[str],
) -> pd.DataFrame:
    rows = []

    for group_value, group in (
        predictions.groupby(
            group_column,
            observed=True,
        )
    ):
        for model_name in model_names:
            pred_column = (
                f"pred_{model_name}"
            )

            metrics = regression_metrics(
                group["actual_delay"],
                group[pred_column].to_numpy(),
            )

            rows.append(
                {
                    group_column: group_value,
                    "model": model_name,
                    "observations": len(group),
                    **metrics,
                }
            )

    result = pd.DataFrame(rows)

    if not result.empty:
        result[
            ["mae", "rmse", "r2"]
        ] = result[
            ["mae", "rmse", "r2"]
        ].round(4)

    return result


def permutation_importance_table(
    model: Pipeline,
    x_test: pd.DataFrame,
    y_test: pd.Series,
    feature_columns: list[str],
) -> pd.DataFrame:
    result = permutation_importance(
        model,
        x_test,
        y_test,
        scoring="neg_mean_absolute_error",
        n_repeats=10,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )

    table = pd.DataFrame(
        {
            "feature": feature_columns,
            "importance_mae_increase": (
                result.importances_mean
            ),
            "importance_std": (
                result.importances_std
            ),
        }
    ).sort_values(
        "importance_mae_increase",
        ascending=False,
    )

    table[
        [
            "importance_mae_increase",
            "importance_std",
        ]
    ] = table[
        [
            "importance_mae_increase",
            "importance_std",
        ]
    ].round(5)

    return table.reset_index(
        drop=True
    )


def build_selection_summary(
    metrics_table: pd.DataFrame,
    selected_model: str | None = None,
    selected_by: str = "exploratory_holdout_ranking",
) -> pd.DataFrame:
    baseline_mae = float(
        metrics_table.loc[
            metrics_table["model"]
            == "median_baseline",
            "mae",
        ].iloc[0]
    )

    best_row = (
        metrics_table.loc[metrics_table["model"].eq(selected_model)].iloc[0]
        if selected_model is not None
        else metrics_table.sort_values("mae", kind="stable").iloc[0]
    )

    best_mae = float(
        best_row["mae"]
    )
    improvement = (
        100
        * (
            baseline_mae
            - best_mae
        )
        / (baseline_mae if baseline_mae else np.nan)
        if baseline_mae
        else np.nan
    )

    return pd.DataFrame(
        [
            {
                "primary_metric": "MAE",
                "selected_by": selected_by,
                "best_model": (
                    best_row["model"]
                ),
                "best_mae": best_mae,
                "baseline_mae": (
                    baseline_mae
                ),
                "mae_improvement_vs_baseline_pct": (
                    improvement
                ),
                "beats_baseline": bool(
                    best_mae
                    < baseline_mae
                ),
            }
        ]
    )


def save_figures(
    metrics_table: pd.DataFrame,
    predictions: pd.DataFrame,
    importance: pd.DataFrame,
    best_model_name: str,
    figure_dir: Path = FIGURE_DIR,
) -> None:
    figure_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    plt.figure(
        figsize=(9, 5)
    )
    metrics_table.set_index(
        "model"
    )["mae"].plot(
        kind="bar"
    )
    plt.ylabel(
        "MAE (minutes)"
    )
    plt.xlabel("Model")
    plt.title(
        "Regression model comparison on chronological test set"
    )
    plt.xticks(
        rotation=20,
        ha="right",
    )
    plt.tight_layout()
    plt.savefig(
        figure_dir
        / "12_regression_model_mae.png",
        dpi=180,
        bbox_inches="tight",
    )
    plt.close()

    actual = predictions[
        "actual_delay"
    ]
    predicted = predictions[
        f"pred_{best_model_name}"
    ]

    plt.figure(
        figsize=(7, 6)
    )
    plt.scatter(
        actual,
        predicted,
        alpha=0.55,
    )
    low = float(
        min(
            actual.min(),
            predicted.min(),
        )
    )
    high = float(
        max(
            actual.max(),
            predicted.max(),
        )
    )
    plt.plot(
        [low, high],
        [low, high],
        linestyle="--",
    )
    plt.xlabel(
        "OJP departure delay estimate (minutes)"
    )
    plt.ylabel(
        f"{best_model_name} prediction (minutes)"
    )
    plt.title(
        "Model predictions compared with OJP estimates"
    )
    plt.tight_layout()
    plt.savefig(
        figure_dir
        / "13_best_model_predicted_vs_observed.png",
        dpi=180,
        bbox_inches="tight",
    )
    plt.close()

    residuals = (
        actual - predicted
    )

    plt.figure(
        figsize=(8, 5)
    )
    plt.hist(
        residuals,
        bins=40,
    )
    plt.axvline(
        0,
        linestyle="--",
    )
    plt.xlabel(
        "Residual = OJP estimate minus model prediction (minutes)"
    )
    plt.ylabel(
        "Test observations"
    )
    plt.title(
        "Selected model residual distribution"
    )
    plt.tight_layout()
    plt.savefig(
        figure_dir
        / "14_best_model_residuals.png",
        dpi=180,
        bbox_inches="tight",
    )
    plt.close()

    if not importance.empty:
        top = (
            importance.head(15)
            .sort_values(
                "importance_mae_increase",
                ascending=True,
            )
        )

        plt.figure(
            figsize=(9, 6)
        )
        plt.barh(
            top["feature"],
            top[
                "importance_mae_increase"
            ],
        )
        plt.xlabel(
            "Increase in MAE after permutation"
        )
        plt.ylabel("Feature")
        plt.title(
            "Selected-model permutation importance"
        )
        plt.tight_layout()
        plt.savefig(
            figure_dir
            / "15_best_model_permutation_importance.png",
            dpi=180,
            bbox_inches="tight",
        )
        plt.close()


def _fit_predict_models(train, test, categorical, numeric, rf_estimators, gb_estimators):
    """Fit on training rows only; return comparable predictions on identical evaluation rows."""
    models = build_models(categorical, numeric, random_forest_estimators=rf_estimators,
                          gradient_boosting_estimators=gb_estimators)
    predictions = {}
    for name, model in models.items():
        features = categorical + numeric
        fit_x = np.zeros((len(train), 1)) if name == "median_baseline" else train[features]
        test_x = np.zeros((len(test), 1)) if name == "median_baseline" else test[features]
        model.fit(fit_x, train[TARGET_COLUMN])
        predictions[name] = model.predict(test_x)
    predictions["group_median"], fallback = evaluation.group_median(train, test)
    no_weather = [column for column in numeric if column not in WEATHER_FEATURES]
    usable_weather = any(train[column].notna().any() for column in numeric
                         if column in WEATHER_FEATURES)
    if usable_weather and (categorical or no_weather):
        ablation = build_models(categorical, no_weather, random_forest_estimators=rf_estimators,
                                gradient_boosting_estimators=gb_estimators)["random_forest"]
        columns = categorical + no_weather
        ablation.fit(train[columns], train[TARGET_COLUMN])
        predictions["random_forest_no_weather"] = ablation.predict(test[columns])
    return models, predictions, fallback


def _rolling_validation(development, categorical, numeric, rf_estimators, gb_estimators):
    rows = []
    for fold, (train, validation) in enumerate(evaluation.expanding_folds(development), 1):
        _, predictions, _ = _fit_predict_models(
            train, validation, categorical, numeric, rf_estimators, gb_estimators,
        )
        for name, predicted in predictions.items():
            rows.append({
                "fold": fold, "model": name,
                "train_rows": len(train), "validation_rows": len(validation),
                "train_last_date": train[evaluation.DAY].max(),
                "validation_first_date": validation[evaluation.DAY].min(),
                "validation_last_date": validation[evaluation.DAY].max(),
                **regression_metrics(validation[TARGET_COLUMN], predicted),
            })
    return pd.DataFrame(rows, columns=[
        "fold", "model", "train_rows", "validation_rows", "train_last_date",
        "validation_first_date", "validation_last_date", "mae", "rmse", "r2",
        "mean_error_pred_minus_target", "p90_absolute_error",
    ])


def run_regression_analysis(
    df: pd.DataFrame,
    *,
    table_dir: Path = TABLE_DIR,
    figure_dir: Path = FIGURE_DIR,
    model_dir: Path = MODEL_DIR,
    random_forest_estimators: int = 400,
    gradient_boosting_estimators: int = 150,
) -> dict[str, pd.DataFrame]:
    clean, categorical, numeric = (
        prepare_dataset(df)
    )
    feature_columns = (
        categorical + numeric
    )

    train, test, split_method = (
        temporal_split(clean)
    )

    x_test = test[feature_columns].copy()
    y_test = test[TARGET_COLUMN].copy()
    validation = _rolling_validation(
        train, categorical, numeric, random_forest_estimators, gradient_boosting_estimators,
    )
    models, comparison_predictions, fallback = _fit_predict_models(
        train, test, categorical, numeric, random_forest_estimators, gradient_boosting_estimators,
    )
    predictions = test[[c for c in [
        TIME_COLUMN, evaluation.DAY, "batch_id", "city", "transport_mode", "day_period", "station_id",
    ] if c in test]].copy()
    predictions["actual_delay"] = y_test.to_numpy()
    predictions["group_median_fallback"] = fallback
    for name, values in comparison_predictions.items():
        predictions[f"pred_{name}"] = values

    metrics_rows = [
        {"model": name, "train_rows": len(train), "test_rows": len(test),
         **regression_metrics(y_test, comparison_predictions[name])}
        for name in models
    ]
    benchmark_metrics = pd.DataFrame([
        {"model": name, **regression_metrics(y_test, values)}
        for name, values in comparison_predictions.items()
    ])
    benchmark_metrics["test_rows"] = len(test)
    benchmark_metrics["test_dates"] = test[evaluation.DAY].nunique()
    benchmark_metrics["group_fallback_rows"] = int(fallback.sum())

    metrics_table = pd.DataFrame(
        metrics_rows
    )

    baseline_mae = float(
        metrics_table.loc[
            metrics_table["model"]
            == "median_baseline",
            "mae",
        ].iloc[0]
    )
    metrics_table[
        "mae_improvement_vs_baseline_pct"
    ] = (
        100
        * (
            baseline_mae
            - metrics_table["mae"]
        )
        / baseline_mae
    )

    metrics_table[
        [
            "mae",
            "rmse",
            "r2",
            "mae_improvement_vs_baseline_pct",
        ]
    ] = metrics_table[
        [
            "mae",
            "rmse",
            "r2",
            "mae_improvement_vs_baseline_pct",
        ]
    ].round(4)

    if validation.empty:
        # Do not tune on the holdout just because the development dates are sparse.
        selection_summary = build_selection_summary(
            metrics_table, "median_baseline", "median_default_insufficient_development_dates",
        )
    else:
        candidates = validation[validation["model"].isin(models)]
        # Each prediction contributes once across disjoint validation windows.
        scores = candidates.assign(
            absolute_error=candidates["mae"] * candidates["validation_rows"],
        ).groupby("model")[["absolute_error", "validation_rows"]].sum()
        mean_errors = scores["absolute_error"] / scores["validation_rows"]
        selection_summary = build_selection_summary(
            metrics_table, str(mean_errors.idxmin()), "expanding_development_dates",
        )
        selection_summary["development_mae"] = float(mean_errors.min())
    best_model_name = str(
        selection_summary.loc[
            0,
            "best_model",
        ]
    )

    if best_model_name == "median_baseline" or not bool(selection_summary.at[0, "beats_baseline"]):
        importance = pd.DataFrame(
            columns=[
                "feature",
                "importance_mae_increase",
                "importance_std",
            ]
        )
    else:
        importance = (
            permutation_importance_table(
                models[
                    best_model_name
                ],
                x_test,
                y_test,
                feature_columns,
            )
        )

    split_summary = (
        build_split_summary(
            train,
            test,
            split_method,
        )
    )
    feature_manifest = (
        build_feature_manifest(
            clean,
            categorical,
            numeric,
        )
    )

    model_names = list(
        models.keys()
    )

    if "city" in predictions.columns:
        by_city = grouped_metrics(
            predictions,
            "city",
            model_names,
        )
    else:
        by_city = pd.DataFrame()

    if (
        "transport_mode"
        in predictions.columns
    ):
        by_mode = grouped_metrics(
            predictions,
            "transport_mode",
            model_names,
        )
    else:
        by_mode = pd.DataFrame()

    table_dir.mkdir(
        parents=True,
        exist_ok=True,
    )
    model_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    pairs = [(best_model_name, "group_median")]
    if best_model_name != "median_baseline":
        pairs.append((best_model_name, "median_baseline"))
    if "random_forest_no_weather" in comparison_predictions:
        pairs.append(("random_forest", "random_forest_no_weather"))
    paired = pd.DataFrame([
        row for model, reference in pairs
        for row in evaluation.paired_day_comparison(predictions, model, reference)
    ])
    outputs = {
        "model_temporal_validation": validation,
        "model_holdout_benchmarks": benchmark_metrics,
        "model_paired_comparisons": paired,
        "model_holdout_coverage": evaluation.coverage_table(train, test),
        "model_metrics_by_day_period": grouped_metrics(
            predictions, "day_period", list(comparison_predictions),
        ),
        "model_regression_metrics": (
            metrics_table
        ),
        "model_selection_summary": (
            selection_summary
        ),
        "model_split_summary": (
            split_summary
        ),
        "model_feature_manifest": (
            feature_manifest
        ),
        "model_best_permutation_importance": (
            importance
        ),
        "model_metrics_by_city": (
            by_city
        ),
        "model_metrics_by_mode": (
            by_mode
        ),
    }

    for name, table in (
        outputs.items()
    ):
        table.to_csv(
            table_dir
            / f"{name}.csv",
            index=False,
        )

    predictions.to_csv(
        model_dir
        / "regression_test_predictions.csv",
        index=False,
    )

    for model_name, model in (
        models.items()
    ):
        if model_name == (
            "median_baseline"
        ):
            continue

        joblib.dump(
            model,
            model_dir
            / f"{model_name}.joblib",
        )

    save_figures(
        metrics_table,
        predictions,
        importance,
        best_model_name,
        figure_dir,
    )

    return outputs


def main() -> int:
    print("=" * 72)
    print("REGRESSION MODELLING")
    print("=" * 72)

    df = load_dataset()

    outputs = (
        run_regression_analysis(
            df
        )
    )

    print(
        "\nChronological split:"
    )
    print(
        outputs[
            "model_split_summary"
        ].to_string(
            index=False
        )
    )

    print(
        "\nModel metrics:"
    )
    print(
        outputs[
            "model_regression_metrics"
        ].to_string(
            index=False
        )
    )

    print(
        "\nModel selection:"
    )
    print(
        outputs[
            "model_selection_summary"
        ].to_string(
            index=False
        )
    )

    importance = outputs[
        "model_best_permutation_importance"
    ]

    if not importance.empty:
        print(
            "\nBest-model permutation importance:"
        )
        print(
            importance
            .head(15)
            .to_string(
                index=False
            )
        )
    else:
        print(
            "\nBest-model permutation importance: "
            "not reported because the median baseline has the lowest MAE."
        )

    print(
        "\nLeakage protection:"
    )
    print(
        "Estimated departure, the derived classification target, "
        "journey identifiers and other direct/near-direct target fields "
        "are excluded from the predictor set."
    )

    print(
        "\nSaved model tables to results/tables/, "
        "figures to results/figures/ and fitted pipelines "
        "to results/model/."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
