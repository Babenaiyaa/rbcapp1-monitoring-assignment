from elasticsearch import Elasticsearch
from config import ELASTIC_HOST, ELASTIC_INDEX

client = Elasticsearch(ELASTIC_HOST)


def insert_document(document):
    """
    Insert a document into Elasticsearch.

    refresh="wait_for" makes the document immediately searchable, so a
    /healthcheck call right after /add reflects the new status.
    """
    return client.index(
        index=ELASTIC_INDEX,
        document=document,
        refresh="wait_for"
    )


def get_latest_status(service_name=None):
    """
    Retrieve service-status documents, newest first.

    If service_name is given, only that service's documents are returned.
    """

    query = {
        "size": 100,
        "sort": [
            {
                "@timestamp": {
                    "order": "desc"
                }
            }
        ]
    }

    if service_name:

        query["query"] = {
            "term": {
                "service_name.keyword": service_name
            }
        }

    response = client.search(
        index=ELASTIC_INDEX,
        body=query
    )

    return response


def latest_status_map(service_name=None):
    """
    Reduce the raw Elasticsearch hits to the most recent status per service.

    Returns a dict: {service_name: "UP" | "DOWN"}.

    Because get_latest_status sorts by @timestamp descending, the first hit
    seen for each service is its latest status; later (older) hits are skipped.
    """

    response = get_latest_status(service_name)

    latest = {}

    for hit in response["hits"]["hits"]:
        source = hit["_source"]
        name = source["service_name"]

        if name not in latest:
            latest[name] = source["service_status"]

    return latest
