import json

from fastapi import FastAPI, UploadFile, File, HTTPException

from config import SERVICES
from elastic import insert_document, latest_status_map

app = FastAPI(
    title="RBC Monitoring API"
)


def application_status(status_map):
    """
    rbcapp1 is UP only when every monitored service is UP.
    If any known service is DOWN or missing, rbcapp1 is DOWN.
    """
    for service in SERVICES:
        if status_map.get(service) != "UP":
            return "DOWN"
    return "UP"


@app.post("/add")
async def add(file: UploadFile = File(...)):
    """
    Accept a {serviceName}-status-{timestamp}.json file and write it to
    Elasticsearch.
    """
    contents = await file.read()

    try:
        payload = json.loads(contents)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Uploaded file is not valid JSON")

    required = {"service_name", "service_status", "host_name"}
    missing = required - payload.keys()
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required fields: {', '.join(sorted(missing))}"
        )

    result = insert_document(payload)

    return {
        "result": "inserted",
        "id": result["_id"],
        "document": payload
    }


@app.get("/healthcheck")
def healthcheck():
    """
    Return the overall rbcapp1 status and the list of services that are down.
    """
    status_map = latest_status_map()

    down_services = [
        service for service in SERVICES
        if status_map.get(service) != "UP"
    ]

    return {
        "application": "rbcapp1",
        "application_status": application_status(status_map),
        "down_services": down_services,
        "services": {service: status_map.get(service, "UNKNOWN") for service in SERVICES}
    }


@app.get("/healthcheck/{service_name}")
def healthcheck_service(service_name: str):
    """
    Return the latest status of a single service.
    """
    status_map = latest_status_map(service_name)

    if service_name not in status_map:
        raise HTTPException(
            status_code=404,
            detail=f"No status recorded for service '{service_name}'"
        )

    return {
        "service_name": service_name,
        "service_status": status_map[service_name]
    }
