"""
Authentication schemas for login, tokens, and user info
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class LoginRequest(BaseModel):
    """Login request schema"""
    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=1, description="User password")
    remember_me: bool = Field(default=False, description="Keep user logged in for longer")


class TenantInfo(BaseModel):
    """Tenant information in auth responses"""
    id: int
    name: str
    slug: str
    status: str


class UserInfo(BaseModel):
    """User information in auth responses"""
    id: int
    name: str
    email: str
    role: str
    tenant: TenantInfo
    created_at: datetime


class TokenData(BaseModel):
    """Token metadata"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until access token expires
    refresh_expires_in: int  # seconds until refresh token expires


class LoginResponse(BaseModel):
    """Successful login response"""
    success: bool = True
    message: str = "Login successful"
    user: UserInfo
    tokens: TokenData


class RefreshTokenRequest(BaseModel):
    """Refresh token request"""
    refresh_token: str = Field(..., description="Valid refresh token")


class RefreshTokenResponse(BaseModel):
    """Refresh token response"""
    success: bool = True
    message: str = "Token refreshed successfully"
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class LogoutRequest(BaseModel):
    """Logout request"""
    refresh_token: Optional[str] = Field(None, description="Refresh token to invalidate")


class LogoutResponse(BaseModel):
    """Logout response"""
    success: bool = True
    message: str = "Logged out successfully"


class CurrentUserResponse(BaseModel):
    """Current user info response"""
    success: bool = True
    user: UserInfo


class LoginErrorResponse(BaseModel):
    """Login error response"""
    success: bool = False
    message: str
    error_code: Optional[str] = None


# Token payload schema for internal use
class TokenPayload(BaseModel):
    """JWT token payload schema"""
    sub: str  # user_id as string
    email: str
    tenant_id: int
    role: str
    token_type: str
    exp: int
    iat: int
    iss: str


# Password change schema (for future use)
class ChangePasswordRequest(BaseModel):
    """Change password request"""
    current_password: str = Field(..., min_length=1, description="Current password")
    new_password: str = Field(..., min_length=8, description="New password")
    confirm_new_password: str = Field(..., min_length=8, description="Confirm new password")
    
    def validate_passwords_match(self):
        """Validate that new passwords match"""
        if self.new_password != self.confirm_new_password:
            raise ValueError("New passwords do not match")
        return self


class ChangePasswordResponse(BaseModel):
    """Change password response"""
    success: bool = True
    message: str = "Password changed successfully"


# Password reset schemas (for future use)
class ForgotPasswordRequest(BaseModel):
    """Forgot password request"""
    email: EmailStr = Field(..., description="Email address to send reset link")


class ForgotPasswordResponse(BaseModel):
    """Forgot password response"""
    success: bool = True
    message: str = "Password reset link sent to your email"


class ResetPasswordRequest(BaseModel):
    """Reset password request"""
    token: str = Field(..., description="Password reset token")
    new_password: str = Field(..., min_length=8, description="New password")
    confirm_new_password: str = Field(..., min_length=8, description="Confirm new password")


class ResetPasswordResponse(BaseModel):
    """Reset password response"""
    success: bool = True
    message: str = "Password reset successfully"
