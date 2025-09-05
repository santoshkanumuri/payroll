# Pay-Role Project

A Django-based payroll management system.

## Environment Variables

Before running the application, you need to set up the following environment variables for Matrix COSEC REST API:

```bash
# Matrix COSEC REST API
COSEC_BASE_URL=http://<COSEC_HOST>/cosec/api.svc/v2
COSEC_USERNAME=<user>
COSEC_PASSWORD=<pass>
```

Replace the placeholders:
- `<COSEC_HOST>` with your COSEC server hostname
- `<user>` with your COSEC API username
- `<pass>` with your COSEC API password

## Prerequisites

- Python 3.x
- pip (Python package installer)

## Setup Instructions

1. Clone the repository:
```bash
git clone <repository-url>
cd pay-role
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
```

3. Activate the virtual environment:
- Windows:
```bash
.\venv\Scripts\activate
```
- Unix/MacOS:
```bash
source venv/bin/activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Apply database migrations:
```bash
python manage.py migrate
```

6. Create a superuser (admin) account:
```bash
python manage.py createsuperuser
```

7. Run the development server:
```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## Project Structure

- `core/` - Main application directory containing business logic
  - `services/` - Service layer for external integrations
  - `utils/` - Utility functions for attendance and payroll
- `templates/` - HTML templates
- `payroll_bio/` - Project settings and configuration
