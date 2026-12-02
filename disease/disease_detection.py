import json
import time
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image

import config


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = config.DISEASE_MODEL_PATH
CLASS_NAMES_PATH = config.CLASS_NAMES_PATH

LATEST_IMAGE = config.LATEST_IMAGE_PATH
CAPTURE_DIR = config.CAPTURED_IMAGE_DIR

RESULT_FILE = BASE_DIR / "disease" / "disease_result.json"

DATASET_DIR = config.DATASET_DIR

# Cached feature vectors
EMBEDDING_CACHE = (
    BASE_DIR / "data" / "sugarcane_embeddings.npz"
)


# =========================================================
# SETTINGS
# =========================================================

IMAGE_SIZE = (
    config.IMAGE_WIDTH,
    config.IMAGE_HEIGHT
)

CONFIDENCE_THRESHOLD = (
    config.DISEASE_CONFIDENCE_THRESHOLD
)

# Similarity threshold.
#
# Start with 0.70.
# We will test and adjust this after seeing real results.
#
SIMILARITY_THRESHOLD = 0.70

# Maximum reference images per class.
#
# Your dataset has ~500 images/class.
# Using 100/class keeps Raspberry Pi processing reasonable.
MAX_REFERENCE_IMAGES_PER_CLASS = 100


# =========================================================
# LOAD MODEL
# =========================================================

print("Loading disease model...")

model = tf.keras.models.load_model(
    MODEL_PATH
)

print("Disease model loaded.")


# =========================================================
# LOAD CLASS NAMES
# =========================================================

with open(CLASS_NAMES_PATH, "r") as file:
    class_names = json.load(file)

print(f"Classes: {class_names}")


# =========================================================
# CREATE FEATURE EXTRACTOR
# =========================================================
#
# We remove the final classification layer.
#
# The remaining network produces a feature vector
# representing what the CNN sees in the image.
#

if len(model.layers) < 2:

    raise RuntimeError(
        "Disease model does not contain enough layers "
        "for feature extraction."
    )


# =========================================================
# INITIALIZE MODEL INPUT
# =========================================================
#
# Some Keras Sequential models loaded from .keras files
# do not expose model.input until they have been called.
#

dummy_input = np.zeros(
    (
        1,
        config.IMAGE_HEIGHT,
        config.IMAGE_WIDTH,
        3
    ),
    dtype=np.float32
)

# Call the model once so Keras creates the input tensor.
model(dummy_input, training=False)


# =========================================================
# CREATE FEATURE EXTRACTOR
# =========================================================

feature_extractor = tf.keras.Model(
    inputs=model.inputs[0],
    outputs=model.layers[-3].output
)

print("Feature extractor ready.")

# =========================================================
# IMAGE PREPROCESSING
# =========================================================

def load_image(image_path):

    image = Image.open(image_path).convert("RGB")

    image = image.resize(IMAGE_SIZE)

    image_array = np.asarray(
        image,
        dtype=np.float32
    )

    # The trained model already contains
    # a Rescaling layer, so keep pixel values
    # in the 0-255 range here.

    image_array = np.expand_dims(
        image_array,
        axis=0
    )

    return image_array

# =========================================================
# NORMALIZE FEATURES
# =========================================================

def normalize_features(features):

    norm = np.linalg.norm(
        features,
        axis=1,
        keepdims=True
    )

    norm = np.maximum(
        norm,
        1e-8
    )

    return features / norm


# =========================================================
# EXTRACT FEATURES
# =========================================================

def extract_features(image_path):

    image = load_image(image_path)

    features = feature_extractor.predict(
        image,
        verbose=0
    )

    features = np.asarray(
        features,
        dtype=np.float32
    )

    # Flatten if necessary
    features = features.reshape(
        features.shape[0],
        -1
    )

    features = normalize_features(
        features
    )

    return features[0]


# =========================================================
# BUILD REFERENCE EMBEDDINGS
# =========================================================

def build_reference_embeddings():

    print()
    print("=" * 55)
    print("Building sugarcane similarity reference database")
    print("=" * 55)

    all_embeddings = []
    all_labels = []

    if not DATASET_DIR.exists():

        raise FileNotFoundError(
            f"Dataset directory not found: {DATASET_DIR}"
        )

    valid_extensions = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp"
    }

    for class_name in class_names:

        # We only want actual sugarcane disease classes.
        #
        # If config/model contains another class later,
        # it can still be handled.
        class_dir = DATASET_DIR / class_name

        if not class_dir.exists():

            print(
                f"Warning: class directory missing: "
                f"{class_dir}"
            )

            continue

        image_files = sorted(
            [
                p for p in class_dir.iterdir()
                if p.suffix.lower()
                in valid_extensions
            ]
        )

        # Limit reference images
        image_files = image_files[
            :MAX_REFERENCE_IMAGES_PER_CLASS
        ]

        print(
            f"{class_name}: "
            f"{len(image_files)} reference images"
        )

        for image_path in image_files:

            try:

                embedding = extract_features(
                    image_path
                )

                all_embeddings.append(
                    embedding
                )

                all_labels.append(
                    class_name
                )

            except Exception as e:

                print(
                    f"Skipping {image_path.name}: {e}"
                )

    if not all_embeddings:

        raise RuntimeError(
            "No reference embeddings could be created."
        )

    embeddings = np.asarray(
        all_embeddings,
        dtype=np.float32
    )

    labels = np.asarray(
        all_labels
    )

    EMBEDDING_CACHE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    np.savez_compressed(
        EMBEDDING_CACHE,
        embeddings=embeddings,
        labels=labels
    )

    print(
        f"Reference database created: "
        f"{len(embeddings)} images"
    )

    print(
        f"Saved to: {EMBEDDING_CACHE}"
    )

    print("=" * 55)

    return embeddings, labels


# =========================================================
# LOAD REFERENCE EMBEDDINGS
# =========================================================

def load_reference_embeddings():

    if not EMBEDDING_CACHE.exists():

        return build_reference_embeddings()

    try:

        data = np.load(
            EMBEDDING_CACHE,
            allow_pickle=True
        )

        embeddings = data["embeddings"]

        labels = data["labels"]

        print(
            f"Loaded {len(embeddings)} "
            f"sugarcane reference embeddings."
        )

        return embeddings, labels

    except Exception as e:

        print(
            f"Embedding cache error: {e}"
        )

        print(
            "Rebuilding reference database..."
        )

        return build_reference_embeddings()


reference_embeddings, reference_labels = (
    load_reference_embeddings()
)


# =========================================================
# SIMILARITY CALCULATION
# =========================================================

def calculate_similarity(image_path):

    query_embedding = extract_features(
        image_path
    )

    # Because both vectors are normalized,
    # dot product = cosine similarity.
    similarities = np.dot(
        reference_embeddings,
        query_embedding
    )

    best_index = int(
        np.argmax(similarities)
    )

    best_similarity = float(
        similarities[best_index]
    )

    best_class = str(
        reference_labels[best_index]
    )

    return best_similarity, best_class


# =========================================================
# SUGARCANE VALIDATION GATE
# =========================================================

def validate_sugarcane_image(image_path):

    similarity, closest_class = (
        calculate_similarity(image_path)
    )

    print(
        f"Similarity: {similarity * 100:.2f}%"
    )

    print(
        f"Closest reference class: {closest_class}"
    )

    if similarity < SIMILARITY_THRESHOLD:

        print(
            "Similarity gate: REJECTED"
        )

        return False, similarity

    print(
        "Similarity gate: ACCEPTED"
    )

    return True, similarity


# =========================================================
# DISEASE PREDICTION
# =========================================================

def predict_disease(image_path):

    image = load_image(
        image_path
    )

    predictions = model.predict(
        image,
        verbose=0
    )[0]

    class_index = int(
        np.argmax(predictions)
    )

    confidence = float(
        predictions[class_index] * 100
    )

    disease = class_names[
        class_index
    ]

    return disease, confidence


# =========================================================
# SAVE RESULT
# =========================================================

def save_result(
    image_path,
    disease,
    confidence,
    similarity,
    valid_sugarcane
):

    result = {

        "image": str(image_path),

        "disease": disease,

        "confidence": round(
            confidence,
            2
        ),

        "similarity": round(
            similarity * 100,
            2
        ),

        "sugarcane_detected":
            valid_sugarcane,

        "timestamp":
            time.strftime(
                "%Y-%m-%dT%H:%M:%S"
            )
    }

    RESULT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_file = RESULT_FILE.with_suffix(
        ".json.tmp"
    )

    with open(temp_file, "w") as file:

        json.dump(
            result,
            file,
            indent=4
        )

    temp_file.replace(
        RESULT_FILE
    )

    return result


# =========================================================
# RUN DETECTION
# =========================================================

def run_detection():

    if not LATEST_IMAGE.exists():

        print(
            "Waiting for camera image..."
        )

        return

    print()
    print("=" * 55)
    print("NEW IMAGE DETECTED")
    print("=" * 55)

    print(
        f"Image: {LATEST_IMAGE}"
    )


    # -----------------------------------------------------
    # STEP 1: SIMILARITY GATE
    # -----------------------------------------------------

    valid_sugarcane, similarity = (
        validate_sugarcane_image(
            LATEST_IMAGE
        )
    )


    # -----------------------------------------------------
    # STEP 2: REJECT NON-SUGARCANE IMAGE
    # -----------------------------------------------------

    if not valid_sugarcane:

        print()
        print(
            "RESULT: Image does not sufficiently "
            "match the sugarcane reference dataset."
        )

        print(
            "Disease prediction skipped."
        )

        save_result(
            LATEST_IMAGE,
            "not_sugarcane",
            0.0,
            similarity,
            False
        )

        return


    # -----------------------------------------------------
    # STEP 3: NORMAL DISEASE CLASSIFICATION
    # -----------------------------------------------------

    disease, confidence = predict_disease(
        LATEST_IMAGE
    )

    print(
        f"Disease: {disease}"
    )

    print(
        f"Confidence: {confidence:.2f}%"
    )


    # -----------------------------------------------------
    # STEP 4: CONFIDENCE CHECK
    # -----------------------------------------------------

    if confidence < CONFIDENCE_THRESHOLD:

        disease = "uncertain"

        print(
            "Confidence below threshold."
        )


    # -----------------------------------------------------
    # STEP 5: SAVE RESULT
    # -----------------------------------------------------

    save_result(
        LATEST_IMAGE,
        disease,
        confidence,
        similarity,
        True
    )

    print("=" * 55)


# =========================================================
# MAIN LOOP
# =========================================================

def main():

    print()
    print("=" * 55)
    print("CaneVision Sugarcane Disease Detection")
    print("=" * 55)

    print(
        f"Monitoring image:"
    )

    print(
        LATEST_IMAGE
    )

    print(
        f"Similarity threshold: "
        f"{SIMILARITY_THRESHOLD:.2f}"
    )

    print("=" * 55)

    last_modified_time = None

    while True:

        try:

            if LATEST_IMAGE.exists():

                current_modified_time = (
                    LATEST_IMAGE.stat().st_mtime
                )

                if (
                    last_modified_time is None
                    or current_modified_time
                    != last_modified_time
                ):

                    run_detection()

                    last_modified_time = (
                        current_modified_time
                    )

            time.sleep(5)

        except KeyboardInterrupt:

            print(
                "\nDisease detection stopped."
            )

            break

        except Exception as e:

            print(
                f"Disease detection error: {e}"
            )

            time.sleep(5)


# =========================================================
# START
# =========================================================

if __name__ == "__main__":
    main()
