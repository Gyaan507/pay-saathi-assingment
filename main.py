from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import models
import crud
from database import engine, SessionLocal
from external_api import ExternalAccountingClient
from schemas import CustomerSchema, InvoiceSchema, PaymentSchema, CustomerInsights 

# Create database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Takaada Integration Service")

# Setup the external client 
EXTERNAL_API_URL = "http://127.0.0.1:8000/mock" 
client = ExternalAccountingClient(base_url=EXTERNAL_API_URL)

# Dependency to safely manage database sessions
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Service is running!"}



# MOCK EXTERNAL API ENDPOINTS

@app.get("/mock/customers", response_model=List[CustomerSchema])
def mock_external_customers():
    """Mock endpoint simulating the external accounting system."""
    return [
        {"id": "cust_001", "name": "Gyaneshwar kumar", "email": "gyaan@example.com"},
        {"id": "cust_002", "name": "MS Dhoni", "email": "msd@example.com"},
        {"id": "cust_003", "name": "Ben 10", "email": "ben10@example.com"},
    ]

@app.get("/mock/invoices", response_model=List[InvoiceSchema])
def mock_external_invoices():
    return [
        {"id": "inv_001", "customer_id": "cust_001", "amount": 1000.0, "status": "OVERDUE", "due_date": "2025-10-01"},
        {"id": "inv_002", "customer_id": "cust_002", "amount": 500.0, "status": "UNPAID", "due_date": "2024-12-01"},
        {"id": "inv_003", "customer_id": "cust_003", "amount": 460.0, "status": "PAID", "due_date": "2024-10-01"},
    ]

@app.get("/mock/payments", response_model=List[PaymentSchema])
def mock_external_payments():
    return [
        {"id": "pay_001", "invoice_id": "inv_001", "amount": 200.0, "payment_date": "2025-10-15T10:00:00"},
        {"id": "pay_002", "invoice_id": "inv_003", "amount": 460.0, "payment_date": "2025-10-15T10:00:00"},
    ]




@app.post("/sync/customers")
async def trigger_customer_sync(db: Session = Depends(get_db)):
    """Endpoint to manually trigger a synchronization of customers."""
    customers = await client.fetch_customers()
    if not customers:
        raise HTTPException(status_code=502, detail="Failed to fetch customers.")
        
    crud.sync_customers(db, customers)
    return {"message": f"Successfully synced {len(customers)} customers."}

@app.post("/sync/invoices")
async def trigger_invoice_sync(db: Session = Depends(get_db)):
    invoices = await client.fetch_invoices()
    if not invoices:
        raise HTTPException(status_code=502, detail="Failed to fetch invoices.")
    crud.sync_invoices(db, invoices)
    return {"message": f"Successfully synced {len(invoices)} invoices."}

@app.post("/sync/payments")
async def trigger_payment_sync(db: Session = Depends(get_db)):
    payments = await client.fetch_payments()
    if not payments:
        raise HTTPException(status_code=502, detail="Failed to fetch payments.")
    crud.sync_payments(db, payments)
    return {"message": f"Successfully synced {len(payments)} payments."}

@app.get("/insights/customers/{customer_id}", response_model=CustomerInsights)
def get_customer_insights_endpoint(customer_id: str, db: Session = Depends(get_db)):
    """
    Returns basic credit insights about a customer, including outstanding balances 
    and overdue invoices.
    """
    insights = crud.get_customer_insights(db, customer_id)
    if not insights:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found.")
    
    return insights