# Code conventions

- **Language:** everything in English, except what people see in pages and emails, which is in Spanish.
- **Format and lint:** ruff decides. 100 characters per line, rules `E`, `F`, `I`, `B`, `UP`, `DJ` and `S`.
- **Where things go:** the model defines data, the form or serializer validates it, `services.py` saves and queues, and the view only receives and responds.
- **Types:** in the services and in the Celery tasks.
- **Comments:** they explain why, not what.
- **Errors:** never hidden. They are logged and answered with something clear.
- **Logs:** no keys, passwords or email addresses.
- **Settings:** what changes between environments is an environment variable. Without its secrets, the app does not start.
- **Migrations:** in the same commit as the model. Once in `develop`, they are not edited.
- **Tests:** Django `TestCase` against PostgreSQL, with names such as `test_other_users_task_returns_404_and_is_untouched`. A bug is fixed by writing first the test that shows it.
