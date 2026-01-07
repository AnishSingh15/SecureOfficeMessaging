"""
Cryptography utilities for secure message encryption/decryption.
Uses AES-256-GCM for authenticated encryption.
"""

import os
import base64
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class SecureMessaging:
    """Handles all encryption/decryption for the messaging system."""
    
    def __init__(self, secret_key: str = None):
        """
        Initialize with a secret key. If not provided, generates one.
        
        Args:
            secret_key: Base64 encoded 256-bit key, or a passphrase
        """
        if secret_key is None:
            # Generate a random 256-bit key
            self._key = AESGCM.generate_key(bit_length=256)
        elif len(secret_key) == 44:  # Base64 encoded 32 bytes
            self._key = base64.b64decode(secret_key)
        else:
            # Derive key from passphrase
            self._key = self._derive_key(secret_key)
        
        self._aesgcm = AESGCM(self._key)
    
    def _derive_key(self, passphrase: str, salt: bytes = None) -> bytes:
        """Derive a 256-bit key from a passphrase using PBKDF2."""
        if salt is None:
            salt = b'PrivateSMS_Salt_2024'  # Fixed salt for simplicity
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return kdf.derive(passphrase.encode())
    
    def get_key_base64(self) -> str:
        """Return the encryption key as base64 string."""
        return base64.b64encode(self._key).decode()
    
    def encrypt(self, plaintext: str) -> str:
        """
        Encrypt a message using AES-256-GCM.
        
        Args:
            plaintext: The message to encrypt
            
        Returns:
            Base64 encoded string containing nonce + ciphertext + tag
        """
        # Generate a random 96-bit nonce
        nonce = os.urandom(12)
        
        # Encrypt the message
        ciphertext = self._aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
        
        # Combine nonce + ciphertext and encode as base64
        encrypted_data = nonce + ciphertext
        return base64.b64encode(encrypted_data).decode('utf-8')
    
    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt a message using AES-256-GCM.
        
        Args:
            encrypted_data: Base64 encoded nonce + ciphertext + tag
            
        Returns:
            The decrypted message
        """
        # Decode from base64
        data = base64.b64decode(encrypted_data)
        
        # Extract nonce (first 12 bytes) and ciphertext
        nonce = data[:12]
        ciphertext = data[12:]
        
        # Decrypt
        plaintext = self._aesgcm.decrypt(nonce, ciphertext, None)
        return plaintext.decode('utf-8')


def generate_device_token() -> str:
    """Generate a unique device registration token."""
    return base64.urlsafe_b64encode(os.urandom(32)).decode('utf-8')


def hash_token(token: str) -> str:
    """Create a hash of a token for storage."""
    return hashlib.sha256(token.encode()).hexdigest()


if __name__ == "__main__":
    # Test the encryption
    print("Testing Secure Messaging...")
    
    # Test with passphrase
    crypto = SecureMessaging("MySecretPassphrase123")
    
    original = "Meeting in Room 23 at 3:00 PM"
    print(f"Original: {original}")
    
    encrypted = crypto.encrypt(original)
    print(f"Encrypted: {encrypted}")
    
    decrypted = crypto.decrypt(encrypted)
    print(f"Decrypted: {decrypted}")
    
    assert original == decrypted, "Decryption failed!"
    print("\n✅ Encryption test passed!")
    
    # Show the key
    print(f"\nEncryption Key (save this!): {crypto.get_key_base64()}")
