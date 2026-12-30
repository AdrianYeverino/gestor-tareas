# 3. A table for the notifications

**Decision:** each email is a row in PostgreSQL, saved together with the task. Redis only carries its ID.

**Why:** if Redis or the mail server fail, there is a record of what is missing and a command can send it again. Without the table, that email would be lost.

**Alternative:** queueing the email directly and trusting the logs.

**Cost:** an email can be sent twice if a worker dies right after sending it. It is preferable to losing it.
