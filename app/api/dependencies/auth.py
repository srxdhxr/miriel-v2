"""
Authentication dependencies for FastAPI routes
"""

import logging
from typing import List, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.tenant_user import TenantUser
from app.models.tenant import Tenant
from app.services.auth_service import auth_service

logger = logging.getLogger(__name__)

# HTTP Bearer token scheme
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> TenantUser:
    """
    Dependency to get current authenticated user from JWT token
    
    Args:
        credentials: HTTP Bearer credentials
        db: Database session
    
    Returns:
        Authenticated TenantUser
    
    Raises:
        HTTPException: If authentication fails
    """
    try:
        # Extract token from credentials
        token = credentials.credentials
        
        # Get user from token
        user = auth_service.get_user_from_token(token, db)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Authentication error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_active_user(
    current_user: TenantUser = Depends(get_current_user)
) -> TenantUser:
    """
    Dependency to get current active user (user with active tenant)
    
    Args:
        current_user: Current authenticated user
    
    Returns:
        Active TenantUser
    
    Raises:
        HTTPException: If user or tenant is inactive
    """
    if current_user.tenant.status != 'active':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive tenant account"
        )
    
    return current_user


def require_roles(allowed_roles: List[str]):
    """
    Dependency factory to require specific user roles
    
    Args:
        allowed_roles: List of roles that are allowed access
    
    Returns:
        Dependency function that checks user role
    """
    async def role_checker(
        current_user: TenantUser = Depends(get_current_active_user)
    ) -> TenantUser:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {', '.join(allowed_roles)}"
            )
        return current_user
    
    return role_checker


async def get_current_tenant(
    current_user: TenantUser = Depends(get_current_active_user)
) -> Tenant:
    """
    Dependency to get current user's tenant
    
    Args:
        current_user: Current authenticated user
    
    Returns:
        User's tenant
    """
    return current_user.tenant


def require_tenant_access(tenant_id: int):
    """
    Dependency factory to ensure user belongs to specific tenant
    
    Args:
        tenant_id: Required tenant ID
    
    Returns:
        Dependency function that checks tenant access
    """
    async def tenant_checker(
        current_user: TenantUser = Depends(get_current_active_user)
    ) -> TenantUser:
        if current_user.tenant_id != tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied. Insufficient tenant permissions"
            )
        return current_user
    
    return tenant_checker


# Role-specific dependencies (convenience functions)
require_admin = require_roles(["admin", "owner"])
require_admin_or_member = require_roles(["admin", "owner", "member"])
require_owner = require_roles(["owner"])


# Optional authentication (for public endpoints that can work with or without auth)
async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[TenantUser]:
    """
    Dependency to get current user if token is provided, None otherwise
    Useful for endpoints that work with or without authentication
    
    Args:
        credentials: Optional HTTP Bearer credentials
        db: Database session
    
    Returns:
        TenantUser if authenticated, None otherwise
    """
    if not credentials:
        return None
    
    try:
        token = credentials.credentials
        user = auth_service.get_user_from_token(token, db)
        return user if user and user.tenant.status == 'active' else None
    except:
        return None


# Tenant isolation helper
class TenantIsolation:
    """Helper class for tenant data isolation"""
    
    @staticmethod
    def filter_by_tenant(query, tenant_id: int):
        """
        Filter query results by tenant ID
        
        Args:
            query: SQLAlchemy query object
            tenant_id: Tenant ID to filter by
        
        Returns:
            Filtered query
        """
        return query.filter(tenant_id == tenant_id)
    
    @staticmethod
    def ensure_tenant_access(resource_tenant_id: int, current_user: TenantUser):
        """
        Ensure current user has access to resource
        
        Args:
            resource_tenant_id: Tenant ID of the resource
            current_user: Current authenticated user
        
        Raises:
            HTTPException: If user doesn't have access
        """
        if current_user.tenant_id != resource_tenant_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resource not found"  # Don't reveal that it exists but user can't access it
            )


# Authentication helper functions
def extract_token_from_header(authorization: str) -> Optional[str]:
    """
    Extract JWT token from Authorization header
    
    Args:
        authorization: Authorization header value
    
    Returns:
        JWT token if found, None otherwise
    """
    if not authorization:
        return None
    
    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            return None
        return token
    except ValueError:
        return None


def get_user_permissions(user: TenantUser) -> List[str]:
    """
    Get list of permissions for user based on role
    
    Args:
        user: TenantUser
    
    Returns:
        List of permission strings
    """
    role_permissions = {
        "viewer": ["read"],
        "member": ["read", "write"],
        "admin": ["read", "write", "manage_users"],
        "owner": ["read", "write", "manage_users", "manage_tenant", "delete"]
    }
    
    return role_permissions.get(user.role, [])
