# Task manager

A Django application to manage tasks from a web page or an HTTP API. Every time a task is created or changed, its email address gets a notification, sent in the background.

One rule explains how it works: **your account, your tasks, your keys**. What you create in the page appears in the API and the other way around, and nobody else can see it.

The code and the API are in English. The pages and the emails are in Spanish.

## Start

You only need Docker Engine 25 or later with Compose; a current Docker Desktop has both. No `.env` file, password or API key is required to start: you create your own account and key inside the app.

```bash
git clone https://github.com/AdrianYeverino/gestor-tareas.git
cd gestor-tareas
docker compose up --build
```

| Address | What it is |
| --- | --- |
| http://localhost:8000 | Web page |
| http://localhost:8000/api/docs | Interactive API documentation |
| http://localhost:8025 | Inbox that catches every email; nothing reaches real people |

Ports 8000 and 8025 must be free.

A background worker sends the emails to [Mailpit](https://mailpit.axllent.org), a test mail server that runs with the project; none of them leaves your computer. You can use any address in a task, even an invented one, and read the message at http://localhost:8025.

## Try it

1. Register at http://localhost:8000/register and create a task.
2. Read the email at http://localhost:8025.
3. Open "Mis llaves", create a key and copy it: it is shown only once.
4. Use the key in the API.

To skip the registration, this command prints a user, a password and a key:

```bash
docker compose exec web python manage.py create_demo
```

## API

Send the key in every request: `Authorization: Token <your key>`.

| Method and path | What it does | Success | Errors |
| --- | --- | --- | --- |
| `GET /api/tasks` | Lists your tasks, newest first, 50 per page | 200 | 401, 404, 429 |
| `POST /api/tasks` | Creates a task | 201 | 400, 401, 429 |
| `PUT /api/tasks/{id}` | Changes the title, the description or both | 200 | 400, 401, 404, 429 |
| `DELETE /api/tasks/{id}` | Deletes a task | 204 | 401, 404, 429 |

```bash
KEY=paste-your-key-here

curl http://localhost:8000/api/tasks -H "Authorization: Token $KEY"

curl -X POST http://localhost:8000/api/tasks \
  -H "Authorization: Token $KEY" -H "Content-Type: application/json" \
  -d '{"title": "Buy paper", "email": "ana@example.com", "description": "Two boxes"}'

curl -X PUT http://localhost:8000/api/tasks/1 \
  -H "Authorization: Token $KEY" -H "Content-Type: application/json" \
  -d '{"title": "Buy recycled paper"}'

curl -X DELETE http://localhost:8000/api/tasks/1 -H "Authorization: Token $KEY"
```

Replace the `1` with the `id` of your task. These commands are for Bash. In Windows, use Git Bash or the documentation page. There is also a [Bruno](https://www.usebruno.com) collection in `bruno/`: open the folder, choose the `local` environment and fill in `api_key`.

Details worth knowing:

- `PUT` accepts partial data, because the challenge asks to change "the title or the description". The email of a task cannot change: sending a different one is a 400.
- If nothing changed, no email is sent.
- Someone else's task answers 404, the same as one that does not exist.
- Limits: 60 requests per minute and 100 emails per day for each user, and 10 new accounts per hour for each IP address.

## How it is built

```mermaid
flowchart LR
    Page[Web page] --> Services
    API[API with key] --> Services[services.py]
    Services --> DB[(PostgreSQL)]
    Services -- notification ID --> Redis[(Redis queue)]
    Redis --> Worker[Celery worker]
    Worker --> DB
    Worker --> Mail[Mail server]
```

- **Django 5.2 LTS and Django REST Framework** serve the page and the API. Both use the same functions in `tasks/services.py`.
- **PostgreSQL** stores tasks, keys and notifications.
- **Celery and Redis** send the emails in the background.
- **knox** stores only a hash of each key and makes it expire after 90 days.

More detail: [data model](docs/data-model.md), [flow](docs/flow.md), [code conventions](docs/conventions.md), [use of GitHub](docs/github.md) and decisions about the [queue](docs/decisions/0001-celery-and-redis.md), the [access](docs/decisions/0002-accounts-and-keys.md) and the [notifications table](docs/decisions/0003-notifications-table.md).

## If something fails

| What fails | What happens |
| --- | --- |
| The mail server | The worker retries after 10, 40 and 160 seconds, and then marks the email as failed |
| Redis | The task is saved and the API answers 201 after a few seconds; the email stays pending |
| A worker, while sending | The email stays half done, and the command below recovers it after 10 minutes |

```bash
docker compose exec web python manage.py resend_pending_emails            # pending and half done
docker compose exec web python manage.py resend_pending_emails --failed   # also the failed ones
```

An email could arrive twice if a worker dies right after sending it and before writing it down.

## Tests

```bash
docker compose run --rm web python manage.py test
docker compose run --rm --no-deps web ruff check .
```

They run against PostgreSQL. GitHub Actions runs them on every pull request, together with the format, the missing migrations and the build of the production image.

## Configuration

`compose.yaml` has values for local use. To change them, copy `.env.example` to `.env`. The `prod` target of the `Dockerfile` takes everything from environment variables and does not start without its secrets.

## Next steps

- Run `resend_pending_emails` every minute with Celery Beat.
- Send to real inboxes. It was planned but left out for lack of time: it needs a mail provider, a domain of its own and lower limits, because anyone can register and write any address in a task.
- Verify the email address and recover passwords.
- Keep a history of changes for each task.
