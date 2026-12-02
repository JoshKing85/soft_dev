from database.postgres_db import get_connection


# ACCOUNT REGISTRATION

# Verify unique user email address.
def email_exists(email, connection):
    
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM users WHERE LOWER(email) = LOWER(%s)",
            (email,)
        )
        
        return cursor.fetchone() is not None


# Verify password        
def get_password_hash(email, connection):
    """Return the stored password hash or None if no user exists."""
    
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT password_hash FROM users WHERE LOWER(email) = LOWER(%s)",
            (email,)
        )

        result = cursor.fetchone()
        return result[0] if result else None


# Get user ID
def get_user_ID(email, connection):
    """Return the user ID or None if no matching user exists."""
    
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT user_id, two_factor_enabled FROM users WHERE LOWER(email) = LOWER(%s)",
            (email,)
        )

        result = cursor.fetchone()
        return result if result else None
    

def get_user_email(user_id, connection):
    """Return the email or None if no matching user ID exists."""

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT email FROM users WHERE user_id = %s",
            (user_id,)
        )

        result = cursor.fetchone()
        return result[0] if result else None

def get_totp_secret(user_id, connection):
    """Retrieve the user's stored TOTP secret."""

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT totp_secret FROM users WHERE user_id = %s",
            (user_id,)
        )

        result = cursor.fetchone()
        return result[0] if result else None
    
def enable_two_factor(user_id, secret, connection):
    """Enable two-factor authentication for the verified secret."""

    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE users SET two_factor_enabled = TRUE "
            "WHERE user_id = %s AND totp_secret = %s "
            "AND two_factor_enabled = FALSE",
            (user_id, secret)
        )

        return cursor.rowcount == 1
    
    
# Populate postgres database users table with user data    
def create_user(user_data, connection):
    """Insert created user into database, return user ID."""
    sql = """
        INSERT INTO users (
            first_name,
            last_name,
            email,
            phone_number,
            address,
            date_of_birth,
            gender,
            password_hash

        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING user_id;
    """
    with connection.cursor() as cursor:
        cursor.execute(sql,(

        user_data["first_name"],
        user_data["last_name"],
        user_data["email"],
        user_data["phone_number"],
        user_data["address"],
        user_data["date_of_birth"],
        user_data["gender"],
        user_data["password_hash"]
        ))

        user_id = cursor.fetchone()[0]
    
    return user_id


# Verify membership is unique
def membership_exists(user_id, connection):
    
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM memberships WHERE user_id = %s",
            (user_id,)
        )
        
        return cursor.fetchone() is not None


# Populate memberships with unique user membership
def add_membership(mem_data, connection):
    """ Insert membership into database, return user ID"""
    
    sql = """
        INSERT INTO memberships (
            user_id,
            memp_id,
            start_date,
            end_date
        )
        VALUES (
            %s,
            %s,
            CURRENT_DATE,
            CURRENT_DATE + INTERVAL '12 months'
        )
        RETURNING user_id;
    """
    with connection.cursor() as cursor:
        cursor.execute(sql, (
            mem_data["user_id"],
            mem_data["memp_id"]
        ))

        user_id = cursor.fetchone()[0]

    return user_id

def insert_secret(user_id, totp_secret, connection):
    """Store the TOTP secret and return whether a row was updated."""

    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE users SET totp_secret = %s "
            "WHERE user_id = %s AND two_factor_enabled = FALSE;",
            (totp_secret, user_id)
        )

        return cursor.rowcount == 1

    
