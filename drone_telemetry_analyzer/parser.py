import csv
import json
import logging
import os
from typing import List, Dict, Any

# Configure logger for parsing warnings/errors
logger = logging.getLogger("telemetry_parser")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(levelname)s] %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

REQUIRED_FIELDS = {
    "timestamp": str,
    "latitude": float,
    "longitude": float,
    "altitude": float,
    "speed": float,
    "battery": float,
    "pitch": float,
    "roll": float,
    "yaw": float,
    "signal_strength": int,
}


def _validate_and_convert_record(record: Dict[str, Any], index: int) -> Dict[str, Any]:
    """
    Validate presence of required fields and convert types.
    Raises ValueError if validation fails.
    """
    converted: Dict[str, Any] = {}
    for field, expected_type in REQUIRED_FIELDS.items():
        if field not in record or record[field] is None or str(record[field]).strip() == "":
            raise ValueError(f"Record #{index}: Missing required field '{field}'")

        raw_val = record[field]
        try:
            if expected_type == str:
                converted[field] = str(raw_val).strip()
            elif expected_type == float:
                converted[field] = float(raw_val)
            elif expected_type == int:
                converted[field] = int(float(raw_val))  # handle "85.0" in string/float
        except (ValueError, TypeError) as err:
            raise ValueError(f"Record #{index}: Failed type conversion for field '{field}' with value '{raw_val}': {err}")

    return converted


def load_telemetry(file_path: str) -> List[Dict[str, Any]]:
    """
    Load telemetry log file in CSV or JSON format.

    :param file_path: Path to the telemetry log file.
    :return: List of parsed and validated telemetry record dictionaries.
    :raises FileNotFoundError: If file does not exist.
    :raises ValueError: If file format is unsupported or file cannot be parsed.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Telemetry log file not found: {file_path}")
    
    if not os.path.isfile(file_path):
        raise ValueError(f"Path is not a valid file: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()
    raw_records: List[Dict[str, Any]] = []

    if ext == ".csv":
        with open(file_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            raw_records = [dict(row) for row in reader]
    elif ext == ".json":
        with open(file_path, mode="r", encoding="utf-8") as f:
            content = json.load(f)
            if not isinstance(content, list):
                raise ValueError("JSON file root element must be a list of telemetry records.")
            raw_records = content
    else:
        raise ValueError(f"Unsupported file format '{ext}'. Only .csv and .json are supported.")

    validated_records: List[Dict[str, Any]] = []
    for idx, record in enumerate(raw_records, start=1):
        if not isinstance(record, dict):
            logger.warning(f"Record #{idx} is not a valid object/dictionary. Skipping.")
            continue
        try:
            valid_rec = _validate_and_convert_record(record, idx)
            validated_records.append(valid_rec)
        except ValueError as warn:
            logger.warning(f"Skipping malformed record: {warn}")

    return validated_records
