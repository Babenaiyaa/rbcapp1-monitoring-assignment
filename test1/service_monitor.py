import json
import socket
import subprocess
from pathlib import Path
from datetime import datetime, timezone

from config import SERVICES, OUTPUT_DIR


def get_hostname():
    """
    Returns the hostname of the current machine.
    """
    return socket.gethostname()


def check_service_status(service_name):
    """
    Checks whether a Linux service is active.

    Returns:
        "UP"   -> if service is active
        "DOWN" -> otherwise
    """

    try:
        result = subprocess.run(
            ["systemctl", "is-active", service_name],
            capture_output=True,
            text=True,
            check=False
        )

        status = result.stdout.strip()

        if status == "active":
            return "UP"

        return "DOWN"

    except Exception as e:
        print(f"Error checking {service_name}: {e}")
        return "DOWN"


def create_payload(service_name, status, hostname):
    """
    Creates the JSON payload.

    The @timestamp field is required so Elasticsearch can sort documents
    and return the latest status per service (see elastic.get_latest_status).
    """

    return {
        "service_name": service_name,
        "service_status": status,
        "host_name": hostname,
        "@timestamp": datetime.now(timezone.utc).isoformat()
    }


def save_json(payload):
    """
    Saves payload to output directory.

    Filename format:
    {serviceName}-status-{timestamp}.json
    """

    output_dir = Path(OUTPUT_DIR)
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

    filename = (
        f"{payload['service_name']}"
        f"-status-{timestamp}.json"
    )

    filepath = output_dir / filename

    with open(filepath, "w") as file:
        json.dump(payload, file, indent=4)

    print(f"Saved: {filepath}")


def main():

    hostname = get_hostname()

    for service in SERVICES:

        status = check_service_status(service)

        payload = create_payload(
            service,
            status,
            hostname
        )

        save_json(payload)


if __name__ == "__main__":
    main()
