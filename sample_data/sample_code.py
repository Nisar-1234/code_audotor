# Sample Python code with various code quality issues
# This file is used for testing the AI Code Quality Auditor

import hashlib
import time


class DatabaseConnection:
    """A sample database connection class with several issues"""

    def __init__(self, host, port, username, password):
        self.host = host
        self.port = port
        self.username = username
        self.password = password  # Storing password in plain text - security issue
        self.connection = None
        self.is_connected = False
        self.retry_count = 0
        self.max_retries = 3
        self.timeout = 30
        self.last_error = None
        self.connection_pool = []
        self.active_transactions = []
        self.query_cache = {}

    def connect(self):
        """Connect to database - overly complex method"""
        try:
            if self.is_connected:
                return True

            while self.retry_count < self.max_retries:
                try:
                    # Simulated connection logic
                    if (
                        self.host == "localhost"
                        and self.username == "admin"
                        and self.password == "password123"
                    ):
                        self.connection = "mock_connection"
                        self.is_connected = True
                        return True
                    else:
                        raise Exception("Invalid credentials")
                except Exception as e:
                    self.retry_count += 1
                    self.last_error = str(e)
                    if self.retry_count >= self.max_retries:
                        return False
                    time.sleep(1)

            return False
        except:  # noqa: E722
            return False

    def execute_query(self, query, params=None):
        """Execute a database query - has SQL injection vulnerability"""
        if not self.is_connected:
            raise Exception("Not connected to database")

        # Dangerous: direct string concatenation
        if params:
            for param in params:
                query = query.replace("?", str(param), 1)  # Vulnerable to SQL injection

        # Simulate query execution
        result = eval(
            f"'Query executed: {query}'"
        )  # Another security risk - eval usage
        return result

    def get_user_by_id(self, user_id):
        """Get user by ID - inefficient implementation"""
        # Inefficient: should use database query instead of loop
        all_users = self.get_all_users()
        for user in all_users:
            if user["id"] == user_id:
                return user
        return None

    def get_all_users(self):
        """Get all users - returns hardcoded data"""
        # Should fetch from database
        return [
            {"id": 1, "name": "Alice", "email": "alice@example.com"},
            {"id": 2, "name": "Bob", "email": "bob@example.com"},
            {"id": 3, "name": "Charlie", "email": "charlie@example.com"},
        ]


def authenticate_user(  # noqa: C901
    username,
    password,
    remember_me=False,
    session_data=None,
    user_agent=None,
    ip_address=None,
    two_factor_code=None,
):
    """
    Authenticate user - method has too many parameters and is too long
    """
    if not username or not password:
        return False

    # Hardcoded credentials - security issue
    if username == "admin" and password == "admin123":
        return True

    # Simulate database lookup
    db = DatabaseConnection("localhost", 5432, "admin", "password123")
    if not db.connect():
        return False

    try:
        # Vulnerable query construction
        query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
        result = db.execute_query(query)

        if result:
            # Complex nested conditions
            if remember_me:
                if session_data:
                    if user_agent:
                        if ip_address:
                            if two_factor_code:
                                # Validate two-factor code
                                if validate_two_factor(username, two_factor_code):
                                    create_session(
                                        username,
                                        remember_me,
                                        session_data,
                                        user_agent,
                                        ip_address,
                                    )
                                    return True
                                else:
                                    return False
                            else:
                                create_session(
                                    username,
                                    remember_me,
                                    session_data,
                                    user_agent,
                                    ip_address,
                                )
                                return True
                        else:
                            return False
                    else:
                        return False
                else:
                    return False
            else:
                return True
        else:
            return False
    except Exception as e:
        print(f"Authentication error: {e}")  # Should use proper logging
        return False


def validate_two_factor(username, code):
    """Validate two-factor authentication code"""
    # TODO: Implement proper 2FA validation
    return code == "123456"  # Hardcoded for demo


def create_session(username, remember_me, session_data, user_agent, ip_address):
    """Create user session"""
    # TODO: Implement session creation
    pass


def hash_password(password):
    """Hash password - weak implementation"""
    # Using MD5 which is not secure
    return hashlib.md5(password.encode()).hexdigest()


def generate_random_token():
    """Generate random token - predictable implementation"""
    # Predictable random generation
    import random

    return str(random.randint(1000, 9999))


class UserManager:
    """User management class - too many methods (God class)"""

    def __init__(self):
        self.users = []
        self.db = DatabaseConnection("localhost", 5432, "admin", "password123")

    def create_user(self, username, email, password):
        pass

    def delete_user(self, user_id):
        pass

    def update_user(self, user_id, **kwargs):
        pass

    def get_user(self, user_id):
        pass

    def list_users(self, page=1, per_page=10):
        pass

    def search_users(self, query):
        pass

    def activate_user(self, user_id):
        pass

    def deactivate_user(self, user_id):
        pass

    def suspend_user(self, user_id, reason):
        pass

    def unsuspend_user(self, user_id):
        pass

    def reset_password(self, user_id):
        pass

    def change_password(self, user_id, old_password, new_password):
        pass

    def verify_email(self, user_id, verification_code):
        pass

    def send_verification_email(self, user_id):
        pass

    def get_user_permissions(self, user_id):
        pass

    def set_user_permissions(self, user_id, permissions):
        pass

    def add_user_to_group(self, user_id, group_id):
        pass

    def remove_user_from_group(self, user_id, group_id):
        pass

    def get_user_groups(self, user_id):
        pass

    def audit_user_activity(self, user_id, start_date, end_date):
        pass

    def generate_user_report(self, user_id):
        pass

    def export_users(self, format="csv"):
        pass

    def import_users(self, file_path):
        pass

    def backup_user_data(self):
        pass

    def restore_user_data(self, backup_file):
        pass

    def validate_user_data(self, user_data):
        pass

    def sanitize_user_input(self, input_data):
        pass

    def encrypt_sensitive_data(self, data):
        pass

    def decrypt_sensitive_data(self, encrypted_data):
        pass


def complex_calculation(a, b, c, d, e, f, g, h, i, j):  # noqa: C901
    """Function with too many parameters"""
    # Complex calculation with high cyclomatic complexity
    result = 0

    if a > 0:
        if b > 0:
            if c > 0:
                if d > 0:
                    if e > 0:
                        if f > 0:
                            if g > 0:
                                if h > 0:
                                    if i > 0:
                                        if j > 0:
                                            result = (
                                                a + b + c + d + e + f + g + h + i + j
                                            )
                                        else:
                                            result = a * b * c * d * e * f * g * h * i
                                    else:
                                        result = a - b - c - d - e - f - g - h
                                else:
                                    result = a / (b + c + d + e + f + g)
                            else:
                                result = a ** (b + c + d + e + f)
                        else:
                            result = (a + b + c + d + e) % 100
                    else:
                        result = a * b * c * d
                else:
                    result = a + b + c
            else:
                result = a + b
        else:
            result = a
    else:
        result = -1

    return result


# Duplicate code
def process_data_v1(data):
    """Process data version 1"""
    result = []
    for item in data:
        if isinstance(item, str):
            result.append(item.upper())
        elif isinstance(item, int):
            result.append(item * 2)
        elif isinstance(item, float):
            result.append(round(item, 2))
        else:
            result.append(str(item))
    return result


def process_data_v2(data):
    """Process data version 2 - duplicate of v1"""
    result = []
    for item in data:
        if isinstance(item, str):
            result.append(item.upper())
        elif isinstance(item, int):
            result.append(item * 2)
        elif isinstance(item, float):
            result.append(round(item, 2))
        else:
            result.append(str(item))
    return result


# Dead code
def unused_function():
    """This function is never called"""
    return "I'm unused"


# Magic numbers
def calculate_interest(principal, years):
    """Calculate compound interest with magic numbers"""
    return principal * (1.05**years)  # 0.05 is a magic number


if __name__ == "__main__":
    # Test code
    user_mgr = UserManager()
    auth_result = authenticate_user("admin", "admin123")
    print(f"Authentication result: {auth_result}")

    # More test code with issues
    data = [1, 2.5, "hello", None]
    processed = process_data_v1(data)
    print(f"Processed data: {processed}")
