# Real-Time Chat API

A small real-time chat backend built with FastAPI, WebSockets, PostgreSQL, and SQLAlchemy.

I built this project mainly to understand how real-time communication actually works on the backend instead of only creating normal REST APIs.

The application supports one-to-one messaging, offline messages, conversation history, unread message counts, and a small catch-up digest for users who come back after being offline.

---

## About The Project

This is a backend API for a one-to-one chat application.

Users can connect through WebSockets and send messages in real time.

If the receiver is online, the message is delivered instantly.

If the receiver is offline, the message is stored in PostgreSQL and delivered when they reconnect.

The project also has REST APIs for fetching conversations and chat history.

---

## Unique Feature - Offline Catch-Up Digest

The main feature I wanted to experiment with in this project is the **Offline Catch-Up Digest**.

When a user reconnects after being offline, the backend checks their unread messages and creates a small summary before sending the actual messages.

For example, the digest can tell the user:

- how many messages they missed
- how many messages look urgent
- how many questions are waiting for a reply
- which users sent urgent messages
- a preview of important messages

Urgent messages are currently detected using keywords such as:

```text
urgent
important
asap
call
help
emergency
```

Questions are detected using a `?` or common question starters such as:

```text
what
why
when
where
how
can
should
will
```

This is a simple rule-based system. I mainly built it to experiment with processing messages before delivering them to a user.

---

## Features

- User creation
- One-to-one real-time messaging
- WebSocket connections
- Online and offline user detection
- Message storage in PostgreSQL
- Offline message delivery
- Chat history API
- Cursor-based message pagination
- Conversation list
- Last message preview
- Unread message count
- Mark messages as read when chat history is opened
- Live message events
- Offline message events
- Offline Catch-Up Digest
- Invalid JSON handling
- Invalid receiver validation
- Empty message validation
- WebSocket event validation

---

## Tech Stack

- Python
- FastAPI
- WebSockets
- PostgreSQL
- SQLAlchemy
- Pydantic
- Uvicorn

---

## Project Structure

```text
app/
│
├── routers/
│   ├── __init__.py
│   ├── users.py
│   ├── messages.py
│   └── websocket.py
│
├── __init__.py
├── connection_manager.py
├── database.py
├── main.py
├── models.py
└── schemas.py
```

### `main.py`

Creates the FastAPI application and includes all routers.

### `users.py`

Contains user-related routes.

### `messages.py`

Contains conversation and message history APIs.

### `websocket.py`

Handles WebSocket connections, real-time messages, offline messages, and the catch-up digest.

### `connection_manager.py`

Keeps track of currently connected users and their WebSocket connections.

### `models.py`

Contains SQLAlchemy database models.

### `schemas.py`

Contains Pydantic request, response, and WebSocket event schemas.

---

## API Endpoints

### Create User

```http
POST /users
```

Example request:

```json
{
  "username": "kirtan"
}
```

---

### Get Conversation List

```http
GET /conversations/{user_id}
```

Example:

```http
GET /conversations/1
```

Example response:

```json
{
  "conversations": [
    {
      "other_user_id": 2,
      "other_username": "manish",
      "last_message": "hello",
      "last_message_sender_id": 2,
      "last_message_time": "2026-07-04T13:12:26+05:30",
      "is_online": false,
      "unread_count": 3
    }
  ]
}
```

---

### Get Chat History

```http
GET /messages/{user1_id}/{user2_id}
```

Example:

```http
GET /messages/1/2
```

Optional query parameters:

```text
limit
before_time
```

Example:

```http
GET /messages/1/2?limit=20
```

The API uses cursor-based pagination.

The `next_before_time` value from the response can be used as the next `before_time` cursor.

Example response:

```json
{
  "messages": [],
  "has_more": false,
  "next_before_time": null
}
```

---

## WebSocket Connection

Connect using:

```text
ws://127.0.0.1:8000/ws/{user_id}
```

Example:

```text
ws://127.0.0.1:8000/ws/1
```

---

## WebSocket Events

### Send Message

The client sends:

```json
{
  "type": "send_message",
  "receiver_id": 2,
  "content": "hello"
}
```

---

### Live Message

If the receiver is online, they receive:

```json
{
  "type": "live_message",
  "sender_id": 1,
  "receiver_id": 2,
  "content": "hello",
  "message_created_at": "2026-07-04T13:12:26+05:30"
}
```

---

### Offline Message

When a user reconnects, stored offline messages are sent as:

```json
{
  "type": "offline_message",
  "sender_id": 1,
  "content": "where are you?",
  "message_received_at": "2026-07-04T13:12:26+05:30"
}
```

---

### Error Event

Example:

```json
{
  "type": "error",
  "message": "Receiver user does not exist"
}
```

The WebSocket currently handles errors such as:

```text
Invalid JSON format
Payload must be a JSON object
Event type is required
receiver_id and content are required
Receiver user does not exist
Message content must be text
Message cannot be empty
Unsupported event type
```

---

## Example Catch-Up Digest

When a user reconnects after missing messages, they may receive:

```json
{
  "type": "catch_up_digest",
  "missed_count": 4,
  "question_count": 2,
  "urgent_count": 2,
  "urgent_from": [
    {
      "sender_id": 1,
      "username": "kirtan",
      "urgent_count": 2
    }
  ],
  "questions_waiting": [
    {
      "sender_id": 1,
      "username": "kirtan",
      "content": "when are you coming to jaipur?",
      "created_at": "2026-07-04T13:11:50+05:30"
    }
  ],
  "urgent_messages": [
    {
      "sender_id": 1,
      "username": "kirtan",
      "content": "send me the files asap",
      "created_at": "2026-07-04T13:11:22+05:30"
    }
  ],
  "latest_message_time": "2026-07-04T13:12:26+05:30"
}
```

The digest is sent before the individual offline messages.

---

## Run Locally

Clone the repository:

```bash
git clone <your-repository-url>
```

Move into the project:

```bash
cd <project-folder>
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure your PostgreSQL database connection.

Then start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

The API will run at:

```text
http://127.0.0.1:8000
```

FastAPI documentation:

```text
http://127.0.0.1:8000/docs
```

---

## What I Learned

This project helped me understand:

- how WebSocket connections stay open
- how the backend tracks connected users
- how real-time messages are delivered
- how offline messages can be stored and delivered later
- how WebSocket events can have different payload structures
- how Pydantic can validate event responses
- how cursor pagination works
- how unread message counts are calculated
- how a real-time feature and normal REST APIs can work together

The catch-up digest was also a small experiment in processing messages and giving the user useful information before showing the complete message history.

---

## Future Improvements

Some things I may add later:

- JWT authentication
- Redis for WebSocket connection tracking
- message delivery status
- typing indicators
- online presence events
- group chats
- message editing and deletion
- AI-based catch-up summaries

---

Built as a backend learning project using FastAPI and WebSockets.
