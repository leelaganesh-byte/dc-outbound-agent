#!/usr/bin/env python3
"""
Onboard a new client by inserting their record into the database.

Usage:
  python scripts/onboard_client.py \
    --name "Acme Corp" \
    --ghl-token "pit-xxxxxxxx" \
    --location-id "abc123" \
    --config-path config/clients/acme.yaml
"""
import argparse
import asyncio
import os
import uuid
from datetime import datetime


async def main(name: str, ghl_token: str, location_id: str, config_path: str):
    # Lazy import so this script can be run without full app context
    os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./dc_calls.db")

    from app.db.models import init_db, create_tables, Client, get_session
    from app.config.settings import get_settings
    s = get_settings()

    init_db(s.database_url)
    await create_tables()

    async with get_session() as session:
        client = Client(
            id=str(uuid.uuid4()),
            name=name,
            ghl_token=ghl_token,
            location_id=location_id,
            config_path=config_path,
            is_active=True,
            created_at=datetime.utcnow(),
        )
        session.add(client)
        await session.commit()
        print(f"Client onboarded: {client.id}  —  {name}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--name", required=True)
    p.add_argument("--ghl-token", required=True)
    p.add_argument("--location-id", required=True)
    p.add_argument("--config-path", default="")
    args = p.parse_args()
    asyncio.run(main(args.name, args.ghl_token, args.location_id, args.config_path))
