from fastapi import Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.repositories.supplier_repository import SupplierRepository
from app.repositories.buyer_repository import BuyerRepository
from app.repositories.proposal_repository import ProposalRepository
from app.repositories.machine_repository import MachineRepository
from app.services.supplier_service import SupplierService
from app.services.buyer_service import BuyerService
from app.services.proposal_service import ProposalService

def get_supplier_repo(db: Session = Depends(get_db)) -> SupplierRepository:
    return SupplierRepository(db)

def get_supplier_service(repo: SupplierRepository = Depends(get_supplier_repo)) -> SupplierService:
    return SupplierService(repo)

def get_buyer_repo(db: Session = Depends(get_db)) -> BuyerRepository:
    return BuyerRepository(db)

def get_buyer_service(repo: BuyerRepository = Depends(get_buyer_repo)) -> BuyerService:
    return BuyerService(repo)

def get_machine_repo(db: Session = Depends(get_db)) -> MachineRepository:
    return MachineRepository(db)

def get_proposal_repo(db: Session = Depends(get_db)) -> ProposalRepository:
    return ProposalRepository(db)

def get_proposal_service(prop_repo: ProposalRepository = Depends(get_proposal_repo),
                         sup_repo: SupplierRepository = Depends(get_supplier_repo),
                         mach_repo: MachineRepository = Depends(get_machine_repo),
                         buy_repo: BuyerRepository = Depends(get_buyer_repo)) -> ProposalService:
    return ProposalService(prop_repo, sup_repo, mach_repo, buy_repo)

from fastapi.security import OAuth2PasswordBearer
from fastapi import HTTPException, status
from jose import jwt, JWTError
from app.core.security import SECRET_KEY, ALGORITHM
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return {"username": username, "role": "Admin"} # Mocked user return
