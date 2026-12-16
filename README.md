# Full-Stack Task Management App

A take-home task manager with a Flutter client and a Django REST Framework API. Each task can depend on one other task. Many tasks can share the same blocker.

---

## Key Features

*   **Full CRUD Operations:** Create, read, update, and delete tasks with a seamless and intuitive UI.
*   **Task dependencies:** Implement "Blocked By" relationships. A task is visually de-emphasized and non-interactive until its blocker is complete.
*   **Debounced Autocomplete Search:** Efficiently search for tasks by title. A 300ms debounce is implemented to optimize API calls, and a custom widget highlights matching text.
*   **Stateful Filtering:** Filter the task list by status (To-Do, In Progress, Done) using interactive Material 3 filter chips.
*   **Draft Persistence:** Unsaved new task descriptions are automatically saved to local storage, preventing data loss on accidental app closure.
*   **Optimistic UI with Undo:** Swipe to delete with an "Undo" option. The delete request is only sent to the server if the user doesn't cancel, saving server resources and improving UX.
*   **Simulated Latency Handling:** All create/update actions feature a 2-second delay with a non-blocking loading indicator to simulate real-world network conditions and prevent duplicate submissions.

---

## Tech Stack

| Area         | Technologies & Libraries                                                                                                                              |
| :----------- | :---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Frontend** | Flutter, Dart, `provider` (State Management), `http`, `shared_preferences`, `intl`, `google_fonts`                                                  |
| **Backend**  | Python, Django, Django REST Framework, SQLite3                                                        |
| **API & Docs** | `drf-spectacular` (for OpenAPI 3.0 / Swagger UI)                                                                                                      |

## Getting Started

### Dependency rules

The API checks dependencies on POST, PUT and PATCH. Omitting `blocked_by` on PATCH preserves the existing relationship. Set it to `null` to remove the relationship. Deleting a blocker also clears the reference.

- If A blocks B, finish A before marking B done. A completed task cannot become a new blocker.
- The client may resend the existing blocker ID when it submits a full update after A finishes.
- Reopen completed dependents before reopening their blocker.
- Self-references, indirect cycles and links into existing loops are rejected with HTTP 400.

The [serializer](backend/tasks/serializers.py) follows one parent at a time and remembers visited IDs. Checking a changed dependency takes O(depth) space and time and can make one database read per ancestor. SQLite uses immediate transactions for API writes to keep validation and saving together. This trades write concurrency for consistency on the local assignment database. Direct ORM or admin changes bypass serializer validation.

Run `python manage.py test` from `backend/` for the [API tests](backend/tasks/tests.py). [GitHub Actions](https://github.com/harshnmishra01/Flodo-AI-Assignment/actions) also checks migration drift. The development settings are intended for local use.

### Prerequisites

*   **Backend:** Python 3.12+
*   **Frontend:** Flutter SDK (Stable channel), an IDE (like VS Code or Android Studio), and a target device (Emulator, Physical Device, or Chrome for web).

### Backend Setup

```bash
# Clone the repository
git clone https://github.com/harshnmishra01/Flodo-AI-Assignment.git
cd Flodo-AI-Assignment/backend

# Create and activate a virtual environment
python -m venv venv
# On Windows: venv\Scripts\activate
# On macOS/Linux: source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
python manage.py migrate

# Create a superuser for the admin panel
python manage.py createsuperuser

# (Optional) Seed the database with sample data
python manage.py seed_data

# Run the development server
python manage.py runserver
```
The backend will be available at `http://127.0.0.1:8000`.

### Frontend Setup

```bash
# Navigate to the frontend directory
cd ../frontend

# Install dependencies
flutter pub get

# Run the application on Chrome
# (Ensure the backend server is running first)
flutter run -d chrome

# On emulator
flutter run
```

## API Documentation

The API is fully documented using OpenAPI 3.0. Once the backend server is running, you can access the interactive Swagger UI at:

**http://127.0.0.1:8000/api/docs/**

The Django admin panel is also available at `http://127.0.0.1:8000/admin/`.

## Development Process & AI Collaboration

This project was developed using a pair-programming methodology with AI (Google's Gemini) to accelerate debugging, explore alternative UI patterns, and refine state management logic.

*   **What was built manually:** The core application architecture, Django data models, API endpoints, baseline Flutter UI, and the primary business logic (including "Blocked By" dependencies and debounced search) were designed and implemented by the developer.
*   **How AI assisted:**
    *   **Debugging:** Resolved complex widget tree exceptions (e.g., `A dismissed Dismissible widget is still part of the tree`) by identifying async timing conflicts between the UI and backend calls.
    *   **UI Refinement:** Suggested using `InputDecorator` to achieve visual consistency for the date picker, based on screenshots and code context.
    *   **UX Enhancements:** Helped structure the "Undo" feature for deletions, moving from a simple delete to a more user-friendly, recoverable action.