# 2. One account for the page and the API

**Decision:** anyone can register, and each account creates and cancels its own API keys. The API always asks for one.

**Why:** the API stores email addresses and sends emails, so each request needs an owner and a limit. It is still public: nobody has to ask a person for access. Losing a key does not lose the tasks.

**Alternatives:** an API without keys, where anyone could read and delete everything, or keys handed out by an administrator. Writing our own keys was also discarded: knox already stores only the hash and makes them expire.

**Cost:** you have to register before the first request. `create_demo` shortens it.
