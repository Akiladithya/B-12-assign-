# Database Design - The Lenny Growth Assistant

The Lenny Growth Assistant stores its transactional conversation logs and configurations in a normalized PostgreSQL database, while storing vector-embeddings in ChromaDB.

---

## 1. Relational Database Schema (PostgreSQL)

### A. Tables Description

#### 1. `users`
Tracks unique user profiles. In development, a default user (`default@lennygrowth.com`) is seeded automatically to facilitate zero-auth setup.
- `id` (UUID, Primary Key): Unique identifier.
- `email` (String, Unique Index): User email.
- `created_at` (DateTime): Registration timestamp.

#### 2. `sessions`
Represents an independent conversation thread or chat room.
- `id` (UUID, Primary Key): Unique identifier.
- `user_id` (UUID, Foreign Key referencing `users.id` with `ON DELETE CASCADE`): Owner of the session.
- `title` (String): Title/headline of the chat thread (defaults to "New Chat").
- `created_at` (DateTime): Creation timestamp.
- `updated_at` (DateTime): Last active message timestamp (used for chronological sorting in the sidebar).

#### 3. `messages`
Stores the individual chat exchanges within each session.
- `id` (UUID, Primary Key): Unique identifier.
- `session_id` (UUID, Foreign Key referencing `sessions.id` with `ON DELETE CASCADE`): The chat session room.
- `role` (String): The role of the writer (e.g. `'user'` or `'assistant'`).
- `content` (String): Raw markdown message text.
- `created_at` (DateTime): Timestamp of sending.

#### 4. `artifacts`
Saves generated visual/interactive items (HTML, CSS, Markdown, React) linked to sessions.
- `id` (UUID, Primary Key): Unique identifier.
- `session_id` (UUID, Foreign Key referencing `sessions.id` with `ON DELETE CASCADE`): The chat session where the artifact was generated.
- `identifier` (String): Unique URL-friendly slug (e.g. `retention-calculator-1`).
- `type` (String): Code file format (`'html'`, `'css'`, `'markdown'`, or `'react'`).
- `content` (String): Raw code contents.
- `created_at` (DateTime): Generation timestamp.

#### 5. `settings`
User-level configuration options (such as the active LLM choice).
- `id` (UUID, Primary Key): Unique identifier.
- `user_id` (UUID, Foreign Key referencing `users.id` with `ON DELETE CASCADE`): Config owner.
- `key` (String, Unique Index): Configuration name (e.g., `'model'`).
- `value` (String): Config value (e.g., `'gpt-4o'`).
- `updated_at` (DateTime): Update timestamp.

---

## 2. Indexing Strategy
To optimize response times and support fast searches, the database schemas include the following indexes:
1. `ix_users_email`: Unique index on the user's email for instant login lookup.
2. `ix_settings_key`: Unique index on setting configuration names for rapid user configuration fetches.
3. `ix_messages_session_id_created_at` (Composite): Combines `session_id` and `created_at` for instantaneous loading of chat history in chronological order.
4. `ix_artifacts_session_id_identifier` (Composite): Links session ID and unique slugs to prevent duplicates and enable quick side-panel updates.
