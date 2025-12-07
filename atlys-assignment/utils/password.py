from abc import ABC, abstractmethod
import bcrypt
from core.config import settings
from typing import Optional, Tuple
import hashlib


# ============================================================================
# Password Hashing Strategy
# ============================================================================

class PasswordHashingStrategy(ABC):
    """Strategy interface for password hashing algorithms"""
    
    @abstractmethod
    def hash(self, password: str) -> str:
        """Hash a password and return the hashed value"""
        pass
    
    @abstractmethod
    def verify(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a plain password against a hashed password"""
        pass


class BcryptStrategy(PasswordHashingStrategy):
    """
    Bcrypt hashing strategy implementation with SHA-256 pre-hashing.
    
    This approach removes bcrypt's 72-byte limitation by pre-hashing the password
    with SHA-256 (which has no practical length limit), then bcrypting the result.
    The SHA-256 hash is always 32 bytes, well under bcrypt's 72-byte limit.
    This maintains bcrypt's security properties while supporting passwords of any length.
    """
    
    def __init__(self, rounds: int = None):
        """
        Initialize bcrypt strategy.
        
        Args:
            rounds: Number of bcrypt rounds (defaults to settings.BCRYPT_ROUNDS)
        """
        self.rounds = rounds or settings.BCRYPT_ROUNDS
    
    def _pre_hash(self, password: str) -> bytes:
        """
        Pre-hash password with SHA-256 to remove length limitations.
        
        Args:
            password: Plain text password
            
        Returns:
            SHA-256 hash as bytes (32 bytes)
        """
        return hashlib.sha256(password.encode('utf-8')).digest()
    
    def hash(self, password: str) -> str:
        """
        Hash a password using SHA-256 pre-hashing + bcrypt.
        
        This allows passwords of any length while maintaining bcrypt's security.
        """
        # Pre-hash with SHA-256 to remove length limitations
        pre_hashed = self._pre_hash(password)
        # Bcrypt the pre-hashed value (always 32 bytes, well under 72-byte limit)
        # Generate salt and hash
        salt = bcrypt.gensalt(rounds=self.rounds)
        hashed = bcrypt.hashpw(pre_hashed, salt)
        # Return as string (bcrypt hash is already encoded)
        return hashed.decode('utf-8')
    
    def verify(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash.
        
        The password is pre-hashed with SHA-256 before bcrypt verification.
        """
        try:
            # Pre-hash with SHA-256 to match the hashing process
            pre_hashed = self._pre_hash(plain_password)
            # Verify against the bcrypt hash
            return bcrypt.checkpw(pre_hashed, hashed_password.encode('utf-8'))
        except Exception:
            return False


# ============================================================================
# Password Validation Strategy
# ============================================================================

class PasswordValidationStrategy(ABC):
    """Strategy interface for password validation rules"""
    
    @abstractmethod
    def validate(self, password: str) -> Tuple[bool, str]:
        """
        Validate password strength.
        
        Returns:
            Tuple of (is_valid: bool, error_message: str)
            If valid, error_message will be empty string
        """
        pass


class BasicPasswordValidationStrategy(PasswordValidationStrategy):
    """Basic password validation strategy (length-based)"""
    
    def __init__(self, min_length: int = None):
        """
        Initialize basic validation strategy.
        
        Args:
            min_length: Minimum password length (defaults to settings.PASSWORD_MIN_LENGTH)
        """
        self.min_length = min_length or settings.PASSWORD_MIN_LENGTH
    
    def validate(self, password: str) -> Tuple[bool, str]:
        """
        Validate password based on minimum length requirement.
        
        Returns:
            Tuple of (is_valid: bool, error_message: str)
        """
        if len(password) < self.min_length:
            return False, f"Password must be at least {self.min_length} characters long"
        
        # No maximum length limit - SHA-256 pre-hashing removes bcrypt's 72-byte limitation
        return True, ""


# ============================================================================
# Password Service
# ============================================================================

class PasswordService:
    """
    Password service using Strategy pattern for hashing and validation.
    """
    
    def __init__(
        self,
        hashing_strategy: Optional[PasswordHashingStrategy] = None,
        validation_strategy: Optional[PasswordValidationStrategy] = None
    ):
        """
        Initialize password service with strategies.
        
        Args:
            hashing_strategy: Password hashing strategy (defaults to BcryptStrategy)
            validation_strategy: Password validation strategy (defaults to BasicPasswordValidationStrategy)
        """
        self.hashing_strategy = hashing_strategy or BcryptStrategy()
        self.validation_strategy = validation_strategy or BasicPasswordValidationStrategy()
    
    def hash_password(self, password: str) -> str:
        """
        Hash a password using the configured hashing strategy.
        
        Args:
            password: Plain text password to hash
            
        Returns:
            Hashed password string
        """
        return self.hashing_strategy.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash using the configured hashing strategy.
        
        Args:
            plain_password: Plain text password to verify
            hashed_password: Hashed password to verify against
            
        Returns:
            True if password matches, False otherwise
        """
        return self.hashing_strategy.verify(plain_password, hashed_password)
    
    def validate_password_strength(self, password: str) -> Tuple[bool, str]:
        """
        Validate password strength using the configured validation strategy.
        
        Args:
            password: Password to validate
            
        Returns:
            Tuple of (is_valid: bool, error_message: str)
            If valid, error_message will be empty string
        """
        return self.validation_strategy.validate(password)


