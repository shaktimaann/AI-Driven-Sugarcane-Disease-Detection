import sys
import json
from pathlib import Path

import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image

import config


# ============================================================
# CHECK IMAGE ARGUMENT
# ============================================================

if len(sys.argv) < 2:
    print("Usage:")
    print('python -m disease.predict "path/to/image.jpeg"')
    sys.exit(1)


image_path = Path(sys.argv[1])


if not image_path.exists():
    print(f"Image not found: {image_path}")
    sys.exit(1)


# ============================================================
# MODEL PATH
# ============================================================

model_path = config.DISEASE_MODEL_DIR / "sugarcane_disease_model.keras"

if not model_path.exists():
    print(f"Model not found: {model_path}")
    sys.exit(1)


# ============================================================
# CLASS NAMES
# ============================================================

class_names_path = (
    config.DISEASE_MODEL_DIR / "class_names.json"
)

if class_names_path.exists():

    with open(
        class_names_path,
        "r",
        encoding="utf-8"
    ) as file:

        CLASS_NAMES = json.load(file)

else:

    CLASS_NAMES = [
        "healthy",
        "red_rot",
        "rust"
    ]


# ============================================================
# LOAD MODEL
# ============================================================

print("Loading disease model...")

model = load_model(model_path)


# ============================================================
# LOAD IMAGE
# ============================================================

img = image.load_img(
    image_path,
    target_size=(224, 224)
)

img_array = image.img_to_array(img)

# IMPORTANT:
# Do NOT divide by 255 here.
#
# The trained model already contains:
#
# layers.Rescaling(1.0 / 255.0)

img_array = np.expand_dims(
    img_array,
    axis=0
)


# ============================================================
# PREDICTION
# ============================================================

prediction = model.predict(
    img_array,
    verbose=0
)

predicted_index = np.argmax(
    prediction[0]
)

confidence = (
    float(prediction[0][predicted_index])
    * 100
)

disease = CLASS_NAMES[predicted_index]


# ============================================================
# DISPLAY RESULT
# ============================================================

print()
print("==============================")
print("   DISEASE PREDICTION")
print("==============================")
print(f"Image      : {image_path.name}")
print(f"Disease    : {disease}")
print(f"Confidence : {confidence:.2f}%")
print("==============================")