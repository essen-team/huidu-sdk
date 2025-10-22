import secrets


def create_guid() -> str:
    """Generate a random GUID (12 character hex string)."""
    return secrets.token_hex(6)
