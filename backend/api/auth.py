from fastapi import APIRouter, HTTPException, Depends, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from datetime import timedelta
from sqlalchemy.ext.asyncio import AsyncSession

# Import dari layer Services & Core (Aman)
from backend.services.user_service import create_user, get_user_by_username, update_user_password
from backend.core.security import verify_password, create_access_token
from backend.core.database import get_session
from backend.core.deps import get_current_user
from backend.models.db_models import UserDB
from backend.models.user import User, UserCreate, Token
from backend.services.usage_limiter import consume_usage, private_subject_key
from backend.core.config import settings

router = APIRouter()

# Token URL ini hanya string referensi, tidak memicu import
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


@router.get("/me")
async def get_me(current_user: UserDB = Depends(get_current_user)):
    return {
        "id": str(current_user.id),
        "username": current_user.username,
        "email": current_user.email,
    }

@router.post("/register", response_model=User)
async def register(user: UserCreate, db: AsyncSession = Depends(get_session)):
    """
    Mendaftarkan user baru ke dalam sistem.
    """
    db_user = await create_user(db, user)
    if not db_user:
        raise HTTPException(
            status_code=400, 
            detail="Username atau Email sudah terdaftar"
        )
    
    # Return user model by converting UUID to string
    return User(
        id=str(db_user.id),
        username=db_user.username,
        email=db_user.email
    )

@router.post("/token", response_model=Token)
async def login_for_access_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_session)
):
    """
    Endpoint Login (OAuth2 Standard).
    Menerima username & password, mengembalikan JWT Token.
    """
    client_ip = request.client.host if request.client else "unknown"
    ip_allowed = await consume_usage(
        db,
        subject_key=private_subject_key("ip", client_ip),
        action="login",
        limit=settings.LOGIN_ATTEMPTS_PER_IP_PER_MINUTE,
        window="minute",
    )
    if not ip_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Terlalu banyak percobaan login. Coba lagi satu menit lagi.",
            headers={"Retry-After": "60"},
        )

    identity_ip_allowed = await consume_usage(
        db,
        subject_key=private_subject_key("identity_ip", f"{client_ip}\0{form_data.username}"),
        action="login_identity_ip",
        limit=settings.LOGIN_ATTEMPTS_PER_IDENTITY_IP_PER_15_MINUTES,
        window="15-minutes",
    )
    if not identity_ip_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Terlalu banyak percobaan login untuk kombinasi ini. Coba lagi 15 menit lagi.",
            headers={"Retry-After": "900"},
        )

    if len(form_data.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username atau password salah",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await get_user_by_username(db, form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username atau password salah",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Auto-upgrade OLD SHA256 hashes to bcrypt if they successfully authenticated
    if not user.hashed_password.startswith("$2"):
        await update_user_password(db, user, form_data.password)
        
    access_token_expires = timedelta(minutes=60 * 24) # 1 Hari
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}
