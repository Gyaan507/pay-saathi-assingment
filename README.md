# Takaada Integration Service

A local integration service that fetches customer, invoice, and payment data from an external accounting API, stores it in a relational database, and exposes financial insights.

## Setup Instructions

### 1. Clone the Repository

```bash
git clone <repository-url>
cd takaada-integration-service
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install fastapi uvicorn sqlalchemy httpx pydantic
```

### 4. Run the Server

```bash
uvicorn main:app --reload
```

### 5. Access the API Documentation

Open your browser and navigate to `http://127.0.0.1:8000/docs` to view the Swagger UI and test the endpoints.

## Testing the Flow

1. **Execute POST /sync/customers** to fetch and store customers.
2. **Execute POST /sync/invoices** to fetch and store invoices.
3. **Execute POST /sync/payments** to fetch and store payments.
4. **Execute GET /insights/customers/{customer_id}** (try `cust_001` or `cust_002`) to view calculated financial insights.

## Design Decisions & Architecture

### Database Choice (SQLite)

Selected SQLite with SQLAlchemy for ease of setup and testing. It requires no external database servers, making it simple to evaluate.

### Separation of Concerns

- **models.py**: Defines the database schema.
- **schemas.py**: Handles Pydantic data validation.
- **crud.py**: Manages database transactions.
- **external_api.py**: Manages outbound HTTP requests.

### Handling Integration Challenges

**Idempotency (Upserts)**
- Used SQLAlchemy's `db.merge()` during the sync process. If a sync is triggered multiple times, it updates existing records instead of throwing duplicate key errors.

**Fault Tolerance**
- Outbound requests use explicit timeouts via `httpx`. Database commits are wrapped in try/except blocks with `db.rollback()` to ensure a single malformed record does not crash the entire batch sync.
