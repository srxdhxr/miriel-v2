"""
Authentication endpoints for login, token refresh, and user management
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.auth_service import auth_service
from app.api.dependencies.auth import get_current_user, get_current_active_user
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LoginErrorResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    LogoutResponse,
    CurrentUserResponse,
    ChangePasswordRequest,
    ChangePasswordResponse
)
from app.core.security import hash_password, validate_password_strength

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/login", response_model=LoginResponse)
def login(
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return access/refresh tokens
    
    This endpoint:
    1. Validates email and password
    2. Creates JWT access and refresh tokens
    3. Returns user information and tokens
    """
    logger.info(f"🔐 Login attempt for: {login_data.email}")
    
    try:
        # Perform login
        user_info, tokens, error = auth_service.login_user(
            email=login_data.email,
            password=login_data.password,
            remember_me=login_data.remember_me,
            db=db
        )
        
        if error:
            logger.warning(f"❌ Login failed for {login_data.email}: {error}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=error
            )
        
        logger.info(f"✅ Login successful for: {login_data.email}")
        
        return LoginResponse(
            user=user_info,
            tokens=tokens
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Login error for {login_data.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed due to server error"
        )


@router.post("/refresh", response_model=RefreshTokenResponse)
def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    """
    Refresh access token using refresh token
    
    This endpoint:
    1. Validates the refresh token
    2. Creates a new access token
    3. Returns the new access token
    """
    logger.info("🔄 Token refresh attempt")
    
    try:
        # Refresh the token
        new_access_token = auth_service.refresh_user_token(
            refresh_token=refresh_data.refresh_token,
            db=db
        )
        
        if not new_access_token:
            logger.warning("❌ Token refresh failed: Invalid refresh token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )
        
        logger.info("✅ Token refreshed successfully")
        
        return RefreshTokenResponse(
            access_token=new_access_token,
            expires_in=3600  # 1 hour in seconds
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Token refresh error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )


@router.post("/logout", response_model=LogoutResponse)
def logout(
    current_user=Depends(get_current_user)
):
    """
    Logout user (invalidate tokens)
    
    Note: In this basic implementation, we just verify the user is authenticated.
    In production, you might want to implement token blacklisting.
    """
    logger.info(f"🚪 Logout for user: {current_user.email}")
    
    # In a production system, you would:
    # 1. Add the refresh token to a blacklist
    # 2. Optionally add the access token to a blacklist
    # 3. Clear any server-side session data
    
    return LogoutResponse()


@router.get("/me", response_model=CurrentUserResponse)
def get_current_user_info(
    current_user=Depends(get_current_active_user)
):
    """
    Get current authenticated user information
    
    This endpoint returns the user's profile information including:
    - User details (id, name, email, role)
    - Tenant information
    - Account status
    """
    logger.info(f"👤 Getting user info for: {current_user.email}")
    
    try:
        user_info = auth_service.create_user_info(current_user)
        
        return CurrentUserResponse(
            user=user_info
        )
        
    except Exception as e:
        logger.error(f"❌ Error getting user info: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )


@router.post("/change-password", response_model=ChangePasswordResponse)
def change_password(
    password_data: ChangePasswordRequest,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Change user password
    
    This endpoint:
    1. Validates the current password
    2. Validates the new password strength
    3. Updates the password hash in the database
    """
    logger.info(f"🔑 Password change request for: {current_user.email}")
    
    try:
        # Validate passwords match
        password_data.validate_passwords_match()
        
        # Validate current password
        from app.core.security import verify_password
        if not verify_password(
            password_data.current_password, 
            current_user.password_salt, 
            current_user.password_hash
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )
        
        # Validate new password strength
        is_valid, error_message = validate_password_strength(password_data.new_password)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"New password validation failed: {error_message}"
            )
        
        # Hash new password
        new_password_hash, new_password_salt = hash_password(password_data.new_password)
        
        # Update user password
        current_user.password_hash = new_password_hash
        current_user.password_salt = new_password_salt
        
        db.commit()
        
        logger.info(f"✅ Password changed successfully for: {current_user.email}")
        
        return ChangePasswordResponse()
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Password change error for {current_user.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password change failed"
        )


@router.get("/verify-token")
def verify_token(
    current_user=Depends(get_current_user)
):
    """
    Verify if the provided token is valid
    
    This endpoint can be used by frontend applications to check
    if a stored token is still valid without getting full user info.
    """
    return {
        "valid": True,
        "user_id": current_user.id,
        "email": current_user.email,
        "tenant_id": current_user.tenant_id
    }


# Health check for auth service
@router.get("/health")
def auth_health():
    """Authentication service health check"""
    return {
        "service": "authentication",
        "status": "healthy",
        "features": [
            "login",
            "token_refresh", 
            "user_info",
            "password_change",
            "token_verification"
        ]
    }
