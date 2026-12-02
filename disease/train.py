"""
Train CNN model for sugarcane disease classification.

Classes:
    healthy
    red_rot
    rust

Input:
    dataset/

Output:
    disease/model/sugarcane_disease_model.keras
    disease/model/class_names.json
"""

import json
import logging
from pathlib import Path

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers

import config


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=getattr(
        logging,
        config.LOG_LEVEL,
        logging.INFO
    ),
    format="%(asctime)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# SETTINGS
# ============================================================

IMAGE_SIZE = config.IMAGE_SIZE
BATCH_SIZE = config.BATCH_SIZE
VALIDATION_SPLIT = config.VALIDATION_SPLIT
EPOCHS = config.EPOCHS

# Save class names separately.
# This is important because after prefetch()
# the dataset object does not have class_names.
CLASS_NAMES = list(config.DISEASE_CLASSES)


# ============================================================
# CHECK DATASET
# ============================================================

def check_dataset():
    """Check that all required disease folders exist."""

    print("Checking dataset...")

    if not config.DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset directory not found: "
            f"{config.DATASET_DIR}"
        )

    for class_name in CLASS_NAMES:

        class_dir = (
            config.DATASET_DIR / class_name
        )

        if not class_dir.exists():
            raise FileNotFoundError(
                f"Missing class folder: {class_dir}"
            )

        # Count image files only
        image_extensions = [
            "*.jpg",
            "*.jpeg",
            "*.png",
            "*.JPG",
            "*.JPEG",
            "*.PNG"
        ]

        image_count = 0

        for extension in image_extensions:
            image_count += len(
                list(class_dir.glob(extension))
            )

        print(
            f"{class_name:10s}: "
            f"{image_count} files"
        )

    print("Dataset check completed.")
    print()


# ============================================================
# LOAD DATASET
# ============================================================

def load_dataset():
    """Load training and validation datasets."""

    print("Loading dataset...")

    train_dataset = (
        tf.keras.utils.image_dataset_from_directory(
            config.DATASET_DIR,
            labels="inferred",
            label_mode="categorical",
            class_names=CLASS_NAMES,
            image_size=IMAGE_SIZE,
            batch_size=BATCH_SIZE,
            validation_split=VALIDATION_SPLIT,
            subset="training",
            seed=config.RANDOM_SEED,
            shuffle=True,
        )
    )

    validation_dataset = (
        tf.keras.utils.image_dataset_from_directory(
            config.DATASET_DIR,
            labels="inferred",
            label_mode="categorical",
            class_names=CLASS_NAMES,
            image_size=IMAGE_SIZE,
            batch_size=BATCH_SIZE,
            validation_split=VALIDATION_SPLIT,
            subset="validation",
            seed=config.RANDOM_SEED,
            shuffle=False,
        )
    )

    print()
    print("Class names:")
    print(CLASS_NAMES)

    print()

    return train_dataset, validation_dataset


# ============================================================
# PERFORMANCE
# ============================================================

def optimize_dataset(
    train_dataset,
    validation_dataset
):
    """Improve TensorFlow input pipeline performance."""

    autotune = tf.data.AUTOTUNE

    train_dataset = train_dataset.prefetch(
        buffer_size=autotune
    )

    validation_dataset = validation_dataset.prefetch(
        buffer_size=autotune
    )

    return train_dataset, validation_dataset


# ============================================================
# BUILD CNN
# ============================================================

def build_model():
    """Create the CNN model."""

    model = keras.Sequential(
        [

            # Input
            keras.Input(
                shape=(
                    IMAGE_SIZE[0],
                    IMAGE_SIZE[1],
                    3
                )
            ),

            # Normalize pixels
            layers.Rescaling(
                1.0 / 255.0
            ),

            # ==================================================
            # DATA AUGMENTATION
            # ==================================================

            layers.RandomFlip(
                "horizontal"
            ),

            layers.RandomRotation(
                0.1
            ),

            layers.RandomZoom(
                0.1
            ),

            # ==================================================
            # CNN BLOCK 1
            # ==================================================

            layers.Conv2D(
                32,
                (3, 3),
                activation="relu"
            ),

            layers.MaxPooling2D(),

            # ==================================================
            # CNN BLOCK 2
            # ==================================================

            layers.Conv2D(
                64,
                (3, 3),
                activation="relu"
            ),

            layers.MaxPooling2D(),

            # ==================================================
            # CNN BLOCK 3
            # ==================================================

            layers.Conv2D(
                128,
                (3, 3),
                activation="relu"
            ),

            layers.MaxPooling2D(),

            # ==================================================
            # CLASSIFICATION
            # ==================================================

            layers.Flatten(),

            layers.Dense(
                128,
                activation="relu"
            ),

            layers.Dropout(
                0.5
            ),

            layers.Dense(
                len(CLASS_NAMES),
                activation="softmax"
            ),
        ]
    )

    model.compile(
        optimizer="adam",
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )

    return model


# ============================================================
# SAVE CLASS NAMES
# ============================================================

def save_class_names(class_names):
    """Save class names for later inference."""

    config.DISEASE_MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        config.CLASS_NAMES_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            class_names,
            file,
            indent=4
        )

    print(
        f"Class names saved to: "
        f"{config.CLASS_NAMES_PATH}"
    )


# ============================================================
# TRAIN MODEL
# ============================================================

def train_model(
    model,
    train_dataset,
    validation_dataset
):
    """Train the CNN."""

    print()
    print("========================================")
    print(" Starting CNN Training")
    print("========================================")
    print()

    print(
        f"Image size: {IMAGE_SIZE}"
    )

    print(
        f"Batch size: {BATCH_SIZE}"
    )

    print(
        f"Validation split: "
        f"{VALIDATION_SPLIT * 100:.0f}%"
    )

    print(
        f"Epochs: {EPOCHS}"
    )

    print()

    callbacks = [

        # Stop training if validation loss
        # does not improve.
        keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True,
        ),

        # Save the best model.
        keras.callbacks.ModelCheckpoint(
            filepath=str(
                config.DISEASE_MODEL_PATH
            ),
            monitor="val_accuracy",
            save_best_only=True,
        ),
    ]

    history = model.fit(
        train_dataset,
        validation_data=validation_dataset,
        epochs=EPOCHS,
        callbacks=callbacks,
    )

    return history


# ============================================================
# EVALUATE
# ============================================================

def evaluate_model(
    model,
    validation_dataset
):
    """Evaluate model on validation dataset."""

    print()
    print("========================================")
    print(" Model Evaluation")
    print("========================================")

    loss, accuracy = model.evaluate(
        validation_dataset,
        verbose=1
    )

    print()

    print(
        f"Validation Loss: {loss:.4f}"
    )

    print(
        f"Validation Accuracy: "
        f"{accuracy * 100:.2f}%"
    )

    return loss, accuracy


# ============================================================
# MAIN
# ============================================================

def main():

    print("========================================")
    print(" Sugarcane Disease CNN Training")
    print("========================================")
    print()

    try:

        # ----------------------------------------------------
        # 1. Check dataset
        # ----------------------------------------------------

        check_dataset()

        # ----------------------------------------------------
        # 2. Load dataset
        # ----------------------------------------------------

        train_dataset, validation_dataset = (
            load_dataset()
        )

        # ----------------------------------------------------
        # 3. Build model
        # ----------------------------------------------------

        print("Building CNN model...")

        model = build_model()

        print()
        model.summary()

        # ----------------------------------------------------
        # 4. Save class names
        # ----------------------------------------------------

        # IMPORTANT:
        # Do this BEFORE prefetch().
        #
        # We use CLASS_NAMES from config instead of:
        #
        # train_dataset.class_names
        #
        # because after prefetch(), class_names is not available.

        save_class_names(
            CLASS_NAMES
        )

        # ----------------------------------------------------
        # 5. Optimize input pipeline
        # ----------------------------------------------------

        train_dataset, validation_dataset = (
            optimize_dataset(
                train_dataset,
                validation_dataset
            )
        )

        # ----------------------------------------------------
        # 6. Train
        # ----------------------------------------------------

        train_model(
            model,
            train_dataset,
            validation_dataset
        )

        # ----------------------------------------------------
        # 7. Evaluate
        # ----------------------------------------------------

        evaluate_model(
            model,
            validation_dataset
        )

        # ----------------------------------------------------
        # 8. Completed
        # ----------------------------------------------------

        print()
        print("========================================")
        print(" Training Completed")
        print("========================================")

        print()

        print(
            "Model saved at:"
        )

        print(
            config.DISEASE_MODEL_PATH
        )

        print()

        print(
            "Class names saved at:"
        )

        print(
            config.CLASS_NAMES_PATH
        )

        print()

    except Exception as error:

        logger.exception(
            "Training failed."
        )

        print()
        print("ERROR: Training failed.")
        print(f"Details: {error}")


# ============================================================
# PROGRAM START
# ============================================================

if __name__ == "__main__":
    main()
