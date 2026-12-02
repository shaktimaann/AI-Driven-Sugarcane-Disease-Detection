"""
AI-Driven Precision Farming System
Disease Detection Module

Flow:
Raspberry Pi Camera
        ↓
Latest captured image
        ↓
Disease CNN Model
        ↓
Disease + Confidence
        ↓
Save result for AI Agent / Dashboard
"""

from pathlib import Path
import json
import time

import config

import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image


# ============================================================
# PROJECT PATH
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# ============================================================
# PATHS
# ============================================================

MODEL_PATH = (
    BASE_DIR
    / "disease"
    / "model"
    / "sugarcane_disease_model.keras"
)

CLASS_NAMES_PATH = (
    BASE_DIR
    / "disease"
    / "model"
    / "class_names.json"
)

#camera and image path
LATEST_IMAGE = config.LATEST_IMAGE_PATH
CAPTURE_DIR = config.CAPTURED_IMAGE_DIR
# Disease result file
RESULT_FILE = BASE_DIR / "disease" / "disease_result.json"


# ============================================================
# SETTINGS
# ============================================================

IMAGE_SIZE = (224, 224)

# Minimum confidence required
CONFIDENCE_THRESHOLD = config.DISEASE_CONFIDENCE_THRESHOLD


# ============================================================
# LOAD CLASS NAMES
# ============================================================

def load_class_names():

    with open(CLASS_NAMES_PATH, "r") as file:
        class_names = json.load(file)

    if isinstance(class_names, dict):

        class_names = {
            int(key): value
            for key, value in class_names.items()
        }

        class_names = [
            class_names[index]
            for index in sorted(class_names)
        ]

    return class_names


# ============================================================
# LOAD MODEL
# ============================================================

print("Loading disease model...")

model = load_model(MODEL_PATH)

class_names = load_class_names()

print("Disease model loaded successfully.")


# ============================================================
# FIND LATEST CAMERA IMAGE
# ============================================================

def get_latest_image():

    # First check fixed latest image
    if LATEST_IMAGE.exists():
        return LATEST_IMAGE

    # If latest.jpg does not exist,
    # search captured folder
    if CAPTURE_DIR.exists():

        images = list(CAPTURE_DIR.glob("*.jpg"))

        images += list(CAPTURE_DIR.glob("*.jpeg"))

        images += list(CAPTURE_DIR.glob("*.png"))

        if images:

            latest_image = max(
                images,
                key=lambda file: file.stat().st_mtime
            )

            return latest_image

    return None


# ============================================================
# PREDICT DISEASE
# ============================================================

def detect_disease(image_path):

    img = image.load_img(
        image_path,
        target_size=IMAGE_SIZE
    )

    img_array = image.img_to_array(img)

    img_array = np.expand_dims(
        img_array,
        axis=0
    )

    img_array = img_array / 255.0

    predictions = model.predict(
        img_array,
        verbose=0
    )

    predicted_index = int(
        np.argmax(predictions[0])
    )

    confidence = float(
        predictions[0][predicted_index] * 100
    )

    disease = class_names[predicted_index]

    # Low confidence handling
    if confidence < CONFIDENCE_THRESHOLD:

        disease_status = "uncertain"

    else:

        disease_status = disease

    return disease_status, confidence


# ============================================================
# SAVE RESULT
# ============================================================

def save_result(
    image_path,
    disease,
    confidence
):

    result = {

        "image": str(image_path),

        "disease": disease,

        "confidence": round(
            confidence,
            2
        ),

        "timestamp": time.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }

    with open(
        RESULT_FILE,
        "w"
    ) as file:

        json.dump(
            result,
            file,
            indent=4
        )


# ============================================================
# MAIN DETECTION
# ============================================================

def run_detection():

    image_path = get_latest_image()

    if image_path is None:

        print("No camera image found.")

        return None

    print()
    print("==============================")
    print("   DISEASE DETECTION")
    print("==============================")

    print(
        f"Camera Image : {image_path.name}"
    )

    disease, confidence = detect_disease(
        image_path
    )

    print(
        f"Disease      : {disease}"
    )

    print(
        f"Confidence   : {confidence:.2f}%"
    )

    print("==============================")

    save_result(
        image_path,
        disease,
        confidence
    )

    return disease, confidence


# ============================================================
# CONTINUOUS DETECTION
# ============================================================

if __name__ == "__main__":

    print()
    print("Starting automatic disease detection...")
    print("Waiting for camera images...")
    print()

    last_image_time = None

    while True:

        image_path = get_latest_image()

        if image_path is not None:

            current_image_time = (
                image_path.stat().st_mtime
            )

            # Detect only when a new image arrives
            if current_image_time != last_image_time:

                run_detection()

                last_image_time = (
                    current_image_time
                )

        time.sleep(5)
