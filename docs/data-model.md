# Data model

```mermaid
erDiagram
    USER ||--o{ TASK : owns
    USER ||--o{ API_KEY : has
    TASK |o--o{ EMAIL_NOTIFICATION : causes
    TASK {
        bigint id
        bigint owner_id
        varchar title "up to 200, one line"
        varchar email "never changes"
        text description "up to 5000, may be empty"
        timestamp created_at
        timestamp updated_at
    }
    API_KEY {
        varchar digest "hash of the key"
        varchar token_key "first 15 characters"
        timestamp created
        timestamp expiry "90 days"
    }
    EMAIL_NOTIFICATION {
        uuid id
        bigint task_id "empty if the task was deleted"
        varchar event "created or updated"
        varchar recipient "copy"
        varchar task_title "copy"
        varchar status "pending, sending, sent or failed"
        smallint attempts
        varchar last_error
        timestamp created_at
        timestamp updated_at
        timestamp sent_at
    }
```

- **User** is the one Django includes. **API key** is the knox table.
- The title is a single line because it goes in the subject of the email.
- A notification copies the recipient and the title. That way it can be sent even if the task changes or is deleted.
- Deleting a task really deletes it. Its notifications stay, and the pending ones are still sent.
- Lengths and the single-line rule are checked by the forms and the serializers, which take them from the model.
