\# LeaveDesk – Leave and Work From Home Management API



\## 1. Project Overview



LeaveDesk is a backend REST API developed using Python, FastAPI, and PostgreSQL. It manages employee leave requests, Work From Home (WFH) requests, manager approvals, authentication, and CSV reports.



\## 2. Technology Stack



\- Python 3.11+

\- FastAPI

\- PostgreSQL

\- SQLAlchemy 2.x

\- Pydantic

\- JWT authentication

\- bcrypt password hashing

\- Alembic database migrations

\- Pytest and FastAPI TestClient



\## 3. Project Structure



```text

LeaveDesk/

├── app/

│   ├── routers/

│   │   ├── auth.py

│   │   ├── leaves.py

│   │   ├── wfh.py

│   │   ├── manager.py

│   │   └── reports.py

│   ├── config.py

│   ├── database.py

│   ├── dependencies.py

│   ├── models.py

│   ├── schemas.py

│   ├── security.py

│   └── main.py

├── migrations/

├── tests/

├── logs/

├── .env

├── .gitignore

├── alembic.ini

├── requirements.txt

├── seed.py

└── README.md

```



\## 4. Setup Instructions



\### Prerequisites



\- Python 3.11 or higher

\- PostgreSQL

\- Git



\### Clone the repository



```bash

git clone <repository-url>

cd LeaveDesk

```



\### Create and activate a virtual environment



Windows PowerShell:



```powershell

python -m venv .venv

.venv\\Scripts\\Activate.ps1

```



\### Install dependencies



```powershell

pip install -r requirements.txt

```



\### Configure environment variables



Create a `.env` file in the project root:



```env

DB\_USER=postgres

DB\_PASSWORD=your\_password

DB\_HOST=localhost

DB\_PORT=5433

DB\_NAME=leavedesk



SECRET\_KEY=your\_secure\_secret\_key

ALGORITHM=HS256

ACCESS\_TOKEN\_EXPIRE\_MINUTES=60

```



Use your own PostgreSQL credentials and a secure secret key. Do not commit `.env` to GitHub.



\### Create the database



Create a PostgreSQL database named `leavedesk`.



\### Apply database migrations



```powershell

alembic upgrade head

```



\### Seed initial users



```powershell

python seed.py

```



\### Start the application



```powershell

uvicorn app.main:app --reload

```



API documentation:



http://127.0.0.1:8000/docs



\## 5. Seed Users



| Name | Email | Role | Password |

|---|---|---|---|

| Priya Manager | priya.manager@leavedesk.test | Manager | Manager@123 |

| Arjun Employee | arjun@leavedesk.test | Employee | Employee@123 |

| Meera Employee | meera@leavedesk.test | Employee | Employee@123 |



These are development/test credentials. Change passwords before any production deployment.



\## 6. Main API Features



\### Authentication

\- `POST /auth/login`

\- `GET /auth/me`



\### Leave Management

\- `POST /leaves`

\- `GET /leaves/me`

\- `POST /leaves/{leave\_id}/cancel`



\### Work From Home

\- `POST /wfh`

\- `GET /wfh/me`

\- `POST /wfh/{wfh\_id}/cancel`



\### Manager Operations

\- `GET /manager/requests`

\- `POST /manager/leaves/{leave\_id}/approve`

\- `POST /manager/leaves/{leave\_id}/reject`

\- `POST /manager/wfh/{wfh\_id}/approve`

\- `POST /manager/wfh/{wfh\_id}/reject`



\### Reports

\- `GET /reports/leaves`



\## 7. Testing



Run the automated test suite:



```powershell

python -m pytest -v

```



The current test suite contains 29 tests covering authentication, leave requests, WFH requests, manager permissions, approval workflows, and CSV reports.



Latest test result: \*\*29 passed\*\*.



\## 8. Design Decisions and Assumptions



\- JWT bearer tokens are used for authenticated API access.

\- Passwords are stored as bcrypt hashes.

\- Employees can access and manage only their own requests.

\- Managers can manage requests belonging only to their direct reports.

\- Full-day leave counts as 1 day; half-day leave counts as 0.5 day.

\- Hour-based leave accepts only whole hours from 1 to 3, with 8 hours treated as one working day.

\- WFH duration is limited to two working days.

\- Pending and approved requests are considered active for overlap validation.

\- CSV reports cover the previous six calendar months through the current date.



\## 9. Possible Future Improvements



\- Add refresh-token support.

\- Add pagination for large request lists.

\- Add automated email notifications.

\- Add structured application monitoring.

\- Add role-based audit history.

\- Add deployment using Docker.



\## 10. Development Effort



Implementation and testing were divided into authentication, database models, leave management, WFH management, manager operations, reporting, and automated testing.



The automated test suite currently passes all 29 tests.

