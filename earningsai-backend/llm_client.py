import os
import json
import requests
from dotenv import load_dotenv
from gen_ai_hub.orchestration.models.config import OrchestrationConfig
from gen_ai_hub.orchestration.models.llm import LLM
from gen_ai_hub.orchestration.models.message import UserMessage, SystemMessage
from gen_ai_hub.orchestration.models.template import Template, TemplateValue
from gen_ai_hub.orchestration.service import OrchestrationService
from gen_ai_hub.orchestration.models.azure_content_filter import AzureContentFilter
from gen_ai_hub.orchestration.models.llama_guard_3_filter import LlamaGuard38bFilter
from gen_ai_hub.orchestration.models.content_filtering import ContentFiltering, InputFiltering, OutputFiltering
from gen_ai_hub.orchestration.exceptions import OrchestrationError
from logger_setup import get_logger
from typing import Optional, List, Dict
from destination_srv import get_destination_service_credentials, generate_token, fetch_destination_details, extract_aicore_credentials
# from db_connection import ORCHESTRATION_SERVICE_URL
# TikTokener for token counting
from tik_tokener import count_tokens, print_token_summary
from contextvars import ContextVar, Token


# Load environment variables
# load_dotenv()

# Setup logger
logger = get_logger()

# Global variables for AIC credentials and orchestration service
AIC_CREDENTIALS = None
ORCHESTRATION_SERVICE = None
ORCHESTRATION_SERVICE_URL = None
_aic_initialized = False
_aic_init_error = None


def _initialize_ai_core():
    """Lazy initialization of AI Core service - only called when actually needed."""
    global AIC_CREDENTIALS, ORCHESTRATION_SERVICE, ORCHESTRATION_SERVICE_URL, _aic_initialized, _aic_init_error

    if _aic_initialized:
        if _aic_init_error:
            raise Exception(
                f"AI Core initialization previously failed: {_aic_init_error}")
        return

    try:
        logger.info("====> llm_client.py -> INITIALIZING AI CORE (LAZY) <====")

        # Load VCAP_SERVICES from environment
        vcap_services = os.environ.get("VCAP_SERVICES")

        # Extract destination service credentials
        destination_service_credentials = get_destination_service_credentials(
            vcap_services)
        logger.info(f"Destination Service Credentials obtained")

        # Generate OAuth token for destination service
        try:
            oauth_token = generate_token(
                uri=destination_service_credentials['dest_auth_url'] +
                "/oauth/token",
                client_id=destination_service_credentials['clientid'],
                client_secret=destination_service_credentials['clientsecret']
            )
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 500:
                raise Exception(
                    "HTTP 500: Check if the client secret is correct.") from e
            else:
                raise

        # Get AIC details from Dest Services
        dest_AIC = "EARNINGS_AIC"
        aicore_details = fetch_destination_details(
            destination_service_credentials['dest_base_url'],
            dest_AIC,
            oauth_token
        )

        logger.info("AIC Destination Details fetched successfully")

        # Extract AIC Details
        AIC_CREDENTIALS = extract_aicore_credentials(aicore_details)

        # Construct the Orchestration url client
        from gen_ai_hub.proxy import GenAIHubProxyClient
        logger.info("Orchestration URL : initialization")
        proxy_client = GenAIHubProxyClient(
            base_url=AIC_CREDENTIALS['aic_base_url'],
            auth_url=AIC_CREDENTIALS['aic_auth_url'],
            client_id=AIC_CREDENTIALS['clientid'],
            client_secret=AIC_CREDENTIALS['clientsecret'],
            resource_group=AIC_CREDENTIALS['resource_group']
        )
        ORCHESTRATION_SERVICE_URL = AIC_CREDENTIALS['ORCHESTRATION_SERVICE_URL']
        ORCHESTRATION_SERVICE = OrchestrationService(
            api_url=ORCHESTRATION_SERVICE_URL, proxy_client=proxy_client)

        logger.info(f"AI Core initialized successfully")
        _aic_initialized = True

    except Exception as e:
        _aic_init_error = str(e)
        _aic_initialized = True  # Mark as attempted
        logger.error(f"Failed to initialize AI Core: {str(e)}")
        raise Exception(f"AI Core initialization failed: {str(e)}") from e


# Define Azure Content Filter thresholds
# CONTENT_FILTER = AzureContentFilter(hate=2, sexual=4, self_harm=0, violence=4)
# Define Azure Content Filter thresholds
# PromptShield disabled to avoid false positives on legitimate business queries
CONTENT_FILTER = AzureContentFilter(
    hate=0, sexual=0, self_harm=0, violence=0, PromptShield=False)
azure_filter = AzureContentFilter(
    hate=0, sexual=0, self_harm=0, violence=0, PromptShield=False)

llama_filter = LlamaGuard38bFilter(violent_crimes=True)


# Model configuration
# v1.0.143: Reduced max_tokens from 200000 to 32768 to prevent memory exhaustion and timeouts
# Previous value (200000) was causing:
# - Worker OOM kills (SIGKILL)
# - 504 Gateway Timeouts (LLM calls taking >180s)
# - High memory usage in Gunicorn workers
MODEL_CONFIG = LLM(
    name="anthropic--claude-3.5-sonnet",
    parameters={
        'temperature': 0.5,
        'max_tokens': 32768,  # Reduced from 200000 to prevent OOM/timeout
        'top_p': 0.9
    }
)


# ---------------------- Changes By - Neel ----------------------------------------
_EXCEL_PROMPT_MODE: ContextVar[bool] = ContextVar(
    "_EXCEL_PROMPT_MODE", default=False)


def enable_excel_prompt_mode() -> Token[bool]:
    """Enable excel mode for current context and return the reset token."""
    return _EXCEL_PROMPT_MODE.set(True)


def reset_excel_prompt_mode(token: Token[bool]) -> None:
    """Reset to the state prior to enable_excel_prompt_mode()."""
    _EXCEL_PROMPT_MODE.reset(token)


def is_excel_prompt_mode() -> bool:
    return _EXCEL_PROMPT_MODE.get()

# def run_orchestration(prompt, error_context="orchestration"):
#     """Run orchestration service with content filtering."""
#     try:
#         if ORCHESTRATION_SERVICE is None:
#             raise ValueError("OrchestrationService not initialized")

#         template = Template(messages=[UserMessage("{{ ?extraction_prompt }}")])
#         config = OrchestrationConfig(template=template, llm=MODEL_CONFIG)
#         config.input_filter = CONTENT_FILTER
#         config.output_filter = CONTENT_FILTER


#         logger.debug(f"Running {error_context} with prompt: {prompt[:100]}...")
#         response = ORCHESTRATION_SERVICE.run(
#             config=config,
#             template_values=[TemplateValue("extraction_prompt", prompt)]
#         )

#         result = response.orchestration_result.choices[0].message.content
#         logger.debug(f"Completed {error_context} with result: {result[:100]}...")

#     # --- Token counting ---
#         input_tokens = count_tokens(prompt)
#         output_tokens = count_tokens(result)
#         total_tokens = input_tokens + output_tokens
#         logger.info(f"Token usage for {error_context}: input={input_tokens}, output={output_tokens}, total={total_tokens}")

#         print_token_summary({
#             #"result": result,
#             "input_tokens": count_tokens(prompt),
#             "output_tokens": count_tokens(result),
#             "total_tokens": count_tokens(prompt) + count_tokens(result)
#             })
#     # --- Token counting ---
#         return result

#     except Exception as e:
#         logger.info(f"Error in {error_context}: {str(e)}", exc_info=True)
#         raise Exception(f"Error in {error_context}: {str(e)}")


def run_orchestration(prompt, error_context="orchestration"):
    """Run orchestration service with content filtering."""
    try:
        # Lazy initialization of AI Core
        _initialize_ai_core()

        if ORCHESTRATION_SERVICE is None:
            raise ValueError("OrchestrationService not initialized")

        template = Template(messages=[UserMessage("{{ ?extraction_prompt }}")])
        filter_module = ContentFiltering(
            input_filtering=InputFiltering(filters=[CONTENT_FILTER])
            # output_filtering=OutputFiltering(filters=[CONTENT_FILTER])
        )
        config = OrchestrationConfig(
            template=template, llm=MODEL_CONFIG, filtering=filter_module)
        # config = OrchestrationConfig(template=template, llm=MODEL_CONFIG)
        # config.input_filter = CONTENT_FILTER
        # config.output_filter = CONTENT_FILTER

        logger.info(f"Running {error_context} with prompt: {prompt[:100]}...")
        # logger.info(f"Running {error_context} with prompt: {prompt}...")
        response = ORCHESTRATION_SERVICE.run(
            config=config,
            template_values=[TemplateValue("extraction_prompt", prompt)]
        )

        result = response.orchestration_result.choices[0].message.content
        logger.info(
            f"Completed {error_context} with result: {result[:100]}...")
        # logger.info(f"Completed {error_context} with result: {result}...")

    # --- Token counting ---
        input_tokens = count_tokens(prompt)
        output_tokens = count_tokens(result)
        total_tokens = input_tokens + output_tokens
        logger.info(
            f"Token usage for {error_context}: input={input_tokens}, output={output_tokens}, total={total_tokens}")

        print_token_summary({
            # "result": result,
            "input_tokens": count_tokens(prompt),
            "output_tokens": count_tokens(result),
            "total_tokens": count_tokens(prompt) + count_tokens(result)
        })
    # --- Token counting ---
        return result
    # except OrchestrationError as e:
    #     raise Exception(e.module_results['input_filtering']['message'])
    except Exception as e:
        logger.error(f"Error in {error_context}: {str(e)}", exc_info=True)
        raise Exception(f"Error in {error_context}: {str(e)}")


def execute_coda_analysis(coda_prompt):
    """Execute CODA analysis."""
    return run_orchestration(coda_prompt, error_context="CODA analysis")


def extract_data_requirements(coda_result):
    """Extract data requirements from CODA analysis."""
    prompt = f"<prompt> extract the data requirements portion of the following text </prompt> <text> {coda_result} </text>"
    return run_orchestration(prompt, error_context="data requirements extraction")


def execute_final_analysis(final_prompt):
    """Execute final analysis."""
    return run_orchestration(final_prompt, error_context="final analysis")


def extract_analysis_steps(coda_result):
    """Extract analysis steps from CODA analysis."""
    prompt = f"<prompt> extract STRICTLY the required analysis and data requirements portion of the following text </prompt> <text> {coda_result} </text>"
    return run_orchestration(prompt, error_context="analysis steps extraction")


def extract_topics(transcript_text: str) -> str:
    """Extract top 5 topics with weights and keywords in HTML format."""
    prompt = f"""<prompt> You are tasked with extracting the top 5 topics discussed in the provided transcript text (e.g., earnings call QnA). For each topic, provide a percentage weightage (summing exactly to 100% across all topics) and 3-5 associated keywords (comma-separated). Output the result STRICTLY in HTML format as an ordered list (<ol>), with each list item (<li>) formatted exactly as: "Topic: <topic_name>, Weight: <percentage>%, Keywords: <keyword1>,<keyword2>,<keyword3>,...".

    Strict Requirements:
    - Analyze ONLY the provided transcript text. Do NOT use external information or infer beyond the text.
    - Identify EXACTLY 5 topics unless fewer distinct topics are present, in which case list only those available and adjust percentages to sum to 100%.
    - If no topics can be identified (e.g., text is too short or unclear), return: <ol><li>Topic: None, Weight: 100%, Keywords: none</li></ol>
    - Topics should reflect key discussion themes (e.g., strategy, operations, innovation), NOT financial metrics (e.g., revenue, profit, stock price, earnings).
    - EXCLUDE summaries, introductions, notifications, caveats, or speaker names in topic descriptions.
    - Ensure percentages are integers and sum to 100%.
    - Keywords should be specific, relevant terms from the transcript (e.g., 'cloud computing', 'AI', 'sustainability').
    - Output ONLY the HTML ordered list (<ol>...</ol>) with no additional text, comments, or explanations.
    - Ensure valid HTML syntax.
    - If the transcript is noisy or fragmented, prioritize coherent themes based on frequency and context.

    Example Output:
    <ol>
        <li>Topic: Cloud Computing, Weight: 30%, Keywords: cloud, infrastructure, services, expansion</li>
        <li>Topic: AI Development, Weight: 25%, Keywords: artificial intelligence, machine learning, algorithms</li>
        <li>Topic: Customer Engagement, Weight: 20%, Keywords: user experience, feedback, retention</li>
        <li>Topic: Product Innovation, Weight: 15%, Keywords: new features, development, launches</li>
        <li>Topic: Sustainability, Weight: 10%, Keywords: eco-friendly, green tech, renewable</li>
    </ol>

    </prompt> <text> {transcript_text} </text>"""
    return run_orchestration(prompt, error_context="data topic extraction")


def data_formatter(final_result: str, excel_final_result: str, Image_Result: Optional[List[Dict[str, str]]] = None) -> str:
    """
    When not in excel mode:
      - Format as you already do (HTML with sections).
    When in excel mode (triggered by Excel prompts):
      - Return ONLY an Executive Summary as bullet points (plain text),
        ignore detailed analysis, stock analysis, and any other sections.
    """
    if is_excel_prompt_mode():
        # Excel-run: bullets only, plain text (no HTML).
        prompt = f"""<prompt>
        You must produce ONLY an Executive Summary as concise bullet points derived STRICTLY from the provided text.
        
        STRICT OUTPUT FORMAT:
        - Return STRICTLY one HTML unordered list: <ul>...<li>...</li>...</ul>
        - Include 3–6 <li> bullets (no nested lists).
        - Each <li> is a single, complete sentence.
        - Normalize numbers: use "bn" for billion, "mn" for million; "YoY" for Year over Year; "QoQ" for Quarter over Quarter.
        - Do NOT include any headings, titles, paragraphs, tables, code, or text outside the <ul>.
        - Do NOT include any "Detailed Analysis" or additional sections.
        - Do NOT invent facts not in the input.
        </prompt>
        <text>{final_result}</text>
        <excel_section>{excel_final_result}</excel_section>"""
        return run_orchestration(prompt, error_context="excel executive summary (HTML bullets)")

    # ------------------ NORMAL CHAT BEHAVIOR (unchanged) ------------------
    """Format final response as HTML with executive summary, main content, stock analysis, and Excel data."""
    stock_section = ""
    if Image_Result:
        stock_section = "<h2>Stock Analysis</h2><div>"
        for result in Image_Result:
            analysis = result.get("analysis", "No stock analysis available")
            stock_section += f"<p>{analysis}</p>"
        stock_section += "</div>"

    prompt = f"""<prompt> Format the final response as HTML content with highlights, bold, and consistent styling. 
    Include up to four sections: 
    1. An Executive Summary at the top, written as a single, cohesive paragraph of full sentences, integrating key drivers and precise numbers. 
    The Executive Summary must not contain bullet points, lists, or list-like structures; it should be a narrative flow. Ensure number formatting is consistent, using bn for Billion, mn for Million, YoY for Year over Year, and QoQ for Quarter over Quarter. 
    Immediately above the <h2>Executive Summary</h2> heading, insert the line:
    <p style="color:gray;"><em>✨ Generated by FinSight.Intelligence. Please review before use.</em></p>
    2. The full main content from the input include Excel data as well STRICTLY NO SEPERATE EXCEL SECTION, formatted with any bullet points on new lines, preserving all original details, quotes, and structure.
    3. A Stock Analysis section if provided, containing only the analysis text formatted as paragraphs.
    Ensure number formatting is consistent, using bn for Billion, mn for Million, YoY for Year over Year, and QoQ for Quarter over Quarter. 
    Keep all quotes unchanged and do not summarize or alter the content beyond formatting. 
    Output only the formatted HTML content, STRICTLY excluding any introductory text such as 'Here is an HTML-formatted summary ', 'Here is the formatted content..' or 'Here is my analysis of..' or 'Here is an HTML-formatted..'. 
    Consolidate the results and exclude CODA Analysis. 
    </prompt> <text> {final_result} </text> <stock_section> {stock_section} </stock_section> <excel_section> {excel_final_result} </excel_section>"""
    return run_orchestration(prompt, error_context="data formatting")
