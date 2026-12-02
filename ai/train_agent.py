"""
Train the local AI recommendation agent.

Dataset:
    agent_dataset/agent_dataset.csv

Input features:
    Disease
    Moisture
    Condition

Target:
    Action

Model:
    Random Forest Classifier

Output:
    ai/agent_model/agent_model.joblib
"""


import logging

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

import config


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# REQUIRED COLUMNS
# ============================================================

REQUIRED_COLUMNS = [
    "Disease",
    "Moisture",
    "Condition",
    "Action",
]


# ============================================================
# LOAD DATASET
# ============================================================

def load_dataset():
    """Load and validate the AI agent dataset."""

    print("Loading AI agent dataset...")

    if not config.AGENT_DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: "
            f"{config.AGENT_DATASET_PATH}"
        )

    df = pd.read_csv(
        config.AGENT_DATASET_PATH
    )

    print(
        f"Dataset shape: {df.shape}"
    )

    # Check required columns
    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Missing required columns: "
            f"{missing_columns}"
        )

        # Keep only required columns
    df = df[
        REQUIRED_COLUMNS
    ].copy()

    # --------------------------------------------------------
    # Clean moisture values
    # Example:
    # "14%" -> 14.0
    # "75%" -> 75.0
    # --------------------------------------------------------

    df["Moisture"] = (
        df["Moisture"]
        .astype(str)
        .str.replace("%", "", regex=False)
        .str.strip()
    )

    df["Moisture"] = pd.to_numeric(
        df["Moisture"],
        errors="coerce"
    )

    # Remove rows with invalid values
    df = df.dropna(
        subset=REQUIRED_COLUMNS
    )

    # Keep moisture within physical percentage range
    df = df[
        (df["Moisture"] >= 0)
        & (df["Moisture"] <= 100)
    ]

    # Remove duplicate rows
    df = df.drop_duplicates()

    print(
        f"Usable rows: {len(df)}"
    )

    print()
    print("Moisture range:")
    print(
    	f"Minimum: {df['Moisture'].min():.2f}%"
         )
    print(
    	f"Maximum: {df['Moisture'].max():.2f}%"
	)

    return df


# ============================================================
# PREPARE DATA
# ============================================================

def prepare_data(df):
    """Prepare features and target."""

    X = df[
        [
            "Disease",
            "Moisture",
            "Condition",
        ]
    ]

    y = df["Action"]

    return X, y


# ============================================================
# BUILD MODEL
# ============================================================

def build_model():
    """Build preprocessing + Random Forest pipeline."""

    categorical_features = [
        "Disease",
        "Condition",
    ]

    numeric_features = [
        "Moisture",
    ]

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore"
                ),
                categorical_features,
            ),
            (
                "numeric",
                "passthrough",
                numeric_features,
            ),
        ]
    )

    classifier = RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        class_weight="balanced",
    )

    model = Pipeline(
        steps=[
            (
                "preprocessor",
                preprocessor
            ),
            (
                "classifier",
                classifier
            ),
        ]
    )

    return model


# ============================================================
# TRAIN MODEL
# ============================================================

def train_model(
    model,
    X_train,
    y_train,
):
    """Train the recommendation model."""

    print()
    print("Training local AI agent...")

    model.fit(
        X_train,
        y_train
    )

    print(
        "Training completed."
    )

    return model


# ============================================================
# EVALUATE MODEL
# ============================================================

def evaluate_model(
    model,
    X_test,
    y_test,
):
    """Evaluate the trained model."""

    predictions = model.predict(
        X_test
    )

    accuracy = accuracy_score(
        y_test,
        predictions
    )

    print()
    print("========================================")
    print(" AI Agent Evaluation")
    print("========================================")

    print(
        f"Test Accuracy: "
        f"{accuracy * 100:.2f}%"
    )

    print(
        f"Test samples: "
        f"{len(y_test)}"
    )

    return accuracy


# ============================================================
# SAVE MODEL
# ============================================================

def save_model(model):
    """Save trained model to disk."""

    config.AGENT_MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(
        model,
        config.AGENT_MODEL_PATH
    )

    print()
    print(
        "AI agent model saved at:"
    )

    print(
        config.AGENT_MODEL_PATH
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("========================================")
    print(" Sugarcane Local AI Agent Training")
    print("========================================")
    print()

    try:

        # 1. Load dataset
        df = load_dataset()

        print()
        print("Dataset columns:")
        print(df.columns.tolist())

        print()
        print("Disease values:")
        print(
            df["Disease"].value_counts()
        )

        print()
        print("Condition values:")
        print(
            df["Condition"].value_counts()
        )

        # 2. Prepare data
        X, y = prepare_data(df)

        # 3. Split dataset
        X_train, X_test, y_train, y_test = (
            train_test_split(
                X,
                y,
                test_size=0.20,
                random_state=42,
                stratify=y,
            )
        )

        print()
        print(
            f"Training samples: "
            f"{len(X_train)}"
        )

        print(
            f"Testing samples: "
            f"{len(X_test)}"
        )

        # 4. Build model
        model = build_model()

        # 5. Train
        model = train_model(
            model,
            X_train,
            y_train,
        )

        # 6. Evaluate
        evaluate_model(
            model,
            X_test,
            y_test,
        )

        # 7. Save
        save_model(model)

        print()
        print("========================================")
        print(" AI Agent Training Completed")
        print("========================================")

    except Exception as error:

        logger.exception(
            "AI agent training failed."
        )

        print()
        print("ERROR: AI agent training failed.")
        print(
            f"Details: {error}"
        )


if __name__ == "__main__":
    main()
