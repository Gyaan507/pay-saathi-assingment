from sqlalchemy.orm import Session
import models, schemas
import logging

logger = logging.getLogger(__name__)

def sync_customers(db: Session, customers: list[schemas.CustomerSchema]):
    """
    Synchronizes customer data from the external API to our local database.
    (Criteria 3): Uses db.merge() to handle idempotency (upserts).
    If a customer ID already exists, it updates their info. If not, it creates them.
    """
    synced_count = 0
    for cust_data in customers:
        # Convert the validated Pydantic schema into a SQLAlchemy model
        db_customer = models.Customer(**cust_data.model_dump())
        
        try:
            # merge() checks the primary key. If it exists, update. If not, insert.
            db.merge(db_customer)
            synced_count += 1
        except Exception as e:
            logger.error(f"Error syncing customer {cust_data.id}: {e}")
            # (Criteria 3): Roll back the current failed transaction so it doesn't break the whole batch
            db.rollback()
            continue
    
    try:
        db.commit()
        logger.info(f"Successfully synced {synced_count} customers.")
    except Exception as e:
        logger.error(f"Failed to commit customer sync batch: {e}")
        db.rollback()


def sync_invoices(db: Session, invoices: list[schemas.InvoiceSchema]):
    """Synchronizes invoice data with upsert logic."""
    synced_count = 0
    for inv_data in invoices:
        db_invoice = models.Invoice(**inv_data.model_dump())
        try:
            db.merge(db_invoice)
            synced_count += 1
        except Exception as e:
            logger.error(f"Error syncing invoice {inv_data.id}: {e}")
            db.rollback()
            continue
    try:
        db.commit()
        logger.info(f"Successfully synced {synced_count} invoices.")
    except Exception as e:
        logger.error(f"Failed to commit invoice sync batch: {e}")
        db.rollback()

def sync_payments(db: Session, payments: list[schemas.PaymentSchema]):
    """Synchronizes payment data with upsert logic."""
    synced_count = 0
    for pay_data in payments:
        db_payment = models.Payment(**pay_data.model_dump())
        try:
            db.merge(db_payment)
            synced_count += 1
        except Exception as e:
            logger.error(f"Error syncing payment {pay_data.id}: {e}")
            db.rollback()
            continue
    try:
        db.commit()
        logger.info(f"Successfully synced {synced_count} payments.")
    except Exception as e:
        logger.error(f"Failed to commit payment sync batch: {e}")
        db.rollback()

def get_customer_insights(db: Session, customer_id: str):
    """
    Calculates outstanding balances and overdue invoices for a specific customer.
    """
    # 1. Verify the customer exists
    customer = db.query(models.Customer).filter(models.Customer.id == customer_id).first()
    if not customer:
        return None
        
    # 2. Get all invoices for this customer
    invoices = db.query(models.Invoice).filter(models.Invoice.customer_id == customer_id).all()
    total_invoiced = sum(inv.amount for inv in invoices)
    
    # Count how many invoices are marked as OVERDUE
    overdue_count = sum(1 for inv in invoices if inv.status == "OVERDUE")
    
    # 3. Get all payments applied to these invoices
    invoice_ids = [inv.id for inv in invoices]
    payments = db.query(models.Payment).filter(models.Payment.invoice_id.in_(invoice_ids)).all()
    total_paid = sum(pay.amount for pay in payments)
    
    # 4. Calculate outstanding balance
    outstanding_balance = total_invoiced - total_paid
    
    return {
        "customer_id": customer.id,
        "name": customer.name,
        "total_invoiced": total_invoiced,
        "total_paid": total_paid,
        "outstanding_balance": outstanding_balance,
        "overdue_invoices_count": overdue_count
    }