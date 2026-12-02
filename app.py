"""
Flask Dashboard Backend
AI-Driven Precision Farming System

This application provides:
    - Main dashboard page
    - Latest system status
    - Latest captured image
    - Soil moisture history
    - Camera status
"""

import csv
import json
import logging
from datetime import datetime

from flask import Flask, jsonify, render_template, send_from_directory

import config


# =========================================================
# FLASK APPLICATION
# =========================================================

app = Flask(__name__)


# =========================================================
# LOGGING
# =========================================================

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# =========================================================
# LOAD SYSTEM STATUS
# =========================================================

def load_system_status():
    """
    Load the latest data from system_status.json.

    Returns:
        dict: System status data.
    """

    if not config.SYSTEM_STATUS_FILE.exists():

        return {}

    try:

        with open(
            config.SYSTEM_STATUS_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except json.JSONDecodeError:

        logger.error(
            "system_status.json contains invalid JSON."
        )

        return {}

    except Exception as error:

        logger.error(
            "Could not read system status: %s",
            error
        )

        return {}


# =========================================================
# LOAD MOISTURE HISTORY
# =========================================================

def load_moisture_history():
    """
    Load soil moisture history from CSV.

    Returns:
        list: Moisture history records.
    """

    history = []

    if not config.MOISTURE_HISTORY_FILE.exists():

        return history

    try:

        with open(
            config.MOISTURE_HISTORY_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                try:

                    history.append(
                        {
                            "timestamp": row["timestamp"],
                            "raw_value": float(
                                row["raw_value"]
                            ),
                            "voltage": float(
                                row["voltage"]
                            ),
                            "moisture_percent": float(
                                row["moisture_percent"]
                            )
                        }
                    )

                except (
                    ValueError,
                    KeyError
                ):

                    continue

    except Exception as error:

        logger.error(
            "Could not read moisture history: %s",
            error
        )

    return history


# =========================================================
# MAIN DASHBOARD
# =========================================================

@app.route("/")
def dashboard():
    """
    Display the main dashboard.
    """

    return render_template(
        "index.html"
    )


# =========================================================
# SYSTEM STATUS API
# =========================================================

@app.route("/data")
def system_data():
    """
    Return the complete current system status.

    This endpoint is used by the dashboard JavaScript.
    """

    data = load_system_status()

    return jsonify(data)


# =========================================================
# MOISTURE HISTORY API
# =========================================================

@app.route("/moisture-history")
def moisture_history():
    """
    Return soil moisture history for the dashboard graph.
    """

    history = load_moisture_history()

    return jsonify(
        {
            "history": history
        }
    )


# =========================================================
# LATEST IMAGE
# =========================================================

@app.route("/latest-image")
def latest_image():
    """
    Return the latest captured sugarcane image.
    """

    if not config.LATEST_IMAGE_PATH.exists():

        return jsonify(
            {
                "status": "NOT_AVAILABLE",
                "message": "Latest image not available."
            }
        ), 404

    return send_from_directory(
        config.LATEST_IMAGE_PATH.parent,
        config.LATEST_IMAGE_PATH.name
    )


# =========================================================
# CAMERA STATUS
# =========================================================

@app.route("/camera-status")
def camera_status():
    """
    Check whether the latest camera image exists.
    """

    exists = config.LATEST_IMAGE_PATH.exists()

    if exists:

        modified_time = datetime.fromtimestamp(
            config.LATEST_IMAGE_PATH.stat().st_mtime
        ).isoformat()

        return jsonify(
            {
                "status": "ONLINE",
                "latest_image": True,
                "last_image_time": modified_time
            }
        )

    return jsonify(
        {
            "status": "OFFLINE",
            "latest_image": False,
            "last_image_time": None
        }
    )


# =========================================================
# HEALTH CHECK
# =========================================================

@app.route("/health")
def health():
    """
    Simple application health check.
    """

    return jsonify(
        {
            "status": "OK",
            "application": "AI-Driven Precision Farming System"
        }
    )


# =========================================================
# ERROR HANDLERS
# =========================================================

@app.errorhandler(404)
def page_not_found(error):

    return jsonify(
        {
            "error": "Page not found"
        }
    ), 404


@app.errorhandler(500)
def internal_server_error(error):

    logger.error(
        "Internal server error: %s",
        error
    )

    return jsonify(
        {
            "error": "Internal server error"
        }
    ), 500


# =========================================================
# START APPLICATION
# =========================================================

if __name__ == "__main__":

    logger.info(
        "Starting Sugarcane Precision Farming Dashboard..."
    )

    logger.info(
        "Dashboard URL: http://127.0.0.1:%s",
        config.FLASK_PORT
    )

    app.run(
        host=config.FLASK_HOST,
        port=config.FLASK_PORT,
        debug=config.FLASK_DEBUG
    )
