# API Specification - The Lenny Growth Assistant

The backend exposes RESTful endpoints for CRUD management and health monitoring, and a Server-Sent Events (SSE) streaming API for real-time chat.

---

## 1. REST Endpoints

### A. Health Monitoring
- **Endpoint**: `GET /api/health`
- **Response**: `200 OK`
  ```json
  {
    "status": "healthy",
    "database": "healthy",
    "vector_db": "healthy",
    "ollama": "healthy"
  }
  ```

### B. Session Management
- **Create Session**: `POST /api/sessions`
  - Body: `{ "title": "New Chat" }` (title is optional)
  - Response: `201 Created`
    ```json
    {
      "id": "b8737adc-d0eb-471e-93cc-6234689ab252",
      "title": "New Chat",
      "created_at": "2026-08-02T08:17:58.650Z",
      "updated_at": "2026-08-02T08:17:58.650Z"
    }
    ```
- **List Sessions**: `GET /api/sessions`
  - Response: `200 OK` (list of session responses)
- **Rename Session**: `PATCH /api/sessions/{id}`
  - Body: `{ "title": "Product Growth Strategies" }`
  - Response: `200 OK`
- **Delete Session**: `DELETE /api/sessions/{id}`
  - Response: `200 OK` `{ "message": "Session successfully deleted" }`

### C. Message History & Artifacts
- **Get History**: `GET /api/sessions/{id}/messages`
  - Response: `200 OK`
    ```json
    [
      {
        "id": "b0a21d1b-1fb5-48fa-8941-073db12ba11a",
        "role": "user",
        "content": "What is PLG?",
        "created_at": "2026-08-02T08:18:10Z"
      }
    ]
    ```
- **Get Session Artifacts**: `GET /api/sessions/{id}/artifacts`
  - Response: `200 OK` (list of artifacts saved during the session)

### D. Settings Management
- **Get Settings**: `GET /api/settings`
  - Response: `200 OK`
    ```json
    [
      {
        "key": "model",
        "value": "gpt-4o"
      }
    ]
    ```
- **Update Setting**: `POST /api/settings`
  - Body: `{ "key": "model", "value": "claude-3-5-sonnet-20241022" }`
  - Response: `200 OK`

---

## 2. Real-Time Chat Streaming API

- **Endpoint**: `POST /api/chat`
- **Request Body**:
  ```json
  {
    "session_id": "b8737adc-d0eb-471e-93cc-6234689ab252",
    "content": "Write a growth newsletter essay on retention strategy."
  }
  ```
- **Response Headers**: `Content-Type: text/event-stream`
- **Data Protocol**:
  The response uses standard Server-Sent Events (SSE). Each packet is prefixed with `data: ` and ends with a double newline (`\n\n`).
  - **Metadata Event**: The first packet returned is always the routed agent classification, prefixed by `__ROUTE__:`:
    ```
    data: __ROUTE__:SHIP30_ESSAY
    ```
  - **Token Events**: Subsequent packets contain individual token pieces of the streaming response:
    ```
    data: Retention
    data:  is
    data:  the
    data:  life
    data: blood
    ```
  - **Artifact Events**: When code artifacts are generated, they are streamed within the token stream enclosed inside XML tags:
    ```
    data: <lenny-artifact identifier="funnel-calc" type="html" title="Funnel Calculator">
    data: <div class="bg-slate-900">...</div>
    data: </lenny-artifact>
    ```
