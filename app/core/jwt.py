"""
JWT token utilities for authentication
"""

import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Union
from jose import JWTError, jwt as jose_jwt

from app.core.config import settings


class JWTManager:
    """JWT token management class"""
    
    def __init__(self):
        self.secret_key = settings.SECRET_KEY
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 60  # 1 hour
        self.refresh_token_expire_days = 30   # 30 days
    
    def create_access_token(
        self, 
        user_id: int, 
        email: str, 
        tenant_id: int, 
        role: str,
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create JWT access token
        
        Args:
            user_id: User ID
            email: User email
            tenant_id: Tenant ID
            role: User role
            expires_delta: Optional custom expiration time
        
        Returns:
            JWT token string
        """
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=self.access_token_expire_minutes)
        
        # JWT payload
        payload = {
            "sub": str(user_id),  # Subject (user ID)
            "email": email,
            "tenant_id": tenant_id,
            "role": role,
            "token_type": "access",
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "iss": "miriel-api"  # Issuer
        }
        
        return jose_jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def create_refresh_token(
        self, 
        user_id: int, 
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create JWT refresh token
        
        Args:
            user_id: User ID
            expires_delta: Optional custom expiration time
        
        Returns:
            JWT refresh token string
        """
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(days=self.refresh_token_expire_days)
        
        # Refresh token payload (minimal data)
        payload = {
            "sub": str(user_id),
            "token_type": "refresh",
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "iss": "miriel-api"
        }
        
        return jose_jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str, token_type: str = "access") -> Dict[str, Any]:
        """
        Verify and decode JWT token
        
        Args:
            token: JWT token string
            token_type: Expected token type ("access" or "refresh")
        
        Returns:
            Decoded token payload
        
        Raises:
            JWTError: If token is invalid
        """
        try:
            payload = jose_jwt.decode(
                token, 
                self.secret_key, 
                algorithms=[self.algorithm]
            )
            
            # Verify token type
            if payload.get("token_type") != token_type:
                raise JWTError(f"Invalid token type. Expected {token_type}")
            
            # Verify issuer
            if payload.get("iss") != "miriel-api":
                raise JWTError("Invalid token issuer")
            
            return payload
            
        except jose_jwt.ExpiredSignatureError:
            raise JWTError("Token has expired")
        except jose_jwt.JWTClaimsError:
            raise JWTError("Invalid token claims")
        except Exception as e:
            raise JWTError(f"Token validation failed: {str(e)}")
    
    def get_user_id_from_token(self, token: str) -> Optional[int]:
        """
        Extract user ID from token without full validation
        
        Args:
            token: JWT token string
        
        Returns:
            User ID if found, None otherwise
        """
        try:
            payload = self.verify_token(token)
            return int(payload.get("sub"))
        except:
            return None
    
    def is_token_expired(self, token: str) -> bool:
        """
        Check if token is expired
        
        Args:
            token: JWT token string
        
        Returns:
            True if expired, False otherwise
        """
        try:
            payload = jose_jwt.decode(
                token, 
                self.secret_key, 
                algorithms=[self.algorithm],
                options={"verify_exp": False}  # Don't verify expiration during decode
            )
            
            exp_timestamp = payload.get("exp")
            if not exp_timestamp:
                return True
            
            exp_datetime = datetime.fromtimestamp(exp_timestamp, timezone.utc)
            return datetime.now(timezone.utc) > exp_datetime
            
        except:
            return True  # Consider invalid tokens as expired
    
    def create_token_pair(
        self, 
        user_id: int, 
        email: str, 
        tenant_id: int, 
        role: str
    ) -> Dict[str, Any]:
        """
        Create both access and refresh tokens
        
        Args:
            user_id: User ID
            email: User email
            tenant_id: Tenant ID
            role: User role
        
        Returns:
            Dictionary with access_token, refresh_token, and metadata
        """
        access_token = self.create_access_token(user_id, email, tenant_id, role)
        refresh_token = self.create_refresh_token(user_id)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": self.access_token_expire_minutes * 60,  # seconds
            "refresh_expires_in": self.refresh_token_expire_days * 24 * 60 * 60,  # seconds
        }


# Global JWT manager instance
jwt_manager = JWTManager()


# Convenience functions
def create_access_token(user_id: int, email: str, tenant_id: int, role: str) -> str:
    """Create access token - convenience function"""
    return jwt_manager.create_access_token(user_id, email, tenant_id, role)


def verify_access_token(token: str) -> Dict[str, Any]:
    """Verify access token - convenience function"""
    return jwt_manager.verify_token(token, "access")


def verify_refresh_token(token: str) -> Dict[str, Any]:
    """Verify refresh token - convenience function"""
    return jwt_manager.verify_token(token, "refresh")


def create_token_pair(user_id: int, email: str, tenant_id: int, role: str) -> Dict[str, Any]:
    """Create token pair - convenience function"""
    return jwt_manager.create_token_pair(user_id, email, tenant_id, role)
