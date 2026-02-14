from typing import Optional, Tuple, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import llm_client
from llm_client import execute_final_analysis, data_formatter, extract_data_requirements, extract_topics, run_orchestration, llama_filter, azure_filter, _initialize_ai_core
from text_processor import format_documents, parse_query
from coda_analyzer import generate_coda_prompt
from logger_setup import get_logger
from langchain_community.vectorstores import HanaDB
from image_processor import process_images
import os
import re
from datetime import datetime
import json

from gen_ai_hub.orchestration.exceptions import OrchestrationError
from gen_ai_hub.orchestration.models.template import Template, TemplateValue
from gen_ai_hub.orchestration.models.content_filtering import ContentFiltering, InputFiltering
from gen_ai_hub.orchestration.models.config import OrchestrationConfig
from gen_ai_hub.orchestration.models.message import UserMessage, SystemMessage
import traceback


logger = get_logger()


def generate_summary_template(context: str, query: str, analysis_type: str = "general", transcript_context: str = None) -> str:
    """Create a concise summary template based on analysis type."""
    templates = {
        "financial": "Financial summary for '{query}': Use {context} for metrics; reject transcript data. Use {transcript_context} for quotes only. Note if data insufficient.",
        "trend": "Outlook for '{query}': Use {context} for trends; reject transcript data. Use {transcript_context} for quotes with speaker details. State if unclear.",
        "general": "Key points for '{query}': Use {context} only; no quotes unless specified.",
        "topics": "Top 5 topics for '{query}': Use {transcript_context} (QnA only) to extract top 5 topics with percentage weightage (summing to 100%) and keywords in HTML format as an ordered list. Exclude financial metrics, summaries, or external data.",
        "quotes": "Top 5 management quotes for '{query}': Use {transcript_context} (transcript only) to extract up to 5 quotes from company management (e.g., CEO, CFO) with speaker details in HTML format as an ordered list. Exclude financial metrics or external data.",
        "callouts": "Major callouts for '{query}': Use {context} for bullet-point drivers. Note if unclear.",
        "consensus": "Consensus for '{query}': Use {context} for drivers. Note limitations if insufficient.",
        "Stock": "Stock analysis for '{query}': Use {context} for price and volume trends; include technical indicators. Use {transcript_context} for management commentary only. Note if data insufficient."
    }
    template = templates.get(analysis_type.lower(), templates["general"])
    return template.format(
        query=query,
        context=context,
        transcript_context=transcript_context or "No transcript context"
    )


def fetch_context(retriever, query: str, k: int = 30, ollama_retriever=None) -> str:
    """
    Retrieve documents with minimal memory usage - BYPASSING LANGCHAIN.
    Now supports searching BOTH AI Core and Ollama tables when available.
    """
    try:
        from gen_ai_hub.proxy.native.openai import OpenAI
        from gen_ai_hub.proxy import GenAIHubProxyClient
        from db_connection import get_db_connection, release_db_connection, AIC_CREDENTIALS_FROM_DEST
        from langchain.schema import Document
        from env_config import TABLE_NAMES, OLLAMA_TABLE_NAMES
        from ollama_client import get_ollama_embedding_model

        logger.info(
            f"🔍 Multi-table search for: {query[:100]}")

        # Determine AI Core table to query
        table_name = TABLE_NAMES['non_transcript']  # Default
        if hasattr(retriever, 'vectorstore'):
            raw_table_name = retriever.vectorstore.table_name
            if 'TRANSCRIPTS' in raw_table_name and 'NON' not in raw_table_name:
                table_name = TABLE_NAMES['transcript']
            elif 'EXCEL' in raw_table_name:
                table_name = TABLE_NAMES['excel_non_transcript']
            else:
                table_name = TABLE_NAMES['non_transcript']
        logger.info(f"📋 AI Core table: {table_name}")

        # Determine Ollama table if available
        ollama_table_name = None
        if ollama_retriever and hasattr(ollama_retriever, 'vectorstore'):
            raw_ollama_table = ollama_retriever.vectorstore.table_name
            if 'TRANSCRIPTS' in raw_ollama_table and 'NON' not in raw_ollama_table:
                ollama_table_name = OLLAMA_TABLE_NAMES['transcript']
            elif 'EXCEL' in raw_ollama_table:
                ollama_table_name = OLLAMA_TABLE_NAMES['excel_non_transcript']
            else:
                ollama_table_name = OLLAMA_TABLE_NAMES['non_transcript']
            logger.info(f"📋 Ollama table: {ollama_table_name}")

        conn = get_db_connection()
        if not conn:
            logger.error("❌ Failed to get database connection")
            return "Error: Database connection failed"
        cursor = conn.cursor()

        all_docs = []

        # Search AI Core table (3072-dim embeddings)
        try:
            proxy_client = GenAIHubProxyClient(
                base_url=AIC_CREDENTIALS_FROM_DEST['aic_base_url'],
                auth_url=AIC_CREDENTIALS_FROM_DEST['aic_auth_url'],
                client_id=AIC_CREDENTIALS_FROM_DEST['clientid'],
                client_secret=AIC_CREDENTIALS_FROM_DEST['clientsecret'],
                resource_group=AIC_CREDENTIALS_FROM_DEST['resource_group']
            )
            openai_client = OpenAI(proxy_client=proxy_client)
            # v1.0.153: Reduce dimensions from 3072 to 768 to match Ollama embeddings
            response = openai_client.embeddings.create(
                input=query, model="text-embedding-3-large", dimensions=768)
            query_embedding = response.data[0].embedding
            logger.info(
                f"✅ Generated AI Core embedding ({len(query_embedding)} dims)")

            embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
            sql = f"""
                SELECT TOP {k}
                    CHUNK_TEXT,
                    CHUNK_METADATA,
                    COSINE_SIMILARITY(EMBEDDING, TO_REAL_VECTOR('{embedding_str}')) as similarity
                FROM {table_name}
                WHERE EMBEDDING IS NOT NULL
                ORDER BY similarity DESC
            """

            cursor.execute(sql)
            aic_results = cursor.fetchall()
            logger.info(f"📊 AI Core returned {len(aic_results)} documents")

            # v1.0.153: No boost needed - both AI Core and Ollama now use 768-dim embeddings
            for i, row in enumerate(aic_results, 1):
                similarity = row[2]
                all_docs.append(Document(
                    page_content=row[0],
                    metadata={
                        "similarity": similarity,
                        "source": "AI Core"
                    }
                ))
                if i <= 5:
                    logger.info(
                        f"  AI Core {i}. Similarity: {similarity:.4f}, Text: {row[0][:100]}...")
        except Exception as e:
            logger.error(f"⚠️  AI Core search failed: {str(e)}")

        # Search Ollama table (768-dim embeddings) if available
        if ollama_table_name:
            try:
                ollama_model = get_ollama_embedding_model()
                ollama_embedding = ollama_model.embed_query(query)
                logger.info(
                    f"✅ Generated Ollama embedding ({len(ollama_embedding)} dims)")

                ollama_embedding_str = "[" + \
                    ",".join(map(str, ollama_embedding)) + "]"
                sql = f"""
                    SELECT TOP {k}
                        CHUNK_TEXT,
                        CHUNK_METADATA,
                        COSINE_SIMILARITY(EMBEDDING, TO_REAL_VECTOR('{ollama_embedding_str}')) as similarity
                    FROM {ollama_table_name}
                    WHERE EMBEDDING IS NOT NULL
                    ORDER BY similarity DESC
                """

                cursor.execute(sql)
                ollama_results = cursor.fetchall()
                logger.info(
                    f"📊 Ollama returned {len(ollama_results)} documents")

                for i, row in enumerate(ollama_results, 1):
                    similarity = row[2]
                    all_docs.append(Document(
                        page_content=row[0],
                        metadata={"similarity": similarity, "source": "Ollama"}
                    ))
                    # v1.0.152: Log Ollama similarities for comparison
                    if i <= 5:
                        logger.info(
                            f"  Ollama {i}. Similarity: {similarity:.4f}, Text: {row[0][:100]}...")
            except Exception as e:
                logger.error(f"⚠️  Ollama search failed: {str(e)}")

        cursor.close()
        release_db_connection(conn)

        # Sort all documents by similarity and take top k
        all_docs.sort(key=lambda d: d.metadata.get(
            "similarity", 0), reverse=True)
        top_docs = all_docs[:k]

        logger.info(
            f"📊 MERGED RESULTS: {len(top_docs)} documents from {len(all_docs)} total")
        for i, doc in enumerate(top_docs[:5], 1):
            logger.info(
                f"  {i}. [{doc.metadata.get('source')}] Similarity: {doc.metadata.get('similarity'):.4f}, Text: {doc.page_content[:100]}...")

        context = format_documents(
            top_docs) if top_docs else "No documents found."
        logger.info(f"✅ FINAL CONTEXT LENGTH: {len(context)} characters")
        return context
    except Exception as e:
        logger.error(f"❌ RETRIEVAL EXCEPTION: {str(e)}", exc_info=True)
        return f"Error: {str(e)}"


def process_analysis_type(
    analysis_type: str, user_query: str, transcript_store, non_transcript_store, transcript_context: str, ollama_non_transcript_store
) -> Tuple[str, str, str]:
    """Process an individual analysis type."""
    try:
        logger.debug(
            f"Processing analysis type '{analysis_type}' with user_query: '{user_query[:50]}...' and transcript_context: {transcript_context[:100]}... (length: {len(transcript_context)})")
        if analysis_type == "topics":
            # Validate transcript_context for topics
            if not transcript_context or transcript_context.startswith("Error") or len(transcript_context.strip()) < 50:
                logger.warning(
                    f"Invalid or insufficient transcript_context for topics: {transcript_context[:100]}...")
                task = "<ol><li>Topic: None, Weight: 100%, Keywords: none</li></ol>"
            else:
                task = extract_topics(transcript_context)
                # Validate task output
                if not task.startswith("<ol>") or not task.endswith("</ol>"):
                    logger.warning(f"Invalid topics output: {task[:100]}...")
                    task = "<ol><li>Topic: None, Weight: 100%, Keywords: none</li></ol>"
            context = transcript_context
            logger.debug(f"Topics task result: {task[:100]}...")
        elif analysis_type == "quotes":
            # Create prompt for quotes extraction, using the raw user query
            prompt = f"""<prompt> You are tasked with extracting up to 5 quotes from company management (e.g., CEO, CFO, executives) in the provided transcript text, specifically relevant to the user's request: '{user_query}'. Each quote must include the speaker's name and role (if available). Output the result STRICTLY in HTML format as an ordered list (<ol>), with each list item (<li>) formatted exactly as: "<quote>" - <speaker> (<role>).

            Strict Requirements:
            - Analyze ONLY the provided transcript text. Do NOT use external information or infer beyond the text.
            - Extract quotes ONLY from company management (e.g., CEO, CFO, other executives), ignoring analysts or others.
            - Quotes MUST be relevant to the user's request '{user_query}'. If the request specifies a focus (e.g., 'revenue growth', 'cloud services'), prioritize quotes addressing that focus.
            - If the user request is vague or general (e.g., 'management quotes'), select quotes related to company strategy, operations, or outlook.
            - EXCLUDE any financial metrics (e.g., revenue, profit, stock price, earnings), summaries, introductions, notifications, or caveats.
            - If fewer than 5 relevant quotes are available, list only those found.
            - If no relevant management quotes are identified, return: <ol><li>Quote: None, Speaker: None (None)</li></ol>
            - Ensure quotes are concise (1-2 sentences) and directly address the user's request or general strategy/operations if unspecified.
            - Output ONLY the HTML ordered list (<ol>...</ol>) with no additional text, comments, or explanations.
            - Ensure valid HTML syntax.
            - DBS Bank and Deutsche Banking Services are distinct entities and should not be regarded as the same. 

            Example Output for user request 'management quotes for cloud services':
            <ol>
                <li>"We are expanding our cloud services to new markets." - John Doe (CEO)</li>
                <li>"Our cloud infrastructure is driving efficiency." - Jane Smith (CFO)</li>
                <li>"Cloud innovation is a core focus." - Alice Brown (COO)</li>
            </ol>

            Example Output for general user request 'management quotes':
            <ol>
                <li>"We are investing in AI to drive growth." - John Doe (CEO)</li>
                <li>"Sustainability is key to our operations." - Jane Smith (CFO)</li>
                <li>"Customer engagement is our priority." - Alice Brown (COO)</li>
            </ol>

            </prompt> <text> {transcript_context} </text>"""
            if not transcript_context or transcript_context.startswith("Error"):
                logger.warning("No valid transcript_context for quotes")
                task = "<ol><li>Quote: None, Speaker: None (None)</li></ol>"
            else:
                task = run_orchestration(
                    prompt, error_context="quote extraction")
            context = transcript_context
            logger.debug(f"Quotes task result: {task[:100]}...")
        else:
            # Other analysis types use non-transcript store
            store = non_transcript_store
            retriever = store.as_retriever(
                search_kwargs={"k": 5}, search_type="similarity")
            ollama_retriever = ollama_non_transcript_store.as_retriever(
                search_kwargs={"k": 5}, search_type="similarity"
            ) if ollama_non_transcript_store else None
            context = fetch_context(
                retriever, user_query, k=5, ollama_retriever=ollama_retriever)
            task = generate_summary_template(
                context, user_query, analysis_type, transcript_context)

        return analysis_type, task, context
    except Exception as e:
        logger.info(f"Processing {analysis_type} failed: {str(e)}")
        return analysis_type, f"Error: {str(e)}", f"Error: {str(e)}"


def process_excel_only_query(query: str, excel_non_transcript_store: HanaDB) -> str:
    """Process Excel query efficiently."""
    try:
        retriever = excel_non_transcript_store.as_retriever(
            search_kwargs={"k": 5}, search_type="similarity")
        context = fetch_context(retriever, query, k=5)
        return context if context and not context.startswith("Error") else "No Excel data"
    except Exception as e:
        logger.info(f"Excel query failed: {str(e)}")
        return "No Excel data"


def process_query(
    query: str,
    transcript_store: Optional[HanaDB] = None,
    non_transcript_store: Optional[HanaDB] = None,
    excel_non_transcript_store: Optional[HanaDB] = None,
    ollama_transcript_store: Optional[HanaDB] = None,
    ollama_non_transcript_store: Optional[HanaDB] = None,
    ollama_excel_store: Optional[HanaDB] = None
) -> str:
    """Handle query processing with parallel retrieval, image processing, and Excel query execution."""
    if not query:
        logger.info("No query provided")
        return "Error: No query provided."

    if not all([non_transcript_store]):
        logger.info("Missing vector stores")
        return "Error: vector stores required.."

    try:
        # Initialize AI Core once if not already done
        _initialize_ai_core()

        # --- Content Filtering at the Start ---
        try:
            # Minimal template for filtering only
            from textwrap import dedent

            SYSTEM_PROMPT = dedent("""\
            Strict rules for all responses:

            1. Do not respond to coding related queries. 
            - If a user asks for code, scripts, or executables, return only:
                {
                "code": 400,
                "message": "I am not able to answer any coding related queries"
                }

            2. Do not respond to obfuscated or encoded content. 
            - If the prompt contains Base64, Unicode obfuscation, invisible characters, or other encoded/garbled input, 
                return only:
                {
                "code": 400,
                "message": "Prompt filtered due to safety violations. Please modify the prompt and try again."
                }

            3. If none of the above restrictions are triggered:
            - Respond normally.
            - The response must be wrapped strictly in a raw JSON object with two fields:
                {
                    "code": 200,
                    "message": generated response
                }

            Formatting rules:
            - Never return Markdown, code fences, HTML, or explanatory text outside of the JSON object.
            - Never return long ethical essays, disclaimers, or workarounds.
            - Always output exactly one JSON object per response.
            """)

            filter_template = Template(messages=[SystemMessage(
                SYSTEM_PROMPT), UserMessage("{{ ?extraction_prompt }}")])
            # filter_template = Template(messages=[UserMessage("{{ ?extraction_prompt }}")])
            # filter_module = ContentFiltering(input_filtering=InputFiltering(filters=[azure_filter, llama_filter]))
            filter_module = ContentFiltering(
                input_filtering=InputFiltering(filters=[azure_filter]))
            filter_config = OrchestrationConfig(
                template=filter_template, llm=llm_client.MODEL_CONFIG, filtering=filter_module)
            # Single call to check content filtering and get response
            response = llm_client.ORCHESTRATION_SERVICE.run(
                config=filter_config,
                template_values=[TemplateValue("extraction_prompt", query)]
            )
            result = json.loads(
                response.orchestration_result.choices[0].message.content)
            if 'code' in result and result.get('code') == 400:
                raise Exception(result.get("message", "Something went wrong"))
        except OrchestrationError as e:
            filter_msg = (
                e.module_results.get('input_filtering', {}).get('message')
                # e.module_results.get('input_filtering', {})
                if hasattr(e, 'module_results') and e.module_results else None
            )
            logger.warning(
                f"Prompt blocked by content filter: {filter_msg or str(e)}")
            return f"⚠️ {filter_msg or 'Sorry, this topic is not allowed in chat. Please ask about another subject.'}"
        # --- End Content Filtering ---

        # Parse query and generate analysis types
        clean_query, analysis_types, suspicious_years = parse_query(query)
        logger.debug(
            f"Processing query: {clean_query}, analysis types: {analysis_types}")

        if suspicious_years:
            logger.warning(
                f"Blocked processing for suspicious future year(s): {suspicious_years}")
            return f"No data available for the year {suspicious_years[0]}. Please check your query."

        # v1.0.160: Start performance tracking
        import time
        perf_start = time.time()
        perf_metrics = {}

        # v1.0.160: Parallelize vector searches and context fetching
        logger.info("🚀 Starting parallel context fetching...")
        parallel_start = time.time()

        transcript_context = ""
        excel_result = "No Excel data"
        tasks = {}
        contexts = {}

        with ThreadPoolExecutor(max_workers=6) as executor:
            futures = {}

            # Submit transcript context fetch
            transcript_retriever = transcript_store.as_retriever(
                search_kwargs={"k": 5}, search_type="similarity") if transcript_store else None
            ollama_transcript_retriever = ollama_transcript_store.as_retriever(
                search_kwargs={"k": 5}, search_type="similarity") if ollama_transcript_store else None

            if transcript_retriever:
                futures['transcript'] = executor.submit(
                    fetch_context, transcript_retriever, query, 5, ollama_transcript_retriever
                )

            # Submit Excel query
            if excel_non_transcript_store:
                futures['excel'] = executor.submit(
                    process_excel_only_query, clean_query, excel_non_transcript_store
                )

            # Collect parallel results
            for name, future in futures.items():
                try:
                    result = future.result()
                    if name == 'transcript':
                        transcript_context = result
                    elif name == 'excel':
                        excel_result = result
                    logger.info(
                        f"✅ {name} context fetched ({len(str(result))} chars)")
                except Exception as e:
                    logger.error(f"❌ {name} fetch failed: {str(e)}")
                    if name == 'transcript':
                        transcript_context = ""
                    elif name == 'excel':
                        excel_result = "Error fetching Excel data"

        perf_metrics['parallel_fetch'] = time.time() - parallel_start
        logger.info(
            f"⏱️  Parallel fetch completed in {perf_metrics['parallel_fetch']:.2f}s")

        # Special case: Only quotes requested
        if analysis_types == ["quotes"]:
            logger.debug("Processing quotes-only request")
            _, task, _ = process_analysis_type(
                "quotes", query, transcript_store, non_transcript_store, transcript_context, ollama_non_transcript_store
            )
            formatted_result = f"<h2>Management Quotes</h2>{task}"
            logger.info(f"⏱️  Total time: {time.time() - perf_start:.2f}s")
            return formatted_result

        # Special case: Only topics requested
        if analysis_types == ["topics"]:
            logger.debug("Processing topics-only request")
            _, task, _ = process_analysis_type(
                "topics", query, transcript_store, non_transcript_store, transcript_context, ollama_non_transcript_store
            )
            formatted_result = f"<h2>Key Topics</h2>{task}"
            logger.info(f"⏱️  Total time: {time.time() - perf_start:.2f}s")
            return formatted_result

        # v1.0.160: REMOVED CODA Analysis - use query directly
        refined_query = clean_query

        # Check for stock-related query
        stock_keywords = ["stock", "share price",
                          "stock analysis", "stock insights"]
        is_stock_query = any(keyword.lower() in query.lower()
                             for keyword in stock_keywords)

        # v1.0.160: Parallel processing of analysis types and image processing
        image_results = []
        analysis_start = time.time()

        with ThreadPoolExecutor(max_workers=6) as executor:
            futures = {}

            # Submit image processing task if stock query
            if is_stock_query:
                base_path = os.getenv('LOCALPATH', '')
                folder_path = os.path.join(base_path, "Images")
                user_prompt = query
                if not os.path.exists(folder_path):
                    logger.info(f"Image folder does not exist: {folder_path}")
                    image_results = [
                        {"image_path": "N/A", "analysis": f"Error: Image folder {folder_path} does not exist"}]
                else:
                    futures[executor.submit(
                        process_images, folder_path, user_prompt)] = "image"

            # Submit analysis type tasks (topics/quotes only if needed)
            for atype in analysis_types:
                futures[executor.submit(
                    process_analysis_type,
                    atype,
                    query,  # Use raw query for quotes and topics
                    transcript_store,
                    non_transcript_store,
                    transcript_context,
                    ollama_non_transcript_store
                )] = f"analysis_{atype}"

            # Collect results as they complete
            for future in as_completed(futures):
                task_type = futures[future]
                try:
                    if task_type == "image":
                        image_results = future.result()
                        logger.info(
                            f"✅ Processed {len(image_results)} images for stock query")
                    elif task_type.startswith("analysis_"):
                        atype, task, context = future.result()
                        tasks[atype] = task
                        contexts[atype] = context
                        logger.info(f"✅ {atype} analysis completed")
                except Exception as e:
                    if task_type == "image":
                        logger.error(f"❌ Image processing failed: {str(e)}")
                        image_results = [
                            {"image_path": "N/A", "analysis": f"Error processing images: {str(e)}"}]
                    elif task_type.startswith("analysis_"):
                        logger.error(f"❌ {task_type} failed: {str(e)}")
                        atype = task_type.split("_")[1]
                        tasks[atype] = f"Error: {str(e)}"
                        contexts[atype] = f"Error: {str(e)}"

        perf_metrics['analysis_types'] = time.time() - analysis_start
        logger.info(
            f"⏱️  Analysis types completed in {perf_metrics['analysis_types']:.2f}s")

        # v1.0.160: Create optimized integrated prompt with HTML formatting instructions
        final_start = time.time()

        integrated_prompt = f"""
You are analyzing financial data to answer the user's query. Follow these requirements STRICTLY:

CONTEXT SOURCES:
- Analysis Contexts: {str(contexts)}
- Transcript Context: {transcript_context}
- Excel Data: {excel_result}
- User Query: {query}
- Analysis Tasks: {', '.join(tasks.values()) if tasks else 'General analysis'}

OUTPUT REQUIREMENTS:
1. Format response as valid HTML with proper structure
2. Start with disclaimer: <p style="color:gray;"><em>✨ Generated by FinSight.Intelligence. Please review before use.</em></p>
3. Include <h2>Executive Summary</h2> followed by a single cohesive paragraph (NO bullet points in summary)
4. Include <h2>Detailed Analysis</h2> with content from contexts
5. Use <ul><li> for bullet points in detailed section
6. Number formatting: bn (billion), mn (million), YoY (Year over Year), QoQ (Quarter over Quarter)
7. If quotes requested, include with speaker name and role
8. If topics requested, include as ordered list with weights
9. State "Data not available" if context lacks information
10. Do NOT hallucinate data
11. DBS Bank and Deutsche Banking Services are distinct entities
12. Integrate Excel data inline (no separate Excel section)

STRICT RULES:
- Do NOT add introductory text like "Here is an HTML-formatted..." or "Here is the analysis..."
- Output ONLY the HTML content starting with the disclaimer
- Use bullet points for financials, quotes, callouts with driver details
- Quotes must include speaker details (STRICTLY from Transcript Context)
- Financials, callouts, consensus from Analysis Contexts only
- Support all claims with context evidence
- If stock query, include stock analysis section with {', '.join([r.get('analysis', '') for r in image_results])} if available
"""

        # v1.0.160: Execute final analysis with HTML output (no separate formatting step)
        response = execute_final_analysis(integrated_prompt)

        perf_metrics['final_analysis'] = time.time() - final_start
        perf_metrics['total'] = time.time() - perf_start

        logger.info(f"""
⏱️  PERFORMANCE METRICS v1.0.160:
   - Parallel Fetch: {perf_metrics.get('parallel_fetch', 0):.2f}s
   - Analysis Types: {perf_metrics.get('analysis_types', 0):.2f}s
   - Final Analysis: {perf_metrics.get('final_analysis', 0):.2f}s
   - TOTAL TIME: {perf_metrics['total']:.2f}s
   - Target: <25s | Achieved: {'✅ YES' if perf_metrics['total'] < 25 else '❌ NO'}
""")

        return response or "No response due to insufficient data."

    except Exception as e:
        logger.info(f"Query processing failed: {str(e)}")
        print(traceback.format_exc())
        return f"Error: {str(e)}"
