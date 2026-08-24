# Project Tracker

A small multi-tenant project and task tracker built with Django and Django REST Framework.

## Setup

Python 3.12 or newer is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

The app will be available at <http://127.0.0.1:8000/>.

Demo login:

- Username: `demo`
- Password: `demo-pass`

Run the tests with:

```bash
python manage.py test
```

## API

The API uses Django session authentication. Since the browser UI is served by Django, sessions provide login and CSRF protection without adding token management that this project does not need. All routes are under `/api/v1/`.

| Method | Endpoint | Notes |
| --- | --- | --- |
| GET | `organizations/` | Organizations for the current user |
| GET | `organizations/{org_id}/members/` | Members available for task assignment |
| GET, POST | `organizations/{org_id}/projects/` | Only admins can create projects |
| GET, POST | `organizations/{org_id}/projects/{project_id}/tasks/` | Viewers cannot create tasks |
| GET, PUT, PATCH | `organizations/{org_id}/projects/{project_id}/tasks/{task_id}/` | Viewers are read-only |
| POST | `organizations/{org_id}/projects/{project_id}/tasks/{task_id}/done/` | Marks a task as done |

Task lists can be filtered with `status` and `assignee`:

```text
?status=in_progress&assignee=3
```

## Notes

Users can belong to more than one organization and can have a different role in each one. Project and task queries are scoped through the organization, so knowing an object ID is not enough to access another tenant's data.

The project list includes the number of open tasks and the usernames of assigned users. It uses a filtered count and a single prefetch, so the number of queries does not grow with the number of projects. The query count is covered by a test.

Task assignees are checked in both the API serializer and the model. A user cannot be assigned to a task unless they belong to the project's organization.

SQLite is used to keep setup simple. For production I would switch to PostgreSQL, move configuration to environment variables, add pagination to task lists, and serve the application through a production WSGI or ASGI server.

The test suite focuses on permissions, tenant isolation, task validation, filtering, and query performance rather than broad coverage.
