# Appscrip – Real-Time Operations Platform

A local prototype for the Appscrip Forward Deployed Engineer assignment. It includes a Django REST backend, SQLite persistence, a React dashboard, WebSocket notifications, and a Python device simulator with temporary disconnection and buffered-event replay.

## Requirements
- Python 3.10+
- Node.js 18+
- npm

## 1. Start the backend (Windows PowerShell)
Open a terminal in `backend`:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py makemigrations operations
python manage.py migrate
python manage.py runserver
```

Backend: http://127.0.0.1:8000  
Health check: http://127.0.0.1:8000/api/health/  
Django admin: http://127.0.0.1:8000/admin/

Keep this terminal running.

## 2. Start the React dashboard
Open a second terminal in `frontend`:

```powershell
npm install
npm run dev
```

Open the URL printed by Vite, normally http://localhost:5173.

## 3. Start device monitoring
Open a third terminal in `backend`, activate the virtual environment, then run:

```powershell
python manage.py monitor_devices --timeout 10 --interval 5
```

This marks a device offline when it has not sent an event within the timeout. Keep it running while testing device disconnections.

## 4. Start the simulator
Open a fourth terminal in `simulator`:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python device_simulator.py --devices 3 --interval 3
```

The simulator registers three devices and sends temperature readings. It occasionally disconnects, buffers events locally, and replays them after reconnecting. Some readings are intentionally above the sample threshold to create incidents.

## 5. Try the application
1. Open the dashboard and confirm the devices appear.
2. Open Rules and create a rule: name `High Temperature`, event type `temperature`, field `temperature`, operator `Greater than`, threshold `50`.
3. Run the simulator and watch the Events page update.
4. When a reading exceeds the threshold, inspect the incident.
5. Acknowledge and resolve the incident.
6. Stop/restart the simulator or watch its simulated disconnection logs. The device monitor marks stale devices offline.
7. Restart Django and verify stored records remain in SQLite.

## API endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health/` | Health check |
| GET, POST | `/api/devices/` | List/register devices |
| POST | `/api/devices/check-offline/` | One-time offline check |
| GET, POST | `/api/events/` | List/ingest events |
| GET, POST | `/api/rules/` | List/create rules |
| GET | `/api/incidents/` | List incidents |
| POST | `/api/incidents/{id}/acknowledge/` | Acknowledge incident |
| POST | `/api/incidents/{id}/resolve/` | Resolve incident |
| GET | `/api/stats/` | Dashboard statistics |
| WS | `/ws/operations/` | Live operation messages |

### Event request example
```json
{
  "event_id": "EVT-001",
  "device_id": "DEV001",
  "event_type": "temperature",
  "timestamp": "2026-12-18T10:30:00Z",
  "payload": {"temperature": 82}
}
```

## 6. Run tests
From `backend`, with the virtual environment active:

```powershell
python manage.py test operations
```

## Architecture summary
Device simulator --HTTP POST--> Django event ingestion --validate/deduplicate--> SQLite event store --evaluate enabled rules--> Incident records. Django broadcasts event/device/incident changes through a Channels WebSocket group. React listens for those messages and refreshes its view. REST polling every five seconds is also used as a recovery fallback if a WebSocket update is missed.

## Reliability choices and limitations
- Event IDs are unique in the database. Re-delivery of the same ID is acknowledged as a duplicate and is not processed again.
- Device time and server receipt time are stored separately. Delayed events are accepted; the event list is ordered by server receipt time. This prototype does not reorder events into a strict event-time sequence.
- The simulator keeps a process-local queue while disconnected and replays it after reconnect. Stopping the simulator discards that in-memory queue; production devices should persist the queue to disk.
- An active incident is deduplicated per device and rule while its status is open or acknowledged. Resolving it allows a later match to create a new incident.
- SQLite and Channels' in-memory layer are suitable for local demonstration, not multi-instance production. A production deployment should use PostgreSQL, Redis channel layers, durable message queues/workers, authentication, authorization, TLS, rate limits, structured logs, metrics, and alerting.
- Notification delivery to email/SMS is not implemented; incident creation is the action demonstrated here.
- The offline monitor is a separate management command and must be running for automatic offline detection.

## Deployment notes
For a real client, containerize the frontend and backend, deploy Django ASGI workers behind a TLS-enabled reverse proxy, move persistence to PostgreSQL, use Redis for Channels, and use a durable queue (for example, Celery with Redis/RabbitMQ) for event processing. Add device credentials, operator authentication/roles, retention policies, backups, centralized logs, metrics, health probes, and horizontal scaling. Keep ingestion idempotent and use durable event IDs across retries.
