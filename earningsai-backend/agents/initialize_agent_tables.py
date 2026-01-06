"""
Initialize Agent Tables in HANA Database

This script creates all required tables for the agent system
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from db_connection import get_db_connection, release_db_connection
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('AgentTableInitializer')


def create_agent_tables():
    """Create all agent-related tables in HANA"""

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        if not conn:
            logger.error("Failed to get database connection")
            return False

        cursor = conn.cursor()

        # Set schema
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")
        logger.info("Schema set to EARNINGSAI_ECOSYSTEM")

        # Table 1: User Preferences
        logger.info("Creating AGENT_USER_PREFERENCES table...")
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.AGENT_USER_PREFERENCES (
                PREFERENCE_ID NVARCHAR(36) PRIMARY KEY DEFAULT SYSUUID,
                USER_ID NVARCHAR(100) NOT NULL,
                PREFERENCE_TYPE NVARCHAR(50) NOT NULL,
                PREFERENCE_VALUE NCLOB,
                CONFIDENCE DECIMAL(3,2) DEFAULT 0.5,
                FREQUENCY INTEGER DEFAULT 1,
                LAST_USED TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UPDATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        logger.info("✓ AGENT_USER_PREFERENCES created")

        cursor.execute("""
            CREATE INDEX IDX_USER_PREF
            ON EARNINGSAI_ECOSYSTEM.AGENT_USER_PREFERENCES(USER_ID, PREFERENCE_TYPE)
        """)
        logger.info("✓ Index IDX_USER_PREF created")

        # Table 2: Agent Decisions Log
        logger.info("Creating AGENT_DECISIONS_LOG table...")
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.AGENT_DECISIONS_LOG (
                DECISION_ID NVARCHAR(36) PRIMARY KEY DEFAULT SYSUUID,
                SESSION_ID NVARCHAR(36) NOT NULL,
                USER_ID NVARCHAR(100),
                AGENT_NAME NVARCHAR(50) NOT NULL,
                DECISION_TYPE NVARCHAR(50) NOT NULL,
                DECISION_VALUE NCLOB,
                REASONING NCLOB,
                CONFIDENCE DECIMAL(3,2),
                ALTERNATIVES NCLOB,
                USER_FEEDBACK NVARCHAR(20),
                CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        logger.info("✓ AGENT_DECISIONS_LOG created")

        cursor.execute("""
            CREATE INDEX IDX_SESSION_DECISIONS
            ON EARNINGSAI_ECOSYSTEM.AGENT_DECISIONS_LOG(SESSION_ID)
        """)
        cursor.execute("""
            CREATE INDEX IDX_USER_DECISIONS
            ON EARNINGSAI_ECOSYSTEM.AGENT_DECISIONS_LOG(USER_ID, DECISION_TYPE)
        """)
        logger.info("✓ Indexes created for AGENT_DECISIONS_LOG")

        # Table 3: Agent Performance Metrics
        logger.info("Creating AGENT_PERFORMANCE_METRICS table...")
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.AGENT_PERFORMANCE_METRICS (
                METRIC_ID NVARCHAR(36) PRIMARY KEY DEFAULT SYSUUID,
                SESSION_ID NVARCHAR(36) NOT NULL,
                AGENT_NAME NVARCHAR(50) NOT NULL,
                EXECUTION_TIME_MS INTEGER,
                TOKEN_USAGE INTEGER,
                SUCCESS BOOLEAN DEFAULT TRUE,
                ERROR_MESSAGE NCLOB,
                CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        logger.info("✓ AGENT_PERFORMANCE_METRICS created")

        cursor.execute("""
            CREATE INDEX IDX_SESSION_METRICS
            ON EARNINGSAI_ECOSYSTEM.AGENT_PERFORMANCE_METRICS(SESSION_ID)
        """)
        logger.info("✓ Index created for AGENT_PERFORMANCE_METRICS")

        # Table 4: User Feedback
        logger.info("Creating AGENT_USER_FEEDBACK table...")
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.AGENT_USER_FEEDBACK (
                FEEDBACK_ID NVARCHAR(36) PRIMARY KEY DEFAULT SYSUUID,
                SESSION_ID NVARCHAR(36) NOT NULL,
                DECISION_ID NVARCHAR(36),
                FEEDBACK_TYPE NVARCHAR(20),
                FEEDBACK_TEXT NCLOB,
                CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        logger.info("✓ AGENT_USER_FEEDBACK created")

        cursor.execute("""
            CREATE INDEX IDX_SESSION_FEEDBACK
            ON EARNINGSAI_ECOSYSTEM.AGENT_USER_FEEDBACK(SESSION_ID)
        """)
        logger.info("✓ Index created for AGENT_USER_FEEDBACK")

        # Table 5: Document Processing Status
        logger.info("Creating DOCUMENT_PROCESSING_STATUS table...")
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.DOCUMENT_PROCESSING_STATUS (
                PROCESSING_ID NVARCHAR(36) PRIMARY KEY DEFAULT SYSUUID,
                DOC_ID NVARCHAR(36) NOT NULL,
                STAGE NVARCHAR(50) NOT NULL,
                STATUS NVARCHAR(20) NOT NULL,
                DETAILS NCLOB,
                ERROR_MESSAGE NCLOB,
                STARTED_AT TIMESTAMP,
                COMPLETED_AT TIMESTAMP,
                CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        logger.info("✓ DOCUMENT_PROCESSING_STATUS created")

        cursor.execute("""
            CREATE INDEX IDX_DOC_PROCESSING
            ON EARNINGSAI_ECOSYSTEM.DOCUMENT_PROCESSING_STATUS(DOC_ID, STAGE)
        """)
        logger.info("✓ Index created for DOCUMENT_PROCESSING_STATUS")

        # Commit all changes
        conn.commit()
        logger.info("\n✅ All agent tables created successfully!")

        # Verify tables
        logger.info("\nVerifying tables...")
        cursor.execute("""
            SELECT TABLE_NAME
            FROM SYS.TABLES
            WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
            AND TABLE_NAME LIKE 'AGENT_%'
            OR TABLE_NAME = 'DOCUMENT_PROCESSING_STATUS'
            ORDER BY TABLE_NAME
        """)

        tables = cursor.fetchall()
        logger.info(f"\nFound {len(tables)} agent-related tables:")
        for table in tables:
            logger.info(f"  - {table[0]}")

        return True

    except Exception as e:
        logger.error(f"\n❌ Error creating tables: {str(e)}")
        if conn:
            conn.rollback()
        return False

    finally:
        if cursor:
            cursor.close()
        if conn:
            release_db_connection(conn)


def check_tables_exist():
    """Check if agent tables already exist"""
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        if not conn:
            return False

        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*)
            FROM SYS.TABLES
            WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
            AND (TABLE_NAME LIKE 'AGENT_%' OR TABLE_NAME = 'DOCUMENT_PROCESSING_STATUS')
        """)

        count = cursor.fetchone()[0]
        return count > 0

    except Exception as e:
        logger.error(f"Error checking tables: {str(e)}")
        return False

    finally:
        if cursor:
            cursor.close()
        if conn:
            release_db_connection(conn)


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("Agent Table Initialization Script")
    logger.info("=" * 60)

    # Check if tables already exist
    if check_tables_exist():
        logger.warning("\n⚠️  Agent tables already exist!")
        response = input("Do you want to recreate them? This will drop existing tables. (yes/no): ")

        if response.lower() != 'yes':
            logger.info("Aborted. No changes made.")
            sys.exit(0)

        # Drop existing tables
        logger.info("\nDropping existing tables...")
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

            tables_to_drop = [
                'AGENT_USER_FEEDBACK',
                'AGENT_PERFORMANCE_METRICS',
                'AGENT_DECISIONS_LOG',
                'AGENT_USER_PREFERENCES',
                'DOCUMENT_PROCESSING_STATUS'
            ]

            for table in tables_to_drop:
                try:
                    cursor.execute(f"DROP TABLE EARNINGSAI_ECOSYSTEM.{table} CASCADE")
                    logger.info(f"  Dropped {table}")
                except Exception as e:
                    logger.warning(f"  Could not drop {table}: {str(e)}")

            conn.commit()
            logger.info("✓ Existing tables dropped")

        except Exception as e:
            logger.error(f"Error dropping tables: {str(e)}")
            conn.rollback()
        finally:
            cursor.close()
            release_db_connection(conn)

    # Create tables
    logger.info("\nCreating agent tables...")
    success = create_agent_tables()

    if success:
        logger.info("\n" + "=" * 60)
        logger.info("✅ Agent table initialization complete!")
        logger.info("=" * 60)
        sys.exit(0)
    else:
        logger.error("\n" + "=" * 60)
        logger.error("❌ Agent table initialization failed!")
        logger.error("=" * 60)
        sys.exit(1)
