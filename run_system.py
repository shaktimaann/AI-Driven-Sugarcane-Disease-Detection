import logging
import signal
import subprocess
import sys
import time
from pathlib import Path

import config


# =========================================================
# LOGGING
# =========================================================

config.LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


# =========================================================
# PATHS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent
PYTHON = sys.executable

processes = {}


# =========================================================
# START PROCESS
# =========================================================

def start_process(name, command):

    logger.info(f"Starting {name}...")

    try:
        process = subprocess.Popen(
            command,
            cwd=BASE_DIR
        )

        processes[name] = process

        logger.info(
            f"{name} started successfully. PID: {process.pid}"
        )

    except Exception as e:
        logger.error(
            f"Failed to start {name}: {e}"
        )


# =========================================================
# STOP ALL PROCESSES
# =========================================================

def stop_all_processes():

    logger.info("Stopping all system processes...")

    for name, process in list(processes.items()):

        if process.poll() is None:

            logger.info(
                f"Stopping {name} (PID {process.pid})"
            )

            process.terminate()

            try:
                process.wait(timeout=5)

            except subprocess.TimeoutExpired:

                logger.warning(
                    f"{name} did not stop. Killing process."
                )

                process.kill()

    processes.clear()

    logger.info("All processes stopped.")


# =========================================================
# SHUTDOWN HANDLER
# =========================================================

def shutdown_handler(signum, frame):

    logger.info("Shutdown signal received.")

    stop_all_processes()

    sys.exit(0)


signal.signal(signal.SIGINT, shutdown_handler)
signal.signal(signal.SIGTERM, shutdown_handler)


# =========================================================
# MAIN SYSTEM
# =========================================================

def main():

    logger.info("=" * 50)
    logger.info("Starting CaneVision AI Precision Farming System")
    logger.info("=" * 50)


    # -----------------------------------------------------
    # 1. FLASK DASHBOARD
    # -----------------------------------------------------

    start_process(
        "Flask Dashboard",
        [PYTHON, "app.py"]
    )

    time.sleep(2)


    # -----------------------------------------------------
    # 2. SOIL MOISTURE SENSOR
    # -----------------------------------------------------

    start_process(
        "Soil Moisture Sensor",
        [PYTHON, "moisture/moisture.py"]
    )


    # -----------------------------------------------------
    # 3. CAMERA
    # -----------------------------------------------------

    start_process(
        "Camera",
        [PYTHON, "camera/capture.py"]
    )


    # -----------------------------------------------------
    # 4. WEATHER
    # -----------------------------------------------------

    start_process(
        "Weather",
        [PYTHON, "-m", "weather.weather"]
    )


    # -----------------------------------------------------
    # 5. DISEASE DETECTION
    # -----------------------------------------------------
    #
    # IMPORTANT:
    # disease_detection.py contains a continuous
    # monitoring loop.
    #
    # Therefore we MUST use start_process()
    # instead of subprocess.run().
    #

    start_process(
    "Disease Detection",
    [PYTHON, "-m", "disease.disease_detection"]
    )

    # -----------------------------------------------------
    # 6. AI AGENT
    # -----------------------------------------------------

    start_process(
    "AI Agent",
    [PYTHON, "-m", "ai.ai_agent"]
    )


    # -----------------------------------------------------
    # 7. CROP YIELD OPTIMIZATION
    # -----------------------------------------------------

    start_process(
    "Yield Optimization",
    [PYTHON, "-m", "yield_optimization.yield_optimizer"]
    )

    # -----------------------------------------------------
    # SYSTEM RUNNING
    # -----------------------------------------------------

    logger.info("=" * 50)
    logger.info("All continuous services started.")
    logger.info("=" * 50)

    logger.info("Camera       : Every 4 hours")
    logger.info("Moisture     : Every 10 seconds")
    logger.info("Weather      : Every 15 minutes")
    logger.info("Disease AI   : Continuous monitoring")
    logger.info("AI Agent     : Continuous monitoring")
    logger.info("Yield Optim. : Continuous monitoring")
    logger.info("Dashboard    : Flask")
    logger.info("=" * 50)


    # -----------------------------------------------------
    # MONITOR CHILD PROCESSES
    # -----------------------------------------------------

    while True:

        time.sleep(5)

        for name, process in list(processes.items()):

            return_code = process.poll()

            if return_code is not None:

                logger.warning(
                    f"{name} stopped unexpectedly "
                    f"with exit code {return_code}"
                )

                del processes[name]


# =========================================================
# PROGRAM ENTRY
# =========================================================

if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:

        logger.info("Keyboard interrupt received.")

    finally:

        stop_all_processes()

        logger.info(
            "CaneVision AI Precision Farming System stopped."
        )
