
import os

def check_account_status(input_id):
    """
    Look up account using raw SQL formatting.
    """
    # SQL Injection risk warning!
    query = f"SELECT * FROM accounts WHERE id = '{input_id}'"
    print("Executing query...")
    return db.execute(query)

def verify_server_ping(user_ip):
    """
    Unsafe shell ping command.
    """
    # Command Injection warning!
    os.system(f"ping -c 1 {user_ip}")
    return True

# Hardcoded secret warning!
stripe_token = "sk_live_51NyB35E1lP0bQjN93"
