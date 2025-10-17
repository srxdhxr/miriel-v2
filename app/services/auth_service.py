"""
Authentication service for user login, token management, and user validation
"""

import logging
from typing import Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from jose import JWTError

from app.models.tenant_user import TenantUser
from app.models.tenant import Tenant
from app.core.security import verify_password
from app.core.jwt import jwt_manager, verify_access_token, verify_refresh_token
from app.schemas.auth import UserInfo, TenantInfo, TokenData

logger = logging.getLogger(__name__)


class AuthService:
    """Authentication service class"""
    
    def authenticate_user(self, email: str, password: str, db: Session) -> Optional[TenantUser]:
        """
        Authenticate user with email and password
        
        Args:
            email: User email
            password: Plain text password
            db: Database session
        
        Returns:
            TenantUser if authentication successful, None otherwise
        """
        logger.info(f"🔐 Authenticating user: {email}")
        
        try:
            # Find user by email
            user = db.query(TenantUser).filter(
                TenantUser.email == email
            ).first()
            
            if not user:
                logger.warning(f"❌ User not found: {email}")
                return None
            
            # Verify password
            if not verify_password(password, user.password_salt, user.password_hash):
                logger.warning(f"❌ Invalid password for user: {email}")
                return None
            
            # Check if tenant is active
            if user.tenant.status != 'active':
                logger.warning(f"❌ Inactive tenant for user: {email}")
                return None
            
            logger.info(f"✅ User authenticated successfully: {email}")
            return user
            
        except Exception as e:
            logger.error(f"❌ Authentication error for {email}: {str(e)}")
            return None
    
    def create_user_tokens(self, user: TenantUser, remember_me: bool = False) -> TokenData:
        """
        Create access and refresh tokens for user
        
        Args:
            user: Authenticated user
            remember_me: Whether to extend token lifetime
        
        Returns:
            TokenData with access and refresh tokens
        """
        logger.info(f"🎟️ Creating tokens for user: {user.email}")
        
        # Adjust token expiry for "remember me"
        if remember_me:
            # Extend access token to 24 hours and refresh to 90 days
            jwt_manager.access_token_expire_minutes = 24 * 60  # 24 hours
            jwt_manager.refresh_token_expire_days = 90  # 90 days
        else:
            # Reset to default values
            jwt_manager.access_token_expire_minutes = 60  # 1 hour
            jwt_manager.refresh_token_expire_days = 30   # 30 days
        
        # Create token pair
        token_data = jwt_manager.create_token_pair(
            user_id=user.id,
            email=user.email,
            tenant_id=user.tenant_id,
            role=user.role
        )
        
        return TokenData(**token_data)
    
    def get_user_from_token(self, token: str, db: Session) -> Optional[TenantUser]:
        """
        Get user from access token
        
        Args:
            token: JWT access token
            db: Database session
        
        Returns:
            TenantUser if token is valid, None otherwise
        """
        try:
            # Verify and decode token
            payload = verify_access_token(token)
            user_id = int(payload.get("sub"))
            
            # Get user from database
            user = db.query(TenantUser).filter(
                TenantUser.id == user_id
            ).first()
            
            if not user:
                logger.warning(f"❌ User not found for token: {user_id}")
                return None
            
            # Verify tenant is still active
            if user.tenant.status != 'active':
                logger.warning(f"❌ Inactive tenant for user: {user.email}")
                return None
            
            return user
            
        except JWTError as e:
            logger.warning(f"❌ Invalid token: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"❌ Token validation error: {str(e)}")
            return None
    
    def refresh_user_token(self, refresh_token: str, db: Session) -> Optional[str]:
        """
        Create new access token from refresh token
        
        Args:
            refresh_token: Valid refresh token
            db: Database session
        
        Returns:
            New access token if refresh is successful, None otherwise
        """
        try:
            # Verify refresh token
            payload = verify_refresh_token(refresh_token)
            user_id = int(payload.get("sub"))
            
            # Get user from database
            user = db.query(TenantUser).filter(
                TenantUser.id == user_id
            ).first()
            
            if not user:
                logger.warning(f"❌ User not found for refresh token: {user_id}")
                return None
            
            # Verify tenant is still active
            if user.tenant.status != 'active':
                logger.warning(f"❌ Inactive tenant for refresh: {user.email}")
                return None
            
            # Create new access token
            new_access_token = jwt_manager.create_access_token(
                user_id=user.id,
                email=user.email,
                tenant_id=user.tenant_id,
                role=user.role
            )
            
            logger.info(f"✅ Token refreshed for user: {user.email}")
            return new_access_token
            
        except JWTError as e:
            logger.warning(f"❌ Invalid refresh token: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"❌ Token refresh error: {str(e)}")
            return None
    
    def create_user_info(self, user: TenantUser) -> UserInfo:
        """
        Create UserInfo schema from TenantUser model
        
        Args:
            user: TenantUser model instance
        
        Returns:
            UserInfo schema
        """
        tenant_info = TenantInfo(
            id=user.tenant.id,
            name=user.tenant.name,
            slug=user.tenant.slug,
            status=user.tenant.status
        )
        
        return UserInfo(
            id=user.id,
            name=user.name,
            email=user.email,
            role=user.role,
            tenant=tenant_info,
            created_at=user.created_at
        )
    
    def validate_user_permissions(self, user: TenantUser, required_roles: list = None) -> bool:
        """
        Validate user has required permissions
        
        Args:
            user: TenantUser to validate
            required_roles: List of acceptable roles
        
        Returns:
            True if user has required permissions
        """
        if not user:
            return False
        
        # Check if tenant is active
        if user.tenant.status != 'active':
            return False
        
        # Check roles if specified
        if required_roles and user.role not in required_roles:
            return False
        
        return True
    
    def login_user(self, email: str, password: str, remember_me: bool, db: Session) -> Tuple[Optional[UserInfo], Optional[TokenData], Optional[str]]:
        """
        Complete login flow: authenticate user and create tokens
        
        Args:
            email: User email
            password: User password
            remember_me: Whether to extend session
            db: Database session
        
        Returns:
            Tuple of (UserInfo, TokenData, error_message)
        """
        # Authenticate user
        user = self.authenticate_user(email, password, db)
        if not user:
            return None, None, "Invalid email or password"
        
        # Create tokens
        try:
            tokens = self.create_user_tokens(user, remember_me)
            user_info = self.create_user_info(user)
            
            logger.info(f"✅ Login successful for user: {email}")
            return user_info, tokens, None
            
        except Exception as e:
            logger.error(f"❌ Login error for {email}: {str(e)}")
            return None, None, "Login failed due to server error"


# Global auth service instance
auth_service = AuthService()
