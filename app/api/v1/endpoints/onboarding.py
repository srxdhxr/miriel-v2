"""
Tenant onboarding endpoints
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.core.security import hash_password, validate_password_strength, validate_email
from app.models.tenant import Tenant
from app.models.tenant_user import TenantUser
from app.schemas.onboarding import (
    OnboardingRequest,
    OnboardingResponse,
    OnboardingErrorResponse
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/onboard", response_model=OnboardingResponse, status_code=201)
def onboard_tenant(
    onboarding_data: OnboardingRequest,
    db: Session = Depends(get_db)
):
    """
    Onboard a new tenant with root admin user
    
    This endpoint:
    1. Validates all input data
    2. Creates a new tenant
    3. Creates the root admin user
    4. Returns success response with tenant and user details
    """
    logger.info(f"🚀 Starting tenant onboarding for: {onboarding_data.company_name}")
    
    try:
        # Step 1: Validate password strength
        is_valid_password, password_error = validate_password_strength(onboarding_data.password)
        if not is_valid_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Password validation failed: {password_error}"
            )
        
        # Step 2: Check if email already exists
        existing_user = db.query(TenantUser).filter(
            TenantUser.email == onboarding_data.root_user_email
        ).first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email address already exists"
            )
        
        # Step 3: Check if short name already exists
        existing_tenant = db.query(Tenant).filter(
            Tenant.slug == onboarding_data.short_name
        ).first()
        
        if existing_tenant:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A tenant with this short name already exists"
            )
        
        # Step 4: Create the tenant
        logger.info(f"📊 Creating tenant: {onboarding_data.company_name}")
        new_tenant = Tenant(
            name=onboarding_data.company_name,
            slug=onboarding_data.short_name,
            status='active'
        )
        
        db.add(new_tenant)
        db.flush()  # Flush to get the tenant ID without committing
        
        # Step 5: Hash the password
        logger.info("🔒 Hashing password for root user")
        password_hash, password_salt = hash_password(onboarding_data.password)
        
        # Step 6: Create the root admin user
        logger.info(f"👤 Creating root admin user: {onboarding_data.root_user_email}")
        root_user = TenantUser(
            tenant_id=new_tenant.id,
            name=onboarding_data.root_user_name,
            email=onboarding_data.root_user_email,
            password_hash=password_hash,
            password_salt=password_salt,
            role='admin'  # Root user gets admin role
        )
        
        db.add(root_user)
        
        # Step 7: Commit all changes
        db.commit()
        
        logger.info(f"✅ Successfully onboarded tenant {new_tenant.id} with root user {root_user.id}")
        
        # Step 8: Return success response
        return OnboardingResponse(
            tenant_id=new_tenant.id,
            tenant_name=new_tenant.name,
            tenant_short_name=new_tenant.slug,
            root_user_id=root_user.id,
            root_user_name=root_user.name,
            root_user_email=root_user.email,
            root_user_role=root_user.role
        )
        
    except HTTPException:
        # Re-raise HTTP exceptions (our validation errors)
        db.rollback()
        raise
        
    except IntegrityError as e:
        # Handle database constraint violations
        db.rollback()
        logger.error(f"❌ Database integrity error during onboarding: {str(e)}")
        
        if "email" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email address already exists"
            )
        elif "slug" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Short name already exists"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Data validation error"
            )
    
    except Exception as e:
        # Handle unexpected errors
        db.rollback()
        logger.error(f"❌ Unexpected error during tenant onboarding: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during onboarding"
        )


@router.get("/check-availability/short-name/{short_name}")
def check_short_name_availability(
    short_name: str,
    db: Session = Depends(get_db)
):
    """Check if a short name is available for tenant registration"""
    
    # Normalize the short name
    short_name = short_name.lower().strip()
    
    # Validate format
    if not short_name.replace('-', '').replace('_', '').isalnum():
        return {
            "available": False,
            "message": "Short name can only contain letters, numbers, hyphens, and underscores"
        }
    
    if len(short_name) < 2 or len(short_name) > 50:
        return {
            "available": False,
            "message": "Short name must be between 2 and 50 characters"
        }
    
    # Check if it exists
    existing_tenant = db.query(Tenant).filter(
        Tenant.slug == short_name
    ).first()
    
    if existing_tenant:
        return {
            "available": False,
            "message": "This short name is already taken"
        }
    
    return {
        "available": True,
        "message": "Short name is available"
    }


@router.get("/check-availability/email/{email}")
def check_email_availability(
    email: str,
    db: Session = Depends(get_db)
):
    """Check if an email is available for user registration"""
    
    # Validate email format
    if not validate_email(email):
        return {
            "available": False,
            "message": "Invalid email format"
        }
    
    # Check if it exists
    existing_user = db.query(TenantUser).filter(
        TenantUser.email == email
    ).first()
    
    if existing_user:
        return {
            "available": False,
            "message": "This email address is already registered"
        }
    
    return {
        "available": True,
        "message": "Email is available"
    }
