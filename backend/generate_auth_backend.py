import os

base_dir = 'd:/project/WI_supplier/backend/app'
core_dir = os.path.join(base_dir, 'core')
api_dir = os.path.join(base_dir, 'api')
os.makedirs(core_dir, exist_ok=True)

# 1. security.py
with open(os.path.join(core_dir, 'security.py'), 'w') as f:
    f.write("from datetime import datetime, timedelta\n")
    f.write("from typing import Any, Union\n")
    f.write("from jose import jwt\n")
    f.write("from passlib.context import CryptContext\n")
    f.write("from pydantic import BaseModel\n\n")
    f.write("pwd_context = CryptContext(schemes=[\"bcrypt\"], deprecated=\"auto\")\n")
    f.write("ALGORITHM = \"HS256\"\n")
    f.write("SECRET_KEY = \"supersecretkey_dontuseinproduction\"\n\n")
    f.write("def verify_password(plain_password: str, hashed_password: str) -> bool:\n")
    f.write("    return pwd_context.verify(plain_password, hashed_password)\n\n")
    f.write("def get_password_hash(password: str) -> str:\n")
    f.write("    return pwd_context.hash(password)\n\n")
    f.write("def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:\n")
    f.write("    if expires_delta:\n")
    f.write("        expire = datetime.utcnow() + expires_delta\n")
    f.write("    else:\n")
    f.write("        expire = datetime.utcnow() + timedelta(minutes=15)\n")
    f.write("    to_encode = {\"exp\": expire, \"sub\": str(subject)}\n")
    f.write("    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)\n")

# 2. Add auth deps to deps.py
deps_path = os.path.join(api_dir, 'deps.py')
with open(deps_path, 'a') as f:
    f.write("\nfrom fastapi.security import OAuth2PasswordBearer\n")
    f.write("from fastapi import HTTPException, status\n")
    f.write("from jose import jwt, JWTError\n")
    f.write("from app.core.security import SECRET_KEY, ALGORITHM\n")
    f.write("oauth2_scheme = OAuth2PasswordBearer(tokenUrl=\"/api/auth/login\")\n\n")
    f.write("def get_current_user(token: str = Depends(oauth2_scheme)):\n")
    f.write("    credentials_exception = HTTPException(\n")
    f.write("        status_code=status.HTTP_401_UNAUTHORIZED,\n")
    f.write("        detail=\"Could not validate credentials\",\n")
    f.write("        headers={\"WWW-Authenticate\": \"Bearer\"},\n")
    f.write("    )\n")
    f.write("    try:\n")
    f.write("        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])\n")
    f.write("        username: str = payload.get(\"sub\")\n")
    f.write("        if username is None:\n")
    f.write("            raise credentials_exception\n")
    f.write("    except JWTError:\n")
    f.write("        raise credentials_exception\n")
    f.write("    return {\"username\": username, \"role\": \"Admin\"} # Mocked user return\n")

# 3. auth_router.py
with open(os.path.join(api_dir, 'auth_router.py'), 'w') as f:
    f.write("from fastapi import APIRouter, Depends, HTTPException, status\n")
    f.write("from fastapi.security import OAuth2PasswordRequestForm\n")
    f.write("from datetime import timedelta\n")
    f.write("from app.core.security import verify_password, get_password_hash, create_access_token\n")
    f.write("from app.api.deps import get_current_user\n\n")
    f.write("router = APIRouter(prefix=\"/api/auth\", tags=[\"Authentication\"])\n\n")
    f.write("# Mock DB since we can't alter ERP tables\n")
    f.write("MOCK_USERS = {\n")
    f.write("    \"admin\": {\"password\": get_password_hash(\"admin123\"), \"role\": \"Admin\"},\n")
    f.write("    \"viewer\": {\"password\": get_password_hash(\"viewer123\"), \"role\": \"Viewer\"}\n")
    f.write("}\n\n")
    f.write("@router.post(\"/login\")\n")
    f.write("def login(form_data: OAuth2PasswordRequestForm = Depends()):\n")
    f.write("    user = MOCK_USERS.get(form_data.username)\n")
    f.write("    if not user or not verify_password(form_data.password, user[\"password\"]):\n")
    f.write("        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=\"Incorrect username or password\")\n")
    f.write("    access_token = create_access_token(subject=form_data.username, expires_delta=timedelta(minutes=30))\n")
    f.write("    return {\"access_token\": access_token, \"token_type\": \"bearer\"}\n\n")
    f.write("@router.get(\"/me\")\n")
    f.write("def read_users_me(current_user: dict = Depends(get_current_user)):\n")
    f.write("    return current_user\n")

# 4. Add auth_router to main.py
main_path = os.path.join(base_dir, 'main.py')
with open(main_path, 'r') as f:
    main_content = f.read()
main_content = main_content.replace("from app.api import health_router", "from app.api import health_router, auth_router")
main_content = main_content.replace("app.include_router(health_router.router)", "app.include_router(health_router.router)\napp.include_router(auth_router.router)")
with open(main_path, 'w') as f:
    f.write(main_content)

print("Backend auth logic generated.")
