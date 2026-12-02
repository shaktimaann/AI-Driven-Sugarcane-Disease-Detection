import json
import time
from pathlib import Path

import joblib
import pandas as pd

import config


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DISEASE_RESULT_FILE = BASE_DIR / "disease" / "disease_result.json"

AGENT_MODEL_PATH = config.AGENT_MODEL_PATH

SYSTEM_STATUS_FILE = config.SYSTEM_STATUS_FILE


# =========================================================
# LOAD DISEASE RESULT
# =========================================================

def load_disease_result():

    if not DISEASE_RESULT_FILE.exists():
        return None

    try:
        with open(DISEASE_RESULT_FILE, "r") as file:
            return json.load(file)

    except Exception as e:
        print(f"Error reading disease result: {e}")
        return None


# =========================================================
# LOAD CURRENT MOISTURE
# =========================================================

def load_moisture():

    if not SYSTEM_STATUS_FILE.exists():
        return None

    try:

        with open(SYSTEM_STATUS_FILE, "r") as file:
            status = json.load(file)

        moisture = (
            status
            .get("ai_agent", {})
            .get("soil_moisture")
        )

        return moisture

    except Exception as e:

        print(f"Error reading moisture data: {e}")
        return None


# =========================================================
# CREATE CROP CONDITION
# =========================================================

def create_condition(disease, moisture_percent):

    disease = disease.lower()


    # -----------------------------------------------------
    # NON-SUGARCANE
    # -----------------------------------------------------

    if disease == "not_sugarcane":

        return (
            "The captured image does not sufficiently "
            "match the sugarcane reference images."
        )


    # -----------------------------------------------------
    # UNCERTAIN
    # -----------------------------------------------------

    if disease == "uncertain":

        return (
            "Sugarcane disease classification is uncertain."
        )


    # -----------------------------------------------------
    # NO MOISTURE DATA
    # -----------------------------------------------------

    if moisture_percent is None:

        return (
            f"Plant condition detected as {disease}."
        )


    # -----------------------------------------------------
    # HEALTHY
    # -----------------------------------------------------

    if disease == "healthy":

        if moisture_percent < 30:

            return (
                "Plant tissue is healthy but "
                "soil moisture is low."
            )

        elif moisture_percent > 85:

            return (
                "Plant tissue is healthy but "
                "soil moisture is very high."
            )

        else:

            return (
                "Plant tissue is healthy and "
                "soil moisture is suitable."
            )


    # -----------------------------------------------------
    # RED ROT
    # -----------------------------------------------------

    elif disease == "red_rot":

        if moisture_percent < 30:

            return (
                "Red Rot detected with low "
                "soil moisture."
            )

        return (
            "Red Rot detected in sugarcane."
        )


    # -----------------------------------------------------
    # RUST
    # -----------------------------------------------------

    elif disease == "rust":

        if moisture_percent > 80:

            return (
                "Rust detected with high "
                "soil moisture."
            )

        return (
            "Rust detected in sugarcane."
        )


    return (
        f"Crop condition detected as {disease}."
    )

# =========================================================
# LOAD AI AGENT MODEL
# =========================================================

def load_agent_model():

    if not AGENT_MODEL_PATH.exists():

        print(
            f"AI agent model not found: {AGENT_MODEL_PATH}"
        )

        return None

    try:

        return joblib.load(AGENT_MODEL_PATH)

    except Exception as e:

        print(f"Error loading AI agent model: {e}")
        return None


# =========================================================
# GET AI RECOMMENDATION
# =========================================================

def get_recommendation(
    model,
    disease,
    moisture_percent,
    condition
):

    # -----------------------------------------------------
    # NON-SUGARCANE IMAGE
    # -----------------------------------------------------

    if disease.lower() == "not_sugarcane":

        return (
            "Image does not appear to contain sugarcane. "
            "Please capture a clear image of a sugarcane leaf."
        )


    # -----------------------------------------------------
    # UNCERTAIN RESULT
    # -----------------------------------------------------

    if disease.lower() == "uncertain":

        return (
            "Disease prediction is uncertain. "
            "Capture another clear sugarcane image "
            "for reliable analysis."
        )


    # -----------------------------------------------------
    # AI AGENT MODEL
    # -----------------------------------------------------

    if model is None:

        return "AI agent model unavailable."


    try:

        input_data = pd.DataFrame([
            {
                "Disease": disease,
                "Moisture": moisture_percent,
                "Condition": condition
            }
        ])

        prediction = model.predict(
            input_data
        )

        return str(prediction[0])

    except Exception as e:

        print(
            f"AI recommendation error: {e}"
        )

        return (
            "Unable to generate recommendation."
        )

# =========================================================
# UPDATE SYSTEM STATUS
# =========================================================

def update_system_status(data):

    status = {}

    if SYSTEM_STATUS_FILE.exists():

        try:

            with open(SYSTEM_STATUS_FILE, "r") as file:
                status = json.load(file)

        except Exception:
            status = {}

    status["ai_agent"] = data

    temp_file = SYSTEM_STATUS_FILE.with_suffix(".json.tmp")

    try:

        with open(temp_file, "w") as file:

            json.dump(
                status,
                file,
                indent=4
            )

        temp_file.replace(SYSTEM_STATUS_FILE)

    except Exception as e:

        print(f"Error updating system status: {e}")


# =========================================================
# RUN AI AGENT
# =========================================================

def run_ai_agent():

    disease_result = load_disease_result()

    if disease_result is None:

        print("Waiting for disease detection result...")
        return

    disease = disease_result.get(
        "disease",
        "unknown"
    )

    confidence = float(
        disease_result.get(
            "confidence",
            0.0
        )
    )

    moisture = load_moisture()

    moisture_percent = None

    if moisture:

        moisture_percent = moisture.get(
            "moisture_percent"
        )

        if moisture_percent is not None:
            moisture_percent = float(moisture_percent)

    condition = create_condition(
        disease,
        moisture_percent
    )

    model = load_agent_model()

    action = get_recommendation(
        model,
        disease,
        moisture_percent,
        condition
    )

    result = {

        "timestamp": time.strftime(
            "%Y-%m-%dT%H:%M:%S"
        ),

        "disease": disease,

        "confidence": round(
            confidence,
            2
        ),

        "confidence_status":
            "CONFIDENT"
            if confidence >= config.CONDITION_DISEASE_CONFIDENCE
            else "LOW_CONFIDENCE",

        "soil_moisture": moisture,

        "condition": condition,

        "action": action
    }

    update_system_status(result)

    print()
    print("=" * 40)
    print("AI AGENT RESULT")
    print("=" * 40)
    print(f"Disease    : {disease}")
    print(f"Confidence : {confidence:.2f}%")
    print(f"Moisture   : {moisture_percent}")
    print(f"Condition  : {condition}")
    print(f"Action     : {action}")
    print("=" * 40)


# =========================================================
# CONTINUOUS MONITORING
# =========================================================

def main():

    print("=" * 50)
    print("CaneVision Local AI Agent")
    print("=" * 50)

    last_disease_timestamp = None

    while True:

        disease_result = load_disease_result()

        if disease_result:

            current_timestamp = disease_result.get(
                "timestamp"
            )

            if current_timestamp != last_disease_timestamp:

                run_ai_agent()

                last_disease_timestamp = current_timestamp

        time.sleep(5)


# =========================================================
# START
# =========================================================

if __name__ == "__main__":
    main()
