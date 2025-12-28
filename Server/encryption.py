from cryptography.fernet import Fernet
import base64
import hashlib
import logging
from typing import Optional

class MessageEncryption:
    def __init__(self, key: Optional[bytes] = None):
        if key is None:
            password = "network_chat_2024"
            key_hash = hashlib.sha256(password.encode()).digest()
            self.key = base64.urlsafe_b64encode(key_hash)
        else:
            self.key = key
        
        self.cipher = Fernet(self.key)
    
    def encrypt(self, message: str) -> str:
        try:
            return self.cipher.encrypt(message.encode()).decode()
        except Exception as e:
            logging.error(f"Encryption error: {e}")
            return ""
    
    def decrypt(self, encrypted_message: str) -> Optional[str]:
        try:
            # IMPORTANT: .strip() fixes silent decryption failures
            token = encrypted_message.strip() 
            if not token: return None
            return self.cipher.decrypt(token.encode()).decode()
        except Exception:
            return None