from psycopg import AsyncConnection


async def create_address(
    db: AsyncConnection,
    user_id: int,
    recipient_name: str,
    phone_number: str,
    province: str,
    city: str,
    address_line: str,
    plaque: str | None,
) -> dict:
    query = """
        INSERT INTO user_addresses (
            user_id, recipient_name, phone_number, province, city, address_line, plaque
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING
            id, user_id, recipient_name, phone_number,
            province, city, address_line, plaque, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query,
            (
                user_id,
                recipient_name,
                phone_number,
                province,
                city,
                address_line,
                plaque,
            ),
        )
        return await cur.fetchone()


async def get_addresses_by_user(db: AsyncConnection, user_id: int) -> list[dict]:
    query = """
        SELECT
            id, user_id, recipient_name, phone_number,
            province, city, address_line, plaque, created_at
        FROM user_addresses
        WHERE user_id = %s
        ORDER BY created_at DESC
    """
    async with db.cursor() as cur:
        await cur.execute(query, (user_id,))
        return await cur.fetchall()


async def get_address_by_id(
    db: AsyncConnection, address_id: int, user_id: int
) -> dict | None:
    query = """
        SELECT
            id, user_id, recipient_name, phone_number,
            province, city, address_line, plaque, created_at
        FROM user_addresses
        WHERE id = %s AND user_id = %s
    """
    async with db.cursor() as cur:
        await cur.execute(query, (address_id, user_id))
        return await cur.fetchone()


async def update_address(
    db: AsyncConnection,
    address_id: int,
    user_id: int,
    recipient_name: str | None,
    phone_number: str | None,
    province: str | None,
    city: str | None,
    address_line: str | None,
    plaque: str | None,
) -> dict | None:
    query = """
        UPDATE user_addresses
        SET
            recipient_name = COALESCE(%s, recipient_name),
            phone_number = COALESCE(%s, phone_number),
            province = COALESCE(%s, province),
            city = COALESCE(%s, city),
            address_line = COALESCE(%s, address_line),
            plaque = COALESCE(%s, plaque)
        WHERE id = %s AND user_id = %s
        RETURNING
            id, user_id, recipient_name, phone_number,
            province, city, address_line, plaque, created_at
    """
    async with db.cursor() as cur:
        await cur.execute(
            query,
            (
                recipient_name,
                phone_number,
                province,
                city,
                address_line,
                plaque,
                address_id,
                user_id,
            ),
        )
        return await cur.fetchone()


async def delete_address(
    db: AsyncConnection, address_id: int, user_id: int
) -> dict | None:
    query = """
        DELETE FROM user_addresses
        WHERE id = %s AND user_id = %s
        RETURNING id
    """
    async with db.cursor() as cur:
        await cur.execute(query, (address_id, user_id))
        return await cur.fetchone()