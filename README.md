# MediRescue AI – Predictive Medicine Supply Intelligence

**Smarter Medicine Inventory. Reduced Supply Risks. Better Healthcare Readiness.**

MediRescue AI is a healthcare supply intelligence platform designed to help hospitals, healthcare facilities, and medicine warehouses make informed inventory decisions.

The platform analyzes medicine inventory and consumption-related data to identify potential stockout risks, detect medicines approaching expiry, recommend redistribution between warehouses, and support procurement planning.

It combines a web-based dashboard, analytics engines, REST APIs, database integration, and role-based authentication in one platform.

---

## 1. Problem Statement

Healthcare facilities need reliable access to essential medicines. However, poor inventory visibility and inefficient supply planning can lead to several challenges:

- **Medicine stockouts:** Essential medicines may run out before replenishment.
- **Medicine wastage:** Medicines can expire before being used.
- **Uneven distribution:** One facility may have excess stock while another experiences shortages.
- **Procurement inefficiency:** Purchasing decisions may not adequately consider current inventory and demand.
- **Limited visibility:** Healthcare administrators need a consolidated view of inventory risks and supply recommendations.

MediRescue AI addresses these challenges through inventory analytics and intelligent supply recommendations.

## 2. Proposed Solution

MediRescue AI provides four core analytics engines:

1. Stockout Risk Analysis
2. Expiry Risk Analysis
3. Medicine Redistribution Recommendations
4. Procurement Recommendations

These engines process available inventory and supply-chain data and return structured insights through FastAPI endpoints.

The results can be viewed through a web-based analytics dashboard.

## 3. Key Features

### 3.1 Stockout Risk Analysis

Identifies medicines that may run out based on available inventory and consumption information.

The analysis considers:
- Current stock quantity
- Daily medicine consumption
- Safety stock requirements
- Estimated stock availability

**Objective:** Help facilities identify potential shortages early and plan replenishment.

### 3.2 Expiry Risk Analysis

Identifies medicine batches approaching their expiry dates.

The analysis considers:
- Medicine batch information
- Expiry dates
- Available stock quantities
- Remaining time before expiry

**Objective:** Reduce potential medicine wastage by highlighting inventory that requires attention.

### 3.3 Medicine Redistribution

Provides recommendations for transferring medicines between warehouses or healthcare facilities.

The engine evaluates inventory availability and potential shortages to identify possible redistribution opportunities.

**Objective:** Make better use of existing inventory before placing additional procurement orders.

### 3.4 Procurement Recommendations

Generates procurement recommendations based on inventory shortages and supply requirements.

The output includes information such as:
- Medicine and SKU
- Warehouse
- Supplier
- Current stock
- Shortage quantity
- Recommended order quantity
- Estimated procurement value

**Objective:** Support more informed purchasing and replenishment decisions.

---

## 4. User Roles and Access

MediRescue AI includes role-based authentication for two user categories.

| Role | Intended Responsibilities |
|---|---|
| Administrator | Manage and monitor the medicine supply system |
| Healthcare Staff | View inventory, submit medicine requests, and track request status |

### Administrator
The administrator workspace is designed for centralized supply management, inventory oversight, and request handling.

### Healthcare Staff
The staff workspace is designed to provide inventory visibility and support medicine requests for specific patients.

Authentication and user-role information are handled through the backend.

*Note: Individual inventory-management and request-workflow screens should be distinguished from features already connected to protected backend APIs.*

---

## 5. Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Data Processing | Pandas, NumPy |
| Authentication | Password hashing, token-based authentication |
| Web Server | Nginx |
| Cloud Deployment | AWS EC2 |
| API Documentation | FastAPI / Swagger UI |

---

## 6. System Architecture

The application follows a frontend–backend architecture.

```text
                 USER
                  |
                  v
          MEDIRESCUE FRONTEND
             HTML / CSS / JS
                  |
                  v
              NGINX
                  |
                  v
             FASTAPI
                  |
          +-------+-------+
          |               |
          v               v
     AUTHENTICATION   ANALYTICS APIs
          |               |
          |       +-------+-------+
          |       |       |       |
          |       v       v       v
          |    Stockout Expiry Redistribution
          |       |       |       |
          |       +-------+-------+
          |               |
          |               v
          |          Procurement
          |               |
          +-------+-------+
                  |
                  v
             SQLALCHEMY
                  |
                  v
              SQLITE DB
```

### Architecture Explanation

1. Users interact with the frontend through a web browser.
2. Nginx serves the frontend and forwards API requests to FastAPI.
3. FastAPI handles authentication and analytics requests.
4. Analytics engines process the available supply-chain data.
5. SQLAlchemy provides database connectivity and ORM functionality.
6. SQLite stores application data, including user and inventory-related records.

---

## 7. Backend API Endpoints

The analytics backend exposes the following REST endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API health/message endpoint |
| GET | `/api/stockout-risks` | Retrieve stockout risk analysis |
| GET | `/api/expiry-risks` | Retrieve expiry risk analysis |
| GET | `/api/redistribution` | Retrieve redistribution recommendations |
| GET | `/api/procurement` | Retrieve procurement recommendations |
| POST | `/api/auth/signup` | Register a user |
| POST | `/api/auth/login` | Authenticate a user |
| GET | `/api/auth/me` | Retrieve authenticated user information |

The authentication endpoints return token-based authentication responses. Protected operations require valid authentication and appropriate authorization.

### API Documentation

FastAPI automatically generates interactive API documentation.

Once the backend is running, open:

```text
http://127.0.0.1:8000/docs
```

---

## 8. Database Design

The application uses SQLite with SQLAlchemy ORM.

Core inventory-related database entities include:

| Entity | Description |
|---|---|
| Users | Stores user information, password hashes, roles, and account status |
| Facilities | Stores healthcare facility information |
| Medicines | Stores medicine details and categories |
| Inventory | Stores medicine quantities, batches, and expiry dates |
| Consumption | Stores medicine consumption records |

### Important Inventory Fields

- Facility ID
- Medicine ID
- Batch number
- Quantity
- Daily consumption
- Safety stock
- Expiry date

These fields support the inventory analytics and supply-planning functionality.

---

## 9. Project Structure

The repository is organized into separate frontend, backend, and data components.

```text
MediRescue/
│
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── auth.py
│   ├── auth_models.py
│   ├── operations.py
│   │
│   ├── engines/
│   │   ├── stockout.py
│   │   ├── expiry.py
│   │   ├── redistribution.py
│   │   └── procurement.py
│   │
│   └── requirements.txt
│
├── frontend/
│   ├── portal.html
│   ├── portal.css
│   ├── portal.js
│   ├── index.html
│   ├── dashboard.css
│   ├── dashboard.js
│   ├── admin.html
│   ├── staff.html
│   └── style.css
│
├── data/
│   └── Inventory and supply-chain datasets
│
└── README.md
```

*This is a logical overview of the application files; optional local files, backups, and database files may differ.*

---

## 10. Local Installation and Setup

### Prerequisites

- Python 3.9 or later
- pip
- Git
- A modern web browser

### Step 1: Clone the Repository

```bash
git clone https://github.com/Kl2400031949/MediRescue.git
cd MediRescue
```

### Step 2: Navigate to Backend

```bash
cd backend
```

### Step 3: Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Activate it on Linux/macOS:

```bash
source .venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install fastapi uvicorn pandas sqlalchemy python-multipart numpy
```

### Step 5: Configure Authentication Secret

Create a file named `.auth_secret` inside the backend directory containing a securely generated random secret.

Do not upload this file to GitHub.

### Step 6: Start the Backend

```bash
uvicorn main:app --reload
```

### Step 7: Open the Application

Open the frontend portal in your browser or serve the frontend through a local web server configured to forward `/api` requests to the FastAPI backend.

Backend API documentation:

```text
http://127.0.0.1:8000/docs
```

---

## 11. AWS Deployment

MediRescue AI has been deployed on an Amazon EC2 Linux instance.

### Deployment Components

- **Amazon EC2:** Hosts the application.
- **Nginx:** Serves frontend files and reverse-proxies API requests.
- **FastAPI + Uvicorn:** Runs the backend application.
- **SQLite:** Stores application data.
- **systemd:** Manages the backend as a persistent Linux service.

### Deployment Flow

```text
Public Browser
      |
      v
AWS EC2 - Port 80
      |
      v
    NGINX
      |
      +------> Frontend Files
      |
      +------> FastAPI Backend
                    |
                    v
                 SQLite
```

The backend is configured as a systemd service so it can restart automatically and continue running independently of an interactive EC2 Connect session.

---

## 12. Security Considerations

The application includes or uses the following security mechanisms:

- Password hashing instead of storing plain-text passwords.
- Token-based authentication.
- User-role information.
- Active-account checks.
- Backend-side authentication and authorization dependencies.
- Secret-based token signing.
- Separation of frontend and backend responsibilities.

**Deployment note:** The current demo uses HTTP. HTTPS, production-grade secret management, stricter CORS policies, rate limiting, and additional security testing should be completed before real-world deployment.

---

## 13. Current Scope and Limitations

MediRescue AI is a prototype and demonstration platform.

- Analytics operate on the available project datasets and configured inventory inputs.
- Recommendations are decision-support outputs, not guaranteed predictions of actual future demand.
- The project does not connect to live hospital inventory systems.
- Synthetic or demonstration data should not be interpreted as real patient or hospital records.
- Some inventory and medicine-request workflows may require further backend integration.
- The application is not a replacement for professional procurement decisions or clinical judgment.

---

## 14. Future Enhancements

Potential improvements include:

- Machine-learning-based medicine demand forecasting.
- Real-time inventory synchronization across facilities.
- Advanced medicine redistribution optimization.
- Automated low-stock notifications.
- Supplier integration and purchase-order workflows.
- Complete inventory upload and management APIs.
- End-to-end medicine request and fulfillment workflows.
- HTTPS and stronger production security.
- Scalable relational database deployment.

---

## 15. Project Impact

MediRescue AI explores how data analytics and software engineering can support healthcare supply-chain management.

By bringing stockout analysis, expiry monitoring, redistribution recommendations, and procurement planning into one platform, the project aims to improve inventory visibility and support better supply decisions.

**The goal: Essential medicines should be available when and where they are needed.**

---

## 16. Author

**Developed as a healthcare technology and predictive supply intelligence project.**

GitHub Repository: `Kl2400031949/MediRescue`

**MediRescue AI — Predictive Medicine Supply Intelligence**

*Smarter Inventory. Stronger Healthcare Readiness.*


---

## 17. Automated Testing

The backend includes automated tests using pytest and FastAPI TestClient.

### Test Coverage
- Authentication and input validation
- Dashboard and analytics API responses
- Role-based access checks
- Inventory management
- Medicine request lifecycle
- Stock validation and inventory audit

### Run Tests

From the backend directory:

```bash
python -m pytest tests/ -v
```

### Latest Test Results
- Total tests: 27
- Passed: 27
- Failed: 0

JUnit XML report: `backend/reports/junit.xml`

Detailed testing documentation: `backend/tests/README.md`

Tests use a separate temporary SQLite database.
