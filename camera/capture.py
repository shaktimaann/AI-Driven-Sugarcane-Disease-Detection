"""
CaneVision Raspberry Pi Camera

Purpose:
- Start Raspberry Pi Camera
- Capture one image immediately
- Save it as static/latest.jpg
- Wait 4 hours
- Capture the next image
- Repeat continuously

Hardware:
- Raspberry Pi 4B
- Raspberry Pi Camera
"""

import time
import logging
import sys
import os
from pathlib import Path

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import config

from picamera2 import Picamera2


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
# CAMERA INTERVAL
# ============================================================

CAPTURE_INTERVAL = 4 * 60 * 60   # 4 hours


# ============================================================
# CAMERA CLASS
# ============================================================

class RaspberryPiCamera:
    """Control the Raspberry Pi camera."""

    def __init__(self):

        self.camera = None

        try:

            self.camera = Picamera2()

            camera_config = self.camera.create_still_configuration(
                main={
                    "size": (
                        config.CAMERA_WIDTH,
                        config.CAMERA_HEIGHT
                    )
                }
            )

            self.camera.configure(camera_config)

            logger.info(
                "Camera initialized successfully."
            )

        except Exception as error:

            logger.error(
                "Camera initialization failed: %s",
                error
            )

            raise

    # --------------------------------------------------------
    # START CAMERA
    # --------------------------------------------------------

    def start(self):

        if self.camera is None:
            raise RuntimeError(
                "Camera is not initialized."
            )

        self.camera.start()

        # Allow camera sensor to stabilize.
        time.sleep(2)

        logger.info(
            "Camera started."
        )

    # --------------------------------------------------------
    # CAPTURE IMAGE
    # --------------------------------------------------------

    def capture_image(self, output_path=None):

        if self.camera is None:
            raise RuntimeError(
                "Camera is not initialized."
            )

        if output_path is None:
            output_path = config.LATEST_IMAGE_PATH

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        try:

            self.camera.capture_file(
                str(output_path)
            )

            logger.info(
                "New image captured: %s",
                output_path
            )

            return output_path

        except Exception as error:

            logger.error(
                "Image capture failed: %s",
                error
            )

            raise

    # --------------------------------------------------------
    # STOP CAMERA
    # --------------------------------------------------------

    def stop(self):

        if self.camera is not None:

            try:

                self.camera.stop()

                logger.info(
                    "Camera stopped."
                )

            except Exception as error:

                logger.error(
                    "Camera stop error: %s",
                    error
                )


# ============================================================
# CONTINUOUS CAMERA LOOP
# ============================================================

def main():

    print("========================================")
    print(" CaneVision Camera System")
    print("========================================")
    print(
        f"Capture interval: {CAPTURE_INTERVAL // 3600} hours"
    )
    print(
        f"Image path: {config.LATEST_IMAGE_PATH}"
    )
    print()

    camera = None

    try:

        camera = RaspberryPiCamera()

        camera.start()

        logger.info(
            "Camera monitoring started."
        )

        while True:

            # ------------------------------------------------
            # Capture current image
            # ------------------------------------------------

            image_path = camera.capture_image()

            print()
            print("New crop image captured.")
            print(f"Image: {image_path}")
            print(
                "Next capture in 4 hours."
            )
            print()

            # ------------------------------------------------
            # Wait 4 hours
            # ------------------------------------------------

            time.sleep(
                CAPTURE_INTERVAL
            )

    except KeyboardInterrupt:

        logger.info(
            "Camera interrupted by user."
        )

    except Exception as error:

        logger.error(
            "Camera system failed: %s",
            error
        )

    finally:

        if camera is not None:
            camera.stop()

        logger.info(
            "Camera system stopped."
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
