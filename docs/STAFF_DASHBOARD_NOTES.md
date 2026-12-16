# Staff dashboard — frontend prototype (V3)

Purpose: give HomeEase staff a read-only view of fictional service requests.

## Current implementation
- Static dataset of six fictional requests in `frontend/staff.js`
- Summary cards for total/new/in-progress/completed requests
- Search by request ID, customer, email, service, city, or description
- Filters for status and service type
- Read-only details panel
- Responsive table with horizontal scrolling

## Not implemented
- Authentication or authorization (required before any real staff access)
- Backend/API/database integration
- Real service-request submissions, live updates, or status editing
- Persistence; customer chatbot and staff dashboard are independent demos

## Proposed integration contract (discuss with Syed; not yet implemented)
- `GET /api/staff/requests` — authenticated list of requests
- `GET /api/staff/requests/{id}` — authenticated request details
- `POST /api/requests` — customer-submitted validated request

Do not commit API keys or real customer information.
