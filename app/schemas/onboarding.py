"""
Schemas for tenant onboarding
"""

from pydantic import BaseModel, Field, EmailStr, validator
from typing import Optional


class OnboardingRequest(BaseModel):
    """Request schema for tenant onboarding"""
    company_name: str = Field(..., min_length=2, max_length=255, description="Company name")
    short_name: str = Field(..., min_length=2, max_length=50, description="Short name/slug for the company")
    root_user_name: str = Field(..., min_length=2, max_length=255, description="Root user full name")
    root_user_email: EmailStr = Field(..., description="Root user email address")
    password: str = Field(..., min_length=8, max_length=128, description="Password")
    confirm_password: str = Field(..., min_length=8, max_length=128, description="Password confirmation")
    
    @validator('short_name')
    def validate_short_name(cls, v):
        """Validate short name format"""
        if not v.replace('-', '').replace('_', '').isalnum():
            raise ValueError('Short name can only contain letters, numbers, hyphens, and underscores')
        if v.startswith('-') or v.endswith('-'):
            raise ValueError('Short name cannot start or end with a hyphen')
        return v.lower()  # Convert to lowercase
    
    @validator('confirm_password')
    def passwords_match(cls, v, values):
        """Validate that password and confirm_password match"""
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v


class OnboardingResponse(BaseModel):
    """Response schema for successful tenant onboarding"""
    success: bool = True
    message: str = "Tenant onboarded successfully"
    tenant_id: int
    tenant_name: str
    tenant_short_name: str
    root_user_id: int
    root_user_name: str
    root_user_email: str
    root_user_role: str = "admin"


class OnboardingErrorResponse(BaseModel):
    """Response schema for onboarding errors"""
    success: bool = False
    message: str
    errors: Optional[dict] = None
