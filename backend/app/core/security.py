from pwdlib import PasswordHash

# Initialize the recommended Argon2id password hasher
ph = PasswordHash.recommended()

def hash_password(password:str)->str:
     """
    Convert a plain-text password into a secure Argon2id hash.
    """
     return ph.hash(password)

def verify_password(plain_password:str,hashed_password:str)->bool:
      """
    Verify a user-entered password against its stored hash.
    """
      return ph.verify(plain_password,hashed_password)
