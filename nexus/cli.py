"""CLI entry point for Nexus AI Search — local development tools."""

import argparse
import getpass
import sys


def cmd_serve(args: object) -> None:
    """Start the Nexus API server."""
    import uvicorn
    uvicorn.run(
        "nexus.api.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


def cmd_init_db(args: object) -> None:
    """Initialize the database and create tables."""
    from nexus.core.database import init_db
    init_db()
    print("Database initialized successfully.")


def cmd_create_user(args: object) -> None:
    """Interactively create a new user."""
    from nexus.core.database import SessionLocal, init_db
    from nexus.core.models import User
    from nexus.core.auth import hash_password
    from nexus.core.database import generate_api_key

    init_db()

    email = input("Email: ").strip()
    if not email:
        print("Error: Email is required.")
        sys.exit(1)

    password = getpass.getpass("Password: ")
    if len(password) < 8:
        print("Error: Password must be at least 8 characters.")
        sys.exit(1)

    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("Error: Passwords do not match.")
        sys.exit(1)

    tier = input("Tier (free/pro/enterprise) [free]: ").strip() or "free"
    if tier not in ("free", "pro", "enterprise"):
        print("Error: Invalid tier. Must be free, pro, or enterprise.")
        sys.exit(1)

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print(f"Error: User with email '{email}' already exists.")
            sys.exit(1)

        user = User(
            email=email,
            hashed_password=hash_password(password),
            tier=tier,
            api_key=generate_api_key(),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"User created successfully!")
        print(f"  ID: {user.id}")
        print(f"  Email: {user.email}")
        print(f"  Tier: {user.tier}")
        print(f"  API Key: {user.api_key}")
    finally:
        db.close()


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="nexus",
        description="Nexus AI Search — CLI tools for development and management.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # serve
    serve_parser = subparsers.add_parser("serve", help="Start the API server")
    serve_parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    serve_parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    serve_parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")

    # init-db
    subparsers.add_parser("init-db", help="Initialize the database")

    # create-user
    subparsers.add_parser("create-user", help="Create a new user interactively")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    command_map = {
        "serve": cmd_serve,
        "init-db": cmd_init_db,
        "create-user": cmd_create_user,
    }

    command_map[args.command](args)


if __name__ == "__main__":
    main()
