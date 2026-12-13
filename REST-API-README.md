# Notes Archiving REST API

A small REST API for creating, listing, updating, archiving, restoring, and
deleting notes. The API is built with FastAPI and stores notes in a local
SQLite database.

## Requirements

- Python 3
- `curl` (on Windows, use `curl.exe` in PowerShell)

## Tests

Run the API test suite from the project directory:

```powershell
python -m unittest -v test_main
```

Tests use an isolated in-memory SQLite database and do not modify `notes.db`.

## Run locally

Install the Python dependencies:

```powershell
python -m pip install fastapi uvicorn sqlalchemy
```

Start the API from the project directory:

```powershell
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The API base URL is `http://localhost:8000/v1`. Interactive API documentation
is available at <http://localhost:8000/docs>, and the OpenAPI schema is at
<http://localhost:8000/openapi.json>.

Alternatively, on Windows, run `start-note-taker.bat` from the project
directory. It starts the API and the note-taker web page, then opens the page
in your default browser. The page is served at
<http://localhost:5500/note-taker.html>.

The SQLite database is `notes.db` in the current working directory. Running
the commands from the project directory ensures the API uses the project
database.

## Authentication and CORS

The API does not currently require authentication. The local development
server binds to `127.0.0.1`; it is intended for local use, not direct exposure
to an untrusted network.

Browser requests from `http://localhost:5500` are allowed for the bundled
note-taker page. Other browser origins are not configured. CORS does not apply
to command-line `curl` requests.

## API reference

All endpoints are under `/v1/notes`. JSON request bodies must use the
`Content-Type: application/json` header.

| Method | Path | Description | Success |
| --- | --- | --- | --- |
| `GET` | `/v1/notes?archived=false` | List active notes | `200 OK` |
| `POST` | `/v1/notes` | Create a note | `201 Created` |
| `GET` | `/v1/notes/{note_id}` | Get one note | `200 OK` |
| `PATCH` | `/v1/notes/{note_id}` | Update a note | `200 OK` |
| `POST` | `/v1/notes/{note_id}/archive` | Archive a note | `200 OK` |
| `POST` | `/v1/notes/{note_id}/restore` | Restore an archived note | `200 OK` |
| `DELETE` | `/v1/notes/{note_id}` | Permanently delete a note | `204 No Content` |

The list endpoint accepts an optional `archived` boolean query parameter. It
defaults to `false`; set it to `true` to list archived notes. Results are
ordered by most recently updated first.

### Note representation

Successful create, get, update, archive, and restore responses return a note
with this shape:

```json
{
  "id": 1,
  "title": "Project update",
  "content": "Draft the release notes.",
  "archived": false,
  "createdAt": "2026-12-13T21:37:36.554942",
  "updatedAt": "2026-12-13T21:37:36.554942"
}
```

The list endpoint wraps note objects in an `items` array:

```json
{
  "items": []
}
```

### Validation

- `title` is required when creating a note, must contain at least one
  character, and cannot exceed 200 characters.
- `content` is required when creating a note and must contain at least one
  character.
- Updates may include `title`, `content`, or both. Omitted fields are left
  unchanged; provided values follow the same constraints as creation.
- `note_id` must identify an existing note.

## cURL examples

These commands are written for Windows PowerShell. Run them in a PowerShell
terminal after starting the API. Replace `1` in the note-specific URLs with
the `id` returned when you create a note.

### List active notes

```powershell
curl.exe -i "http://localhost:8000/v1/notes"
```

### List archived notes

```powershell
curl.exe -i "http://localhost:8000/v1/notes?archived=true"
```

### Create a note

```powershell
curl.exe -i -X POST "http://localhost:8000/v1/notes" -H "Content-Type: application/json" --data-raw '{"title":"Project update","content":"Draft the release notes."}'
```

Save the returned `id`; the following examples use `1`.

### Get a note

```powershell
curl.exe -i "http://localhost:8000/v1/notes/1"
```

### Update a note

Send either or both fields. This example updates the content only:

```powershell
curl.exe -i -X PATCH "http://localhost:8000/v1/notes/1" -H "Content-Type: application/json" --data-raw '{"content":"Review and publish the release notes."}'
```

### Archive a note

```powershell
curl.exe -i -X POST "http://localhost:8000/v1/notes/1/archive"
```

### Restore an archived note

```powershell
curl.exe -i -X POST "http://localhost:8000/v1/notes/1/restore"
```

### Permanently delete a note

This cannot be undone. A successful deletion returns `204 No Content` with an
empty response body.

```powershell
curl.exe -i -X DELETE "http://localhost:8000/v1/notes/1"
```

## Errors

Errors are returned as JSON with a `detail` field. Common status codes include:

| Status | Meaning |
| --- | --- |
| `404 Not Found` | No note exists with the requested ID |
| `405 Method Not Allowed` | The HTTP method is not supported for that path |
| `422 Unprocessable Entity` | Request data failed validation |

For example, requesting a missing note returns:

```json
{
  "detail": "Note not found"
}
```
