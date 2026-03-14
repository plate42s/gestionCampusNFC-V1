"""
Configuration for connecting to PostgreSQL
Set environment variables or use .env file for credentials

Environment variables to set:
- DB_HOST: PostgreSQL server hostname (default: localhost)
- DB_PORT: PostgreSQL server port (default: 5432)
- DB_NAME: Database name (default: gestion_Campus)
- DB_USER: Database user (default: postgres)
- DB_PASSWORD: Database password (REQUIRED)
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

USE_POSTGRES = True

# PostgreSQL connection configuration from environment variables
POSTGRES_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'dbname': os.getenv('DB_NAME', 'gestion_Campus'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', '')
}

# Validate that password is set
if not POSTGRES_CONFIG['password']:
    raise ValueError(
        "❌ DB_PASSWORD environment variable is not set. "
        "Please set it before running the application. "
        "Copy .env.example to .env and configure it."
    )
