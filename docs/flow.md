# Flow

## Saving a task

```mermaid
sequenceDiagram
    actor Client
    participant Django
    participant PostgreSQL
    participant Redis
    participant Worker
    participant Mail as Mail server
    Client->>Django: Create or change a task
    Django->>PostgreSQL: Save task and notification together
    Django->>Redis: Queue the notification ID
    Django-->>Client: 201 or 200
    Redis->>Worker: Notification ID
    Worker->>PostgreSQL: pending to sending
    Worker->>Mail: Send
    Worker->>PostgreSQL: sending to sent
```

1. The task and its notification are saved in one transaction: both exist or neither does.
2. The ID is queued only after the commit. Before that, the worker could look for a row that is not there yet.
3. The worker claims the notification with a single `UPDATE ... WHERE status = 'pending'`. PostgreSQL lets only one worker win, so two of them never send the same email.

## States of a notification

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> sending: a worker claims it
    sending --> sent: it was sent
    sending --> pending: it failed, up to 3 times
    sending --> failed: it failed for the 4th time
    sending --> pending: resend_pending_emails, after 10 minutes
    failed --> pending: resend_pending_emails --failed
```

## Access

- **Page:** Django session. Each person sees only their own tasks and keys.
- **API:** only a key, never the session. That is why a missing key answers 401 and not 403.
- **Two updates at once:** the row is locked, so the second one waits and works with the latest values.
- **Limits:** counted in Redis. If it is down, requests go through: saving a task matters more than counting it.
