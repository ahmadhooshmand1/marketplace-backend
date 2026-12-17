from psycopg import AsyncConnection


async def get_user_by_phone(db: AsyncConnection, phone_number: str) -> dict | None:
    query = """
        SELECT
            u.id,
            u.full_name,
            u.phone_number,
            u.email,
            u.created_at,
            EXISTS (SELECT 1 FROM booths b WHERE b.user_id = u.id) AS has_booth
        FROM users u
        WHERE u.phone_number = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (phone_number,))
        return await cur.fetchone()


async def get_user_auth_by_phone(
    db: AsyncConnection, phone_number: str
) -> dict | None:
    query = """
        SELECT
            u.id,
            u.full_name,
            u.phone_number,
            u.email,
            u.password_hash,
            u.created_at,
            EXISTS (SELECT 1 FROM booths b WHERE b.user_id = u.id) AS has_booth
        FROM users u
        WHERE u.phone_number = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (phone_number,))
        return await cur.fetchone()


async def get_user_by_id(db: AsyncConnection, user_id: int) -> dict | None:
    query = """
        SELECT
            u.id,
            u.full_name,
            u.phone_number,
            u.email,
            u.created_at,
            EXISTS (SELECT 1 FROM booths b WHERE b.user_id = u.id) AS has_booth
        FROM users u
        WHERE u.id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id,))
        return await cur.fetchone()


async def get_user_by_email(db: AsyncConnection, email: str) -> dict | None:
    query = "SELECT id, email FROM users WHERE email = %s"
    async with db.cursor() as cur:
        await cur.execute(query, (email,))
        return await cur.fetchone()


async def create_user(
    db: AsyncConnection,
    full_name: str,
    phone_number: str,
    password_hash: str,
    email: str | None = None,
) -> dict:
    query = """
        INSERT INTO users (full_name, phone_number, email, password_hash)
        VALUES (%s, %s, %s, %s)
        RETURNING id, full_name, phone_number, email, created_at, FALSE AS has_booth
    """
    async with db.cursor() as cur:
        await cur.execute(query, (full_name, phone_number, email, password_hash))
        return await cur.fetchone()


async def update_user(
    db: AsyncConnection, user_id: int, full_name: str | None, email: str | None
) -> dict | None:
    query = """
        UPDATE users
        SET
            full_name = COALESCE(%s, full_name),
            email = COALESCE(%s, email)
        WHERE id = %s
        RETURNING id, full_name, phone_number, email
    """
    async with db.cursor() as cur:
        await cur.execute(query, (full_name, email, user_id))
        return await cur.fetchone()