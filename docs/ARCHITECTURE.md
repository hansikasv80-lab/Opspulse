# Architecture Notes

## Scope
This prototype implements the assignment's central workflow: device registration, event ingestion, event validation, duplicate suppression, rule evaluation, incident lifecycle, live dashboard updates, and simulated offline buffering/replay.

## Components and flow
1. **Device simulator** creates an event with a stable unique ID, device ID, event type, device timestamp, and JSON payload.
2. **Django REST API** validates required fields, verifies the device, rejects malformed payloads, and inserts the event.
3. **SQLite** persists devices, events, rules, and incidents.
4. **Rule evaluator** checks enabled rules for the incoming event type and compares a configured payload field with a threshold.
5. **Incident manager** creates at most one active incident for a given device/rule pair.
6. **Django Channels** broadcasts changes to connected dashboard clients.
7. **React** displays devices, event history, rules, incidents, and operational counters. Periodic REST refresh provides recovery after missed WebSocket messages.
8. **Device monitor** marks devices offline when last_seen exceeds the configured timeout.

## Protocol and delivery model
- Device-to-platform communication: HTTP POST with JSON.
- Platform-to-dashboard communication: WebSocket JSON messages.
- Event delivery: at-least-once from a device's perspective; server-side event ID uniqueness makes ingestion idempotent.
- Delayed/out-of-order delivery: accepted and both device timestamp and server receive timestamp are retained. The demo does not enforce strict chronological reordering.
- Reconnection: simulator queues unsent events in memory and replays them after reconnecting.

## Alternatives and trade-offs
- SQLite was selected for zero-configuration local evaluation; PostgreSQL is recommended for concurrent production workloads.
- An in-process Channels layer avoids an additional service locally; Redis is required for multiple backend instances.
- Synchronous rule evaluation keeps the prototype understandable. A durable queue and workers are recommended for burst absorption and retryable processing.
- The sample simulator's memory buffer is lightweight but not crash durable. A real device should persist pending events locally.

## Failure behavior
- Duplicate event: database uniqueness prevents a second stored copy.
- Invalid payload: API returns HTTP 400 and does not save it.
- Unknown device: API returns HTTP 404.
- Repeated matching rule: an existing open/acknowledged incident is reused rather than creating another active incident.
- WebSocket outage: frontend reconnects and also polls REST endpoints every five seconds.
- Backend restart: SQLite records survive; in-memory WebSocket connections and simulator memory buffers do not.
- Notification provider outage: external notifications are outside this prototype; incidents remain persisted for operator review.

## Production improvements
Use PostgreSQL, Redis, durable queues, idempotent worker jobs, retry/backoff and dead-letter queues, per-device authentication, operator authorization, TLS, schema versioning, persistent device-side buffers, structured logs, tracing, metrics, alerting, backups, and load testing.
