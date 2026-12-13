# BlueStaqAssessment
Note-Taking App Assessment

# Notes Archiving API (REST)

📌 A simple REST API for a note-taking app that supports:
- Creating notes
- Updating notes
- Archiving notes
- Retrieving active and archived notes
- Restoring and deleting notes

---

## 🚀 Base URL
`/v1`

Example:
- `https://api.example.com/v1/notes`

---

## 📋 Endpoints

### 1) Create a Note
**POST** `/notes`

**Body**
```json
{
  "title": "Meeting notes",
  "content": "Discuss roadmap and timeline."
}
