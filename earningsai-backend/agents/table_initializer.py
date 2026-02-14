"""
Agent Table Initializer - Creates agent tables if they don't exist

This module is imported by server.py and creates tables on startup
"""

import logging

logger = logging.getLogger('EarningsAnalysis')


def initialize_agent_tables(db_connection):
    """
    Initialize agent tables in HANA if they don't exist

    Args:
        db_connection: Active HANA database connection

    Returns:
        bool: True if successful, False otherwise
    """

    if not db_connection:
        logger.warning(
            "No database connection provided - skipping agent table initialization")
        return False

    cursor = None

    try:
        cursor = db_connection.cursor()

        # Set schema
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        # Check if agent tables already exist
        cursor.execute("""
            SELECT COUNT(*)
            FROM SYS.TABLES
            WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
            AND TABLE_NAME = 'AGENT_USER_PREFERENCES'
        """)

        exists = cursor.fetchone()[0] > 0

        if exists:
            logger.info("Agent tables already exist - skipping initialization")
            return True

        logger.info("Creating agent tables...")

        # Table 1: User Preferences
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
        cursor.execute("""
            CREATE INDEX IDX_USER_PREF
            ON EARNINGSAI_ECOSYSTEM.AGENT_USER_PREFERENCES(USER_ID, PREFERENCE_TYPE)
        """)
        logger.info("✓ AGENT_USER_PREFERENCES created")

        # Table 2: Agent Decisions Log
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
        cursor.execute("""
            CREATE INDEX IDX_SESSION_DECISIONS
            ON EARNINGSAI_ECOSYSTEM.AGENT_DECISIONS_LOG(SESSION_ID)
        """)
        cursor.execute("""
            CREATE INDEX IDX_USER_DECISIONS
            ON EARNINGSAI_ECOSYSTEM.AGENT_DECISIONS_LOG(USER_ID, DECISION_TYPE)
        """)
        logger.info("✓ AGENT_DECISIONS_LOG created")

        # Table 3: Agent Performance Metrics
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
        cursor.execute("""
            CREATE INDEX IDX_SESSION_METRICS
            ON EARNINGSAI_ECOSYSTEM.AGENT_PERFORMANCE_METRICS(SESSION_ID)
        """)
        logger.info("✓ AGENT_PERFORMANCE_METRICS created")

        # Table 4: User Feedback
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
        cursor.execute("""
            CREATE INDEX IDX_SESSION_FEEDBACK
            ON EARNINGSAI_ECOSYSTEM.AGENT_USER_FEEDBACK(SESSION_ID)
        """)
        logger.info("✓ AGENT_USER_FEEDBACK created")

        # Table 5: Document Processing Status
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
        cursor.execute("""
            CREATE INDEX IDX_DOC_PROCESSING
            ON EARNINGSAI_ECOSYSTEM.DOCUMENT_PROCESSING_STATUS(DOC_ID, STAGE)
        """)
        logger.info("✓ DOCUMENT_PROCESSING_STATUS created")

        # Commit changes
        db_connection.commit()

        logger.info("✅ All agent tables created successfully!")
        return True

    except Exception as e:
        logger.error(f"Error creating agent tables: {str(e)}")
        if db_connection:
            db_connection.rollback()
        return False

    finally:
        if cursor:
            cursor.close()


def initialize_a2a_tables(db_connection):
    """
    Initialize A2A protocol tables in HANA if they don't exist

    These tables persist messages and tasks as per A2A protocol requirements
    Reference: https://a2a-protocol.org/latest/topics/key-concepts/

    Args:
        db_connection: Active HANA database connection

    Returns:
        bool: True if successful, False otherwise
    """

    if not db_connection:
        logger.warning(
            "No database connection provided - skipping A2A table initialization")
        return False

    cursor = None

    try:
        cursor = db_connection.cursor()

        # Set schema
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        # Check if A2A tables already exist
        cursor.execute("""
            SELECT COUNT(*)
            FROM SYS.TABLES
            WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
            AND TABLE_NAME = 'A2A_MESSAGES'
        """)

        exists = cursor.fetchone()[0] > 0

        if exists:
            logger.info(
                "A2A protocol tables already exist - skipping initialization")
            return True

        logger.info("Creating A2A protocol tables...")

        # Table 1: A2A_MESSAGES - Stores all messages exchanged in A2A protocol interactions
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.A2A_MESSAGES (
                MESSAGE_ID NVARCHAR(36) PRIMARY KEY DEFAULT SYSUUID,
                SESSION_ID NVARCHAR(36) NOT NULL,
                TASK_ID NVARCHAR(36),
                ROLE NVARCHAR(20) NOT NULL,
                CONTENT NCLOB,
                TIMESTAMP TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                METADATA NCLOB,
                PARENT_MESSAGE_ID NVARCHAR(36),
                STATUS NVARCHAR(20) DEFAULT 'active',
                CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UPDATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE INDEX IDX_A2A_MESSAGES_SESSION
            ON EARNINGSAI_ECOSYSTEM.A2A_MESSAGES(SESSION_ID, TIMESTAMP DESC)
        """)
        cursor.execute("""
            CREATE INDEX IDX_A2A_MESSAGES_TASK
            ON EARNINGSAI_ECOSYSTEM.A2A_MESSAGES(TASK_ID)
        """)
        cursor.execute("""
            CREATE INDEX IDX_A2A_MESSAGES_PARENT
            ON EARNINGSAI_ECOSYSTEM.A2A_MESSAGES(PARENT_MESSAGE_ID)
        """)
        logger.info("✓ A2A_MESSAGES created")

        # Table 2: A2A_TASKS - Stores all tasks created and executed in A2A protocol
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.A2A_TASKS (
                TASK_ID NVARCHAR(36) PRIMARY KEY DEFAULT SYSUUID,
                SESSION_ID NVARCHAR(36) NOT NULL,
                AGENT_ID NVARCHAR(100) NOT NULL,
                CAPABILITY NVARCHAR(100) NOT NULL,
                INPUT_PARAMS NCLOB,
                OUTPUT_RESULT NCLOB,
                STATUS NVARCHAR(20) DEFAULT 'pending',
                ERROR_MESSAGE NCLOB,
                CREATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                STARTED_AT TIMESTAMP,
                COMPLETED_AT TIMESTAMP,
                DURATION_MS INTEGER,
                METADATA NCLOB,
                PARENT_TASK_ID NVARCHAR(36),
                RETRY_COUNT INTEGER DEFAULT 0,
                UPDATED_AT TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE INDEX IDX_A2A_TASKS_SESSION
            ON EARNINGSAI_ECOSYSTEM.A2A_TASKS(SESSION_ID, CREATED_AT DESC)
        """)
        cursor.execute("""
            CREATE INDEX IDX_A2A_TASKS_AGENT
            ON EARNINGSAI_ECOSYSTEM.A2A_TASKS(AGENT_ID, STATUS)
        """)
        cursor.execute("""
            CREATE INDEX IDX_A2A_TASKS_CAPABILITY
            ON EARNINGSAI_ECOSYSTEM.A2A_TASKS(CAPABILITY, STATUS)
        """)
        cursor.execute("""
            CREATE INDEX IDX_A2A_TASKS_PARENT
            ON EARNINGSAI_ECOSYSTEM.A2A_TASKS(PARENT_TASK_ID)
        """)
        cursor.execute("""
            CREATE INDEX IDX_A2A_TASKS_PERF
            ON EARNINGSAI_ECOSYSTEM.A2A_TASKS(STATUS, COMPLETED_AT DESC)
        """)
        logger.info("✓ A2A_TASKS created")

        # Commit changes
        db_connection.commit()

        logger.info("✅ All A2A protocol tables created successfully!")
        return True

    except Exception as e:
        logger.error(f"Error creating A2A tables: {str(e)}")
        if db_connection:
            db_connection.rollback()
        return False

    finally:
        if cursor:
            cursor.close()


def initialize_vector_tables(db_connection):
    """
    Initialize vector embedding tables in HANA if they don't exist

    Args:
        db_connection: Active HANA database connection

    Returns:
        bool: True if successful, False otherwise
    """

    if not db_connection:
        logger.warning(
            "No database connection provided - skipping vector table initialization")
        return False

    cursor = None

    try:
        cursor = db_connection.cursor()

        # Set schema
        cursor.execute("SET SCHEMA EARNINGSAI_ECOSYSTEM")

        # Check if vector tables already exist
        cursor.execute("""
            SELECT COUNT(*)
            FROM SYS.TABLES
            WHERE SCHEMA_NAME = 'EARNINGSAI_ECOSYSTEM'
            AND TABLE_NAME = 'GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS'
        """)

        exists = cursor.fetchone()[0] > 0

        if exists:
            logger.info(
                "Vector embedding tables already exist - skipping initialization")
            return True

        logger.info("Creating vector embedding tables...")

        # Table 1: Transcript Embeddings
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS (
                DOC_ID NVARCHAR(36) NOT NULL,
                CHUNK_ID NVARCHAR(100) NOT NULL,
                CHUNK_TEXT NCLOB,
                CHUNK_METADATA NCLOB,
                EMBEDDING REAL_VECTOR(3072),
                CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (DOC_ID, CHUNK_ID)
            )
        """)
        cursor.execute("""
            CREATE INDEX IDX_TRANSCRIPTS_DOC_ID
            ON EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS(DOC_ID)
        """)
        logger.info("✓ GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS created")

        # Table 2: Non-Transcript (PDF) Embeddings
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS (
                DOC_ID NVARCHAR(36) NOT NULL,
                CHUNK_ID NVARCHAR(100) NOT NULL,
                CHUNK_TEXT NCLOB,
                CHUNK_METADATA NCLOB,
                EMBEDDING REAL_VECTOR(3072),
                CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (DOC_ID, CHUNK_ID)
            )
        """)
        cursor.execute("""
            CREATE INDEX IDX_NON_TRANSCRIPTS_DOC_ID
            ON EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS(DOC_ID)
        """)
        logger.info("✓ GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS created")

        # Table 3: Excel Non-Transcript Embeddings
        cursor.execute("""
            CREATE TABLE EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS (
                DOC_ID NVARCHAR(36) NOT NULL,
                CHUNK_ID NVARCHAR(100) NOT NULL,
                CHUNK_TEXT NCLOB,
                CHUNK_METADATA NCLOB,
                EMBEDDING REAL_VECTOR(3072),
                CREATED_DATE TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (DOC_ID, CHUNK_ID)
            )
        """)
        cursor.execute("""
            CREATE INDEX IDX_EXCEL_NON_TRANSCRIPTS_DOC_ID
            ON EARNINGSAI_ECOSYSTEM.GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS(DOC_ID)
        """)
        logger.info(
            "✓ GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS created")

        # Commit changes
        db_connection.commit()

        logger.info("✅ All vector embedding tables created successfully!")
        return True

    except Exception as e:
        logger.error(f"Error creating vector tables: {str(e)}")
        if db_connection:
            db_connection.rollback()
        return False

    finally:
        if cursor:
            cursor.close()
