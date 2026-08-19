import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.core.config import settings
from app.db.database import engine

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi import Request
from sqlalchemy.exc import SQLAlchemyError

from app.api import health_router, auth_router, whatsapp_router, supplier_router, buyer_router, machine_router, quotation_router, proposal_router
from app.api import waiting_list_router
from app.api import whatsapp_inbox_router
from app.api.responses import error_response


# Configure basic logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Supplier Proposal Management API", version="1.0.0")

@app.exception_handler(404)
async def not_found_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=404, content=error_response("Record not found"))

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content=error_response("Validation Error", errors=exc.errors()))

@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error(f"Database error: {exc}")
    return JSONResponse(status_code=500, content=error_response("Database Error"))

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unexpected error: {exc}")
    return JSONResponse(status_code=500, content=error_response("Internal Server Error"))

app.include_router(health_router.router)
app.include_router(auth_router.router)
app.include_router(whatsapp_router.router)
app.include_router(supplier_router.router)
app.include_router(buyer_router.router)
app.include_router(machine_router.router)
app.include_router(quotation_router.router)
app.include_router(proposal_router.router)
app.include_router(waiting_list_router.router)
app.include_router(whatsapp_inbox_router.router)


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5173", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.on_event("startup")
def startup_event():
    try:
        with engine.connect() as connection:
            logger.info("✓ Connected to Microsoft SQL Server")
            logger.info(f"✓ Database : {settings.DB_DATABASE}")
            
            # Print available databases
            result = connection.execute(text("SELECT name FROM sys.databases"))
            databases = [row[0] for row in result]
            logger.info("Available Databases:")
            for db in databases:
                logger.info(f"  - {db}")
    except Exception as e:
        logger.error(f"Failed to connect to the database: {e}")
