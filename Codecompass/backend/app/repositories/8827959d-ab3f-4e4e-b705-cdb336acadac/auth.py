
def hash_user_password(password: str) -> str:
    """
    Hashes the user password using bcrypt.
    Enforces secure encryption standards.
    """
    import bcrypt
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
