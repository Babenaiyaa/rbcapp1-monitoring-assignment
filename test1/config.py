
# Single source of truth for the services that make up rbcapp1.
# Names must match the actual systemd unit names on the Linux hosts,
# because these same strings are stored in Elasticsearch and looked up
# again by GET /healthcheck/{serviceName}.
SERVICES = [
    "httpd",
    "rabbitmq-server",
    "postgresql"
]

OUTPUT_DIR = "output"

ELASTIC_HOST = "http://localhost:9200"

ELASTIC_INDEX = "service-health"
