# rbcapp1 Monitoring Assignment

`rbcapp1` is a critical application that depends on three Linux services —
**httpd**, **rabbitmq-server** and **postgresql**. If any of these services is
down, `rbcapp1` is considered **DOWN**; otherwise it is **UP**. Service status
is recorded into Elasticsearch and exposed through a small REST API.

## Repository layout

```
test1/   Python monitor script + FastAPI REST service (Elasticsearch)
test2/   Ansible inventory + playbook (verify_install / check-disk / check-status)
test3/   Python script that filters real-estate sales by average price/foot
```

## Requirements

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` covers Test 1 (FastAPI, Uvicorn, python-multipart,
elasticsearch). Test 2 additionally needs **Ansible** installed on the control
node. Test 3 uses only the Python standard library.

An Elasticsearch instance must be reachable at the address configured in
`test1/config.py` (default `http://localhost:9200`).

---

## TEST 1 — Monitor + REST service

All services are assumed to run on the same Linux host as systemd units.

### a) Monitor script — `test1/service_monitor.py`

Checks each service with `systemctl is-active`, builds a JSON payload, and
writes it to `test1/output/{serviceName}-status-{timestamp}.json`.

```bash
cd test1
python service_monitor.py
```

Sample payload:

```json
{
    "service_name": "httpd",
    "service_status": "UP",
    "host_name": "host1",
    "@timestamp": "2026-07-24T10:00:52.123456+00:00"
}
```

The `@timestamp` field is included so Elasticsearch can sort documents and
return the **latest** status per service.

### b) REST service — `test1/api.py`

```bash
cd test1
uvicorn api:app --host 0.0.0.0 --port 8000
```

| Method & path                     | Purpose                                                      |
|-----------------------------------|-------------------------------------------------------------|
| `POST /add`                       | Upload a status JSON file; it is written to Elasticsearch.  |
| `GET /healthcheck`                | Overall `rbcapp1` status + list of down services.           |
| `GET /healthcheck/{serviceName}`  | Latest status of a single service.                          |

Examples:

```bash
# Insert a status file produced by the monitor
curl -F "file=@output/httpd-status-20260724-100052.json" http://localhost:8000/add

# Overall application status
curl http://localhost:8000/healthcheck

# One service
curl http://localhost:8000/healthcheck/httpd
```

`GET /healthcheck` returns, e.g.:

```json
{
  "application": "rbcapp1",
  "application_status": "DOWN",
  "down_services": ["postgresql"],
  "services": {"httpd": "UP", "rabbitmq-server": "UP", "postgresql": "DOWN"}
}
```

**Note on field names:** the assignment intro mentions `application_name` /
`application_status`, while the sample payload uses `service_name` /
`service_status` / `host_name`. This project follows the **sample payload**
for the per-service documents and reports the aggregate `application_status`
from `GET /healthcheck`.

---

## TEST 2 — Ansible

Three RHEL hosts: httpd on host1, rabbitmq on host2, postgresql on host3.
See `test2/inventory.ini` (update `ansible_host`, `ansible_user`, and the SMTP
settings in `test2/tasks/check_disk.yml` for your environment).

Run with the `action` variable:

```bash
cd test2

# Verify (and, for httpd, install if missing) the services on their hosts
ansible-playbook assignment.yml -i inventory.ini -e action=verify_install

# Report any server with disk usage > 80% and email an alert
ansible-playbook assignment.yml -i inventory.ini -e action=check-disk

# Report rbcapp1 status and the list of down services (via the TEST1 API)
ansible-playbook assignment.yml -i inventory.ini -e action=check-status
```

Notes:
- `verify_install` illustrates the install with **httpd** only, as allowed by
  the assignment.
- `check-status` calls the TEST1 REST endpoint. It is delegated to `localhost`
  and run once, because the API runs on the monitoring server rather than on
  the three service hosts. Adjust the URL if the API runs elsewhere.
- The SMTP password in `check_disk.yml` is a placeholder; the task uses
  `no_log: true` so it is not printed in playbook output.

---

## TEST 3 — Sales filter

`test3/sales_filter.py` reads `sales-data.csv` and writes
`filtered_sales.csv` containing only properties sold for **less than the
average price per square foot**, where `price per foot = price / sq__ft`.

```bash
cd test3
python sales_filter.py
```

Logic:
1. Compute `price / sq__ft` for every property.
2. Average those ratios across all properties with a valid (non-zero)
   square footage.
3. Keep only the properties whose price/foot is below that average.

Rows with `sq__ft == 0` have no meaningful price per foot, so they are
excluded from both the average and the output. With the provided dataset
(985 rows) this excludes 171 rows; the average price/foot is ≈ 145.67 and
470 properties fall below it. Uses the Python standard library only.

---

## Notes

- Status JSON files under `**/output/` are git-ignored.
- Service names must match the systemd unit names (`rabbitmq-server`, not
  `rabbitmq`) because the same strings are stored in and queried from
  Elasticsearch.
