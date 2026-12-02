"""
Soil Moisture Sensor Module
============================

Hardware:
- SEN0114 Soil Moisture Sensor
- ADS1115 ADC
- Raspberry Pi 4B

Sensor:
- SEN0114 connected to ADS1115 A0

Calibration:
- Dry raw value = config.MOISTURE_DRY_RAW
- Wet raw value = config.MOISTURE_WET_RAW

Main functions:
1. Read soil moisture sensor
2. Convert raw ADC value to moisture percentage
3. Determine LOW / NORMAL status
4. Update data/system_status.json
5. Use atomic JSON writing so the dashboard never reads
   an incomplete JSON file
"""

import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Tuple

import board
from adafruit_ads1x15 import ADS1115
from adafruit_ads1x15 import ads1x15
from adafruit_ads1x15.analog_in import AnalogIn


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


import config


# ============================================================
# DATA FILE PATH
# ============================================================

DATA_DIR = PROJECT_ROOT / "data"

SYSTEM_STATUS_FILE = DATA_DIR / "system_status.json"

# Temporary file used for atomic writing
SYSTEM_STATUS_TEMP_FILE = DATA_DIR / "system_status.json.tmp"


# Create data directory if it does not exist
DATA_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=getattr(
        logging,
        config.LOG_LEVEL
    ),
    format="%(asctime)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# SOIL MOISTURE SENSOR
# ============================================================

class SoilMoistureSensor:
    """
    Read the SEN0114 soil moisture sensor
    using ADS1115 ADC channel A0.
    """

    def __init__(self) -> None:
        """
        Initialize I2C, ADS1115 and analog input.
        """

        self.ads = None
        self.channel = None

        try:

            # ------------------------------------------------
            # Create I2C connection
            # ------------------------------------------------

            i2c = board.I2C()

            # ------------------------------------------------
            # Create ADS1115
            # ------------------------------------------------

            self.ads = ADS1115(
                i2c,
                address=config.ADS1115_I2C_ADDRESS
            )

            # ------------------------------------------------
            # Connect sensor to ADS1115 A0
            # ------------------------------------------------

            self.channel = AnalogIn(
                self.ads,
                ads1x15.Pin.A0
            )

            logger.info(
                "Soil moisture sensor initialized successfully."
            )

        except Exception as error:

            logger.error(
                "Failed to initialize ADS1115: %s",
                error
            )

            raise

    # ========================================================
    # READ RAW ADC VALUE
    # ========================================================

    def read_raw(self) -> int:
        """
        Read raw ADC value.

        Returns:
            Integer raw ADC value.
        """

        if self.channel is None:
            raise RuntimeError(
                "ADS1115 channel is not initialized."
            )

        try:

            return int(
                self.channel.value
            )

        except Exception as error:

            logger.error(
                "Failed to read raw moisture value: %s",
                error
            )

            raise

    # ========================================================
    # READ VOLTAGE
    # ========================================================

    def read_voltage(self) -> float:
        """
        Read sensor voltage.

        Returns:
            Voltage in volts.
        """

        if self.channel is None:
            raise RuntimeError(
                "ADS1115 channel is not initialized."
            )

        try:

            return float(
                self.channel.voltage
            )

        except Exception as error:

            logger.error(
                "Failed to read sensor voltage: %s",
                error
            )

            raise

    # ========================================================
    # RAW VALUE TO MOISTURE %
    # ========================================================

    @staticmethod
    def raw_to_percentage(
        raw_value: float
    ) -> float:
        """
        Convert raw ADC value into soil moisture percentage.

        Calibration values come from config.py.

        Example:

            Dry = 0
            Wet = 16000

        Therefore:

            Raw 0      -> 0%
            Raw 8000   -> 50%
            Raw 16000  -> 100%

        Result is limited to 0-100%.
        """

        dry_value = config.MOISTURE_DRY_RAW

        wet_value = config.MOISTURE_WET_RAW

        # ------------------------------------------------
        # Validate calibration
        # ------------------------------------------------

        if wet_value <= dry_value:

            raise ValueError(
                "Invalid moisture calibration: "
                "wet value must be greater than dry value."
            )

        # ------------------------------------------------
        # Convert raw value to percentage
        # ------------------------------------------------

        moisture = (
            (raw_value - dry_value)
            /
            (wet_value - dry_value)
        ) * 100.0

        # ------------------------------------------------
        # Limit to 0-100%
        # ------------------------------------------------

        moisture = max(
            0.0,
            min(
                100.0,
                moisture
            )
        )

        return round(
            moisture,
            2
        )

    # ========================================================
    # READ COMPLETE MOISTURE DATA
    # ========================================================

    def read_moisture(
        self
    ) -> Tuple[int, float, float]:
        """
        Read:

        - raw ADC value
        - voltage
        - moisture percentage

        Returns:
            raw_value, voltage, moisture_percentage
        """

        raw_value = self.read_raw()

        voltage = self.read_voltage()

        moisture = self.raw_to_percentage(
            raw_value
        )

        return (
            raw_value,
            voltage,
            moisture
        )

    # ========================================================
    # MOISTURE STATUS
    # ========================================================

    @staticmethod
    def get_moisture_status(
        moisture: float
    ) -> str:
        """
        Determine soil moisture status.

        Below configured threshold:
            LOW

        Otherwise:
            NORMAL
        """

        if moisture < config.MOISTURE_LOW_THRESHOLD:

            return "LOW"

        return "NORMAL"


# ============================================================
# ATOMIC SYSTEM STATUS UPDATE
# ============================================================

def update_system_status(
    raw_value: int,
    voltage: float,
    moisture: float,
    status: str
) -> None:
    """
    Update soil moisture inside:

        ai_agent -> soil_moisture

    in:

        data/system_status.json

    The update is atomic:

        1. Read existing JSON
        2. Update only soil moisture
        3. Write complete JSON to temporary file
        4. Flush data
        5. Replace original JSON using os.replace()

    This prevents the Flask dashboard from reading
    incomplete JSON data.
    """

    try:

        # ====================================================
        # STEP 1: READ EXISTING JSON
        # ====================================================

        if SYSTEM_STATUS_FILE.exists():

            try:

                with open(
                    SYSTEM_STATUS_FILE,
                    "r",
                    encoding="utf-8"
                ) as file:

                    system_data = json.load(file)

            except (
                json.JSONDecodeError,
                OSError
            ):

                logger.warning(
                    "Existing system_status.json is invalid. "
                    "Creating a new JSON structure."
                )

                system_data = {}

        else:

            system_data = {}

        # ====================================================
        # STEP 2: MAKE SURE ai_agent EXISTS
        # ====================================================

        if not isinstance(
            system_data.get("ai_agent"),
            dict
        ):

            system_data["ai_agent"] = {}

        # ====================================================
        # STEP 3: UPDATE SOIL MOISTURE
        # ====================================================

        system_data["ai_agent"]["soil_moisture"] = {

            "raw_value": raw_value,

            "voltage": round(
                voltage,
                3
            ),

            "moisture_percent": moisture,

            "status": status,

            "timestamp": datetime.now().isoformat(
                timespec="seconds"
            )
        }

        # ====================================================
        # STEP 4: WRITE TO TEMPORARY FILE
        # ====================================================

        with open(
            SYSTEM_STATUS_TEMP_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                system_data,
                file,
                indent=4,
                ensure_ascii=False
            )

            # Make sure Python has sent all data
            file.flush()

            # Ask operating system to write data to disk
            os.fsync(
                file.fileno()
            )

        # ====================================================
        # STEP 5: ATOMIC REPLACEMENT
        # ====================================================

        os.replace(
            SYSTEM_STATUS_TEMP_FILE,
            SYSTEM_STATUS_FILE
        )

        logger.info(
            "Soil moisture updated: %.2f%% | Status: %s",
            moisture,
            status
        )

    except Exception as error:

        logger.error(
            "Failed to update system_status.json: %s",
            error
        )

        # ====================================================
        # REMOVE TEMPORARY FILE IF SOMETHING FAILED
        # ====================================================

        try:

            if SYSTEM_STATUS_TEMP_FILE.exists():

                SYSTEM_STATUS_TEMP_FILE.unlink()

        except Exception:

            pass


# ============================================================
# MAIN PROGRAM
# ============================================================

def main() -> None:
    """
    Continuously read the soil moisture sensor
    and update system_status.json.
    """

    print()
    print("========================================")
    print(" Sugarcane Soil Moisture Sensor")
    print("========================================")
    print("Sensor : SEN0114")
    print("ADC    : ADS1115")
    print("Channel: A0")
    print()
    print("JSON file:")
    print(SYSTEM_STATUS_FILE)
    print()
    print("Press Ctrl+C to stop.")
    print()

    # ========================================================
    # INITIALIZE SENSOR
    # ========================================================

    try:

        sensor = SoilMoistureSensor()

    except Exception as error:

        print()
        print(
            "ERROR: Could not initialize soil moisture sensor."
        )

        print(
            f"Details: {error}"
        )

        print()
        print("Check:")
        print("1. ADS1115 power")
        print("2. GND connection")
        print("3. SDA connection")
        print("4. SCL connection")
        print("5. I2C is enabled")
        print("6. i2cdetect shows address 0x48")

        return

    # ========================================================
    # CONTINUOUS SENSOR LOOP
    # ========================================================

    try:

        while True:

            # ------------------------------------------------
            # Read sensor
            # ------------------------------------------------

            raw_value, voltage, moisture = (
                sensor.read_moisture()
            )

            # ------------------------------------------------
            # Determine status
            # ------------------------------------------------

            status = sensor.get_moisture_status(
                moisture
            )

            # ------------------------------------------------
            # Show value in terminal
            # ------------------------------------------------

            print(
                f"Raw: {raw_value:6d} | "
                f"Voltage: {voltage:.3f} V | "
                f"Moisture: {moisture:6.2f}% | "
                f"Status: {status}"
            )

            # ------------------------------------------------
            # Update JSON for dashboard
            # ------------------------------------------------

            update_system_status(
                raw_value=raw_value,
                voltage=voltage,
                moisture=moisture,
                status=status
            )

            # ------------------------------------------------
            # Wait before next reading
            # ------------------------------------------------

            time.sleep(
                config.MOISTURE_READ_INTERVAL
            )

    # ========================================================
    # CTRL+C
    # ========================================================

    except KeyboardInterrupt:

        print()
        print(
            "Soil moisture sensor stopped."
        )

        logger.info(
            "Soil moisture sensor stopped by user."
        )

    # ========================================================
    # OTHER ERROR
    # ========================================================

    except Exception as error:

        logger.error(
            "Moisture sensor stopped because of error: %s",
            error
        )

        print()
        print(
            "ERROR while reading sensor:"
        )

        print(
            error
        )


# ============================================================
# START PROGRAM
# ============================================================

if __name__ == "__main__":

    main()
