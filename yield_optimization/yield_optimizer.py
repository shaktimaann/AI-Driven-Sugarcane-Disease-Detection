import json
import time
from pathlib import Path

import config


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

SYSTEM_STATUS_FILE = config.SYSTEM_STATUS_FILE


# =========================================================
# LOAD SYSTEM STATUS
# =========================================================

def load_status():

    if not SYSTEM_STATUS_FILE.exists():
        return {}

    try:
        with open(SYSTEM_STATUS_FILE, "r") as file:
            return json.load(file)

    except Exception as e:
        print(f"Error reading system status: {e}")
        return {}


# =========================================================
# CROP YIELD OPTIMIZATION LOGIC
# =========================================================

def optimize_crop(disease, confidence, moisture):

    disease = str(disease).lower()

    try:
        confidence = float(confidence)
    except:
        confidence = 0.0

    try:
        moisture = float(moisture)
    except:
        moisture = 0.0


    # -----------------------------------------------------
    # LOW CONFIDENCE
    # -----------------------------------------------------

    if confidence < config.CONDITION_DISEASE_CONFIDENCE:

        return {
            "status": "MONITOR",
            "condition": (
                "Disease prediction confidence is low. "
                "Additional monitoring is recommended."
            ),
            "recommended_action": (
                "Capture another crop image and continue "
                "monitoring soil moisture."
            )
        }


    # -----------------------------------------------------
    # HEALTHY CROP
    # -----------------------------------------------------

    if disease == "healthy":

        if moisture < config.MODERATE_MOISTURE_MIN:

            return {
                "status": "ATTENTION",
                "condition": (
                    "Crop appears healthy but soil moisture "
                    "is below the desired range."
                ),
                "recommended_action": (
                    "Irrigation may be required. "
                    "Increase soil moisture gradually "
                    "and continue monitoring."
                )
            }

        elif moisture > config.GOOD_MOISTURE_MAX:

            return {
                "status": "ATTENTION",
                "condition": (
                    "Crop appears healthy but soil moisture "
                    "is above the desired range."
                ),
                "recommended_action": (
                    "Avoid unnecessary irrigation and "
                    "continue monitoring soil moisture."
                )
            }

        else:

            return {
                "status": "OPTIMAL",
                "condition": (
                    "Crop appears healthy and soil moisture "
                    "is within the suitable range."
                ),
                "recommended_action": (
                    "Maintain current irrigation conditions "
                    "and continue regular crop monitoring."
                )
            }


    # -----------------------------------------------------
    # RED ROT
    # -----------------------------------------------------

    if disease == "red_rot":

        if moisture > config.GOOD_MOISTURE_MAX:

            return {
                "status": "CRITICAL",
                "condition": (
                    "Red Rot detected with excessive "
                    "soil moisture."
                ),
                "recommended_action": (
                    "Avoid excess irrigation, improve "
                    "field drainage and follow the "
                    "recommended disease-management action."
                )
            }

        else:

            return {
                "status": "ATTENTION",
                "condition": (
                    "Red Rot detected in the sugarcane crop."
                ),
                "recommended_action": (
                    "Follow the AI Agent disease-management "
                    "recommendation and continue monitoring "
                    "affected plants."
                )
            }


    # -----------------------------------------------------
    # RUST
    # -----------------------------------------------------

    if disease == "rust":

        if moisture > config.GOOD_MOISTURE_MAX:

            return {
                "status": "CRITICAL",
                "condition": (
                    "Rust detected with high soil moisture."
                ),
                "recommended_action": (
                    "Avoid excessive irrigation and improve "
                    "field ventilation and moisture management."
                )
            }

        else:

            return {
                "status": "ATTENTION",
                "condition": (
                    "Rust detected in the sugarcane crop."
                ),
                "recommended_action": (
                    "Follow the AI Agent disease-management "
                    "recommendation and continue crop monitoring."
                )
            }


    # -----------------------------------------------------
    # UNKNOWN
    # -----------------------------------------------------

    return {
        "status": "MONITOR",
        "condition": (
            "Crop condition could not be confidently classified."
        ),
        "recommended_action": (
            "Continue monitoring the crop and capture "
            "another image."
        )
    }


# =========================================================
# UPDATE STATUS FILE
# =========================================================

def update_status(optimization):

    status = load_status()

    status["yield_optimization"] = optimization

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

        print(f"Error updating optimization status: {e}")


# =========================================================
# RUN OPTIMIZATION
# =========================================================

def run_optimizer():

    status = load_status()

    ai_agent = status.get("ai_agent", {})

    if not ai_agent:

        print("Waiting for AI Agent result...")
        return None

    disease = ai_agent.get(
        "disease",
        "unknown"
    )

    confidence = ai_agent.get(
        "confidence",
        0
    )

    moisture_data = ai_agent.get(
        "soil_moisture",
        {}
    )

    moisture = moisture_data.get(
        "moisture_percent",
        0
    )

    optimization = optimize_crop(
        disease,
        confidence,
        moisture
    )

    optimization["timestamp"] = time.strftime(
        "%Y-%m-%dT%H:%M:%S"
    )

    update_status(optimization)

    print()
    print("=" * 45)
    print("CROP YIELD OPTIMIZATION")
    print("=" * 45)
    print(f"Disease    : {disease}")
    print(f"Confidence : {confidence}%")
    print(f"Moisture   : {moisture}%")
    print(f"Status     : {optimization['status']}")
    print(f"Condition  : {optimization['condition']}")
    print(
        f"Action     : {optimization['recommended_action']}"
    )
    print("=" * 45)

    return optimization


# =========================================================
# CONTINUOUS MONITORING
# =========================================================

def main():

    print("=" * 50)
    print("CaneVision Crop Yield Optimization")
    print("=" * 50)

    last_timestamp = None

    while True:

        status = load_status()

        ai_agent = status.get(
            "ai_agent",
            {}
        )

        current_timestamp = ai_agent.get(
            "timestamp"
        )

        if (
            current_timestamp
            and current_timestamp != last_timestamp
        ):

            run_optimizer()

            last_timestamp = current_timestamp

        time.sleep(5)


# =========================================================
# START
# =========================================================

if __name__ == "__main__":
    main()
