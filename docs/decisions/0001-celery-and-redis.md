# 1. Celery and Redis for the emails

**Decision:** Celery sends the emails and Redis holds its queue.

**Why:** the challenge asks for asynchronous email and names Celery, the most common task queue in Django projects.

**Alternative:** using PostgreSQL as the queue. With this volume it would be enough, and there would be one service less.

**Cost:** one more service that can fail. The [notifications table](0003-notifications-table.md) covers that case.
