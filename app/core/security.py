"""
Security utilities for password hashing and validation
"""

import secrets
import hashlib
from typing import Tuple
from passlib.context import CryptContext

# Password hashing context using bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def generate_salt() -> str:
    """Generate a random salt for password hashing"""
    return secrets.token_hex(32)  # 64 character hex string


def hash_password(password: str, salt: str = None) -> Tuple[str, str]:
    """
    Hash a password with salt using bcrypt
    
    Args:
        password: Plain text password
        salt: Optional salt (will generate if not provided)
    
    Returns:
        Tuple of (password_hash, salt)
    """
    if salt is None:
        salt = generate_salt()
    
    # Combine password with salt
    salted_password = password + salt
    
    # Hash using bcrypt (passlib handles the bcrypt salt internally)
    password_hash = pwd_context.hash(salted_password)
    
    return password_hash, salt


def verify_password(password: str, salt: str, password_hash: str) -> bool:
    """
    Verify a password against its hash
    
    Args:
        password: Plain text password to verify
        salt: Salt used during hashing
        password_hash: Stored password hash
    
    Returns:
        True if password matches, False otherwise
    """
    # Combine password with salt
    salted_password = password + salt
    
    # Verify using bcrypt
    return pwd_context.verify(salted_password, password_hash)


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    Validate password strength
    
    Args:
        password: Password to validate
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if len(password) > 128:
        return False, "Password must be less than 128 characters"
    
    # Check for at least one uppercase letter
    if not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter"
    
    # Check for at least one lowercase letter
    if not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter"
    
    # Check for at least one digit
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one number"
    
    # Check for at least one special character
    special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
    if not any(c in special_chars for c in password):
        return False, "Password must contain at least one special character"
    
    return True, "Password meets all requirements"


# Email validation helper
import re

def validate_email(email: str) -> bool:
    """
    Validate email format
    
    Args:
        email: Email address to validate
    
    Returns:
        True if valid email format, False otherwise
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None
