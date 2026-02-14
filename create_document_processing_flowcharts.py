#!/usr/bin/env python3
"""
Document Processing Flow - PowerPoint Generator
Creates comprehensive flowcharts showing document processing pipeline
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE


def create_presentation():
    """Create PowerPoint with document processing flowcharts"""
    prs = Presentation()
    prs.slide_width = Inches(13.33)  # Widescreen 16:9
    prs.slide_height = Inches(7.5)

    # Title Slide
    create_title_slide(prs)

    # Slide 1: System Architecture Overview
    create_system_architecture_slide(prs)

    # Slide 2: Document Upload Flow
    create_upload_flow_slide(prs)

    # Slide 3: GateKeeper Validation Flow
    create_gatekeeper_flow_slide(prs)

    # Slide 4: Embedding Generation Pipeline
    create_embedding_pipeline_slide(prs)

    # Slide 5: Vector Storage Architecture
    create_vector_storage_slide(prs)

    # Slide 6: Query/Retrieval Flow
    create_query_flow_slide(prs)

    # Slide 7: Agent Communication (A2A Protocol)
    create_a2a_protocol_slide(prs)

    # Slide 8: Technology Stack
    create_tech_stack_slide(prs)

    # Save presentation
    prs.save('Document_Processing_Architecture.pptx')
    print("✅ PowerPoint presentation created: Document_Processing_Architecture.pptx")


def create_title_slide(prs):
    """Create title slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout

    # Add background color
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(0, 51, 102)  # Dark blue

    # Title
    title_box = slide.shapes.add_textbox(
        Inches(1), Inches(2.5), Inches(11.33), Inches(1))
    title_frame = title_box.text_frame
    title_frame.text = "Document Processing Architecture"
    title_para = title_frame.paragraphs[0]
    title_para.font.size = Pt(60)
    title_para.font.bold = True
    title_para.font.color.rgb = RGBColor(255, 255, 255)
    title_para.alignment = PP_ALIGN.CENTER

    # Subtitle
    subtitle_box = slide.shapes.add_textbox(
        Inches(1), Inches(3.8), Inches(11.33), Inches(0.8))
    subtitle_frame = subtitle_box.text_frame
    subtitle_frame.text = "FinSight.Intelligence - Multi-Agent System"
    subtitle_para = subtitle_frame.paragraphs[0]
    subtitle_para.font.size = Pt(32)
    subtitle_para.font.color.rgb = RGBColor(200, 200, 200)
    subtitle_para.alignment = PP_ALIGN.CENTER

    # Footer
    footer_box = slide.shapes.add_textbox(
        Inches(1), Inches(6.5), Inches(11.33), Inches(0.5))
    footer_frame = footer_box.text_frame
    footer_frame.text = "Comprehensive Flow Diagrams & System Design"
    footer_para = footer_frame.paragraphs[0]
    footer_para.font.size = Pt(18)
    footer_para.font.color.rgb = RGBColor(150, 150, 150)
    footer_para.alignment = PP_ALIGN.CENTER


def create_system_architecture_slide(prs):
    """Create system architecture overview slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    # Title
    add_slide_title(slide, "System Architecture Overview")

    # UI Layer
    add_box(slide, Inches(5.5), Inches(1.2), Inches(2.5), Inches(0.6),
            "UI Layer\n(SAPUI5)", RGBColor(52, 152, 219))

    # API Gateway
    add_box(slide, Inches(5.5), Inches(2.2), Inches(2.5), Inches(0.6),
            "API Gateway\n(Flask /api/*)", RGBColor(46, 204, 113))

    # Document Orchestrator
    add_box(slide, Inches(2), Inches(3.5), Inches(2.5), Inches(0.7),
            "Document Orchestrator\n(7-Stage Workflow)", RGBColor(155, 89, 182))

    # GateKeeper Agent
    add_box(slide, Inches(5.5), Inches(3.5), Inches(2.5), Inches(0.7),
            "GateKeeper Agent\n(Copyright Validation)", RGBColor(230, 126, 34))

    # Local AI Agent
    add_box(slide, Inches(9), Inches(3.5), Inches(2.5), Inches(0.7),
            "Local AI Agent\n(Ollama Processing)", RGBColor(231, 76, 60))

    # Embedding Router
    add_box(slide, Inches(5.5), Inches(4.8), Inches(2.5), Inches(0.6),
            "Embedding Router\n(AI Core/Ollama)", RGBColor(52, 73, 94))

    # Vector Stores
    add_box(slide, Inches(2), Inches(5.9), Inches(2.2), Inches(0.6),
            "AI Core Vectors\n(3072→768 dim)", RGBColor(41, 128, 185))

    add_box(slide, Inches(5.5), Inches(5.9), Inches(2.2), Inches(0.6),
            "Ollama Vectors\n(768 dim)", RGBColor(41, 128, 185))

    add_box(slide, Inches(9), Inches(5.9), Inches(2.2), Inches(0.6),
            "HANA BLOB\n(Documents)", RGBColor(41, 128, 185))

    # Arrows
    add_arrow(slide, Inches(6.75), Inches(1.8), Inches(6.75), Inches(2.2))
    add_arrow(slide, Inches(6.75), Inches(2.8), Inches(6.75), Inches(3.5))
    add_arrow(slide, Inches(6.75), Inches(4.2), Inches(6.75), Inches(4.8))
    add_arrow(slide, Inches(6.75), Inches(5.4), Inches(6.75), Inches(5.9))

    # Add legend
    add_text_box(slide, Inches(0.5), Inches(6.5), Inches(12), Inches(0.5),
                 "Key Components: Upload → Validation → Copyright Routing → Embedding Generation → Vector Storage",
                 12, RGBColor(100, 100, 100))


def create_upload_flow_slide(prs):
    """Create document upload flow slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_title(slide, "Document Upload Flow")

    y_start = 1.5
    box_height = 0.55
    spacing = 0.7

    # Flow boxes
    flows = [
        ("1. UI Upload Request", "User uploads document via DocumentLibrary",
         RGBColor(52, 152, 219)),
        ("2. API Endpoint", "POST /api/upload (api_proxy.py)", RGBColor(46, 204, 113)),
        ("3. File Processing", "Read file content, create stream_id",
         RGBColor(155, 89, 182)),
        ("4. Progress Stream", "Initialize SSE stream (600s timeout)",
         RGBColor(230, 126, 34)),
        ("5. Document Orchestrator",
         "Route to GateKeeper for validation", RGBColor(231, 76, 60)),
        ("6. Copyright Detection",
         "GateKeeper analyzes for copyright", RGBColor(241, 196, 15)),
        ("7. Decision Point", "APPROVED/REJECTED/NEEDS_REVIEW", RGBColor(192, 57, 43)),
        ("8. Storage Decision", "Local AI vs AI Core routing", RGBColor(142, 68, 173)),
        ("9. HANA Storage", "Always store in DOCUMENTS table", RGBColor(52, 73, 94)),
        ("10. Embedding Process",
         "Generate & store embeddings (if approved)", RGBColor(26, 188, 156))
    ]

    for i, (title, desc, color) in enumerate(flows):
        y_pos = y_start + (i * spacing)
        add_process_step(slide, Inches(1.5), Inches(y_pos), Inches(10),
                         box_height, title, desc, color)

        if i < len(flows) - 1:
            add_arrow(slide, Inches(6.5), Inches(y_pos + box_height),
                      Inches(6.5), Inches(y_pos + spacing))


def create_gatekeeper_flow_slide(prs):
    """Create GateKeeper validation flow slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_title(slide, "GateKeeper Agent - Copyright Validation Flow")

    # Start
    add_box(slide, Inches(5.5), Inches(1.5), Inches(2.5), Inches(0.6),
            "Document Received", RGBColor(52, 152, 219))

    # Dublin Core Extraction
    add_box(slide, Inches(5.5), Inches(2.5), Inches(2.5), Inches(0.6),
            "Extract Dublin Core\nMetadata", RGBColor(46, 204, 113))

    # Copyright Scan
    add_box(slide, Inches(5.5), Inches(3.5), Inches(2.5), Inches(0.6),
            "Scan for Copyright\nPatterns", RGBColor(155, 89, 182))

    # Decision Diamond
    add_diamond(slide, Inches(5.5), Inches(4.6), Inches(2.5), Inches(0.8),
                "Copyright\nDetected?", RGBColor(230, 126, 34))

    # No Copyright Path
    add_box(slide, Inches(1.5), Inches(5.3), Inches(2.2), Inches(0.6),
            "APPROVED\n→ AI Core Path", RGBColor(46, 204, 113))

    # Copyright Detected Path
    add_box(slide, Inches(9.5), Inches(5.3), Inches(2.2), Inches(0.6),
            "NEEDS_REVIEW\n→ User Consent", RGBColor(241, 196, 15))

    # User Choice
    add_box(slide, Inches(9.5), Inches(6.3), Inches(2.2), Inches(0.6),
            "User Chooses:\nLocal AI or Reject", RGBColor(231, 76, 60))

    # Arrows
    add_arrow(slide, Inches(6.75), Inches(2.1), Inches(6.75), Inches(2.5))
    add_arrow(slide, Inches(6.75), Inches(3.1), Inches(6.75), Inches(3.5))
    add_arrow(slide, Inches(6.75), Inches(4.1), Inches(6.75), Inches(4.6))

    # Decision arrows
    add_arrow(slide, Inches(5.5), Inches(5.0), Inches(2.6), Inches(5.0), "NO")
    add_arrow(slide, Inches(8.0), Inches(5.0),
              Inches(10.6), Inches(5.0), "YES")
    add_arrow(slide, Inches(10.6), Inches(5.9), Inches(10.6), Inches(6.3))

    # Add notes
    add_text_box(slide, Inches(0.5), Inches(6.8), Inches(12), Inches(0.5),
                 "Key Decision: Copyright detection determines routing to AI Core (public domain) vs Local AI (copyrighted)",
                 11, RGBColor(100, 100, 100))


def create_embedding_pipeline_slide(prs):
    """Create embedding generation pipeline slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_title(slide, "Embedding Generation Pipeline")

    # Two parallel paths

    # AI Core Path (Left)
    add_text_box(slide, Inches(1), Inches(1.5), Inches(4.5), Inches(0.4),
                 "AI Core Path (Public Domain)", 16, RGBColor(0, 0, 0), bold=True)

    add_box(slide, Inches(1.5), Inches(2.1), Inches(3.5), Inches(0.5),
            "Text Extraction", RGBColor(52, 152, 219))
    add_arrow(slide, Inches(3.25), Inches(2.6), Inches(3.25), Inches(3.0))

    add_box(slide, Inches(1.5), Inches(3.0), Inches(3.5), Inches(0.5),
            "Document Chunking", RGBColor(46, 204, 113))
    add_arrow(slide, Inches(3.25), Inches(3.5), Inches(3.25), Inches(3.9))

    add_box(slide, Inches(1.5), Inches(3.9), Inches(3.5), Inches(0.5),
            "AI Core Embedding\n(text-embedding-3-large)", RGBColor(155, 89, 182))
    add_arrow(slide, Inches(3.25), Inches(4.4), Inches(3.25), Inches(4.8))

    add_box(slide, Inches(1.5), Inches(4.8), Inches(3.5), Inches(0.5),
            "Dimension Reduction\n3072 → 768 dims", RGBColor(230, 126, 34))
    add_arrow(slide, Inches(3.25), Inches(5.3), Inches(3.25), Inches(5.7))

    add_box(slide, Inches(1.5), Inches(5.7), Inches(3.5), Inches(0.5),
            "Store in HANA\nTRANSCRIPTS/NON_TRANSCRIPTS", RGBColor(26, 188, 156))

    # Local AI Path (Right)
    add_text_box(slide, Inches(7.5), Inches(1.5), Inches(4.5), Inches(0.4),
                 "Local AI Path (Copyrighted)", 16, RGBColor(0, 0, 0), bold=True)

    add_box(slide, Inches(8), Inches(2.1), Inches(3.5), Inches(0.5),
            "Text Extraction", RGBColor(52, 152, 219))
    add_arrow(slide, Inches(9.75), Inches(2.6), Inches(9.75), Inches(3.0))

    add_box(slide, Inches(8), Inches(3.0), Inches(3.5), Inches(0.5),
            "Document Chunking", RGBColor(46, 204, 113))
    add_arrow(slide, Inches(9.75), Inches(3.5), Inches(9.75), Inches(3.9))

    add_box(slide, Inches(8), Inches(3.9), Inches(3.5), Inches(0.5),
            "Ollama Embedding\n(nomic-embed-text)", RGBColor(231, 76, 60))
    add_arrow(slide, Inches(9.75), Inches(4.4), Inches(9.75), Inches(4.8))

    add_box(slide, Inches(8), Inches(4.8), Inches(3.5), Inches(0.5),
            "Native 768 dims\n(No reduction)", RGBColor(241, 196, 15))
    add_arrow(slide, Inches(9.75), Inches(5.3), Inches(9.75), Inches(5.7))

    add_box(slide, Inches(8), Inches(5.7), Inches(3.5), Inches(0.5),
            "Store in HANA\nOLLAMA_* tables", RGBColor(26, 188, 156))

    # Connecting arrow at bottom
    add_arrow(slide, Inches(5.0), Inches(5.95), Inches(8.0), Inches(5.95))
    add_text_box(slide, Inches(6), Inches(6.0), Inches(1.5), Inches(0.3),
                 "Unified Storage", 10, RGBColor(0, 0, 0))


def create_vector_storage_slide(prs):
    """Create vector storage architecture slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_title(slide, "Vector Storage Architecture")

    # HANA Database box
    add_box(slide, Inches(0.5), Inches(1.3), Inches(12), Inches(5.5),
            "", RGBColor(240, 240, 240), line_color=RGBColor(100, 100, 100))
    add_text_box(slide, Inches(1), Inches(1.5), Inches(11), Inches(0.4),
                 "SAP HANA Database", 20, RGBColor(0, 51, 102), bold=True)

    # AI Core Tables
    add_text_box(slide, Inches(1.5), Inches(2.2), Inches(4), Inches(0.3),
                 "AI Core Vector Tables (768-dim)", 14, RGBColor(0, 0, 0), bold=True)

    add_box(slide, Inches(1.5), Inches(2.7), Inches(3.8), Inches(0.5),
            "TRANSCRIPTS\nTranscript PDFs", RGBColor(52, 152, 219))

    add_box(slide, Inches(1.5), Inches(3.4), Inches(3.8), Inches(0.5),
            "NON_TRANSCRIPTS\nRegular PDFs", RGBColor(46, 204, 113))

    add_box(slide, Inches(1.5), Inches(4.1), Inches(3.8), Inches(0.5),
            "EXCEL_NON_TRANSCRIPTS\nExcel Files", RGBColor(155, 89, 182))

    # Ollama Tables
    add_text_box(slide, Inches(7), Inches(2.2), Inches(4.5), Inches(0.3),
                 "Ollama Vector Tables (768-dim)", 14, RGBColor(0, 0, 0), bold=True)

    add_box(slide, Inches(7), Inches(2.7), Inches(4.3), Inches(0.5),
            "OLLAMA_TRANSCRIPTS\nCopyrighted Transcripts", RGBColor(231, 76, 60))

    add_box(slide, Inches(7), Inches(3.4), Inches(4.3), Inches(0.5),
            "OLLAMA_NON_TRANSCRIPTS\nCopyrighted PDFs", RGBColor(230, 126, 34))

    add_box(slide, Inches(7), Inches(4.1), Inches(4.3), Inches(0.5),
            "OLLAMA_EXCEL\nCopyrighted Excel", RGBColor(241, 196, 15))

    # BLOB Storage
    add_box(slide, Inches(1.5), Inches(5.2), Inches(9.8), Inches(0.7),
            "DOCUMENTS (BLOB Storage)\nOriginal file storage with metadata",
            RGBColor(52, 73, 94))

    # Key features
    add_text_box(slide, Inches(0.5), Inches(6.8), Inches(12), Inches(0.5),
                 "Key: Separate vector stores for copyright compliance • Unified dimension (768) for efficient search • BLOB storage for file retrieval",
                 11, RGBColor(100, 100, 100))


def create_query_flow_slide(prs):
    """Create query/retrieval flow slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_title(slide, "Query & Retrieval Flow")

    y = 1.5
    spacing = 0.65

    steps = [
        ("1. User Query", "User asks question in Chat interface", RGBColor(52, 152, 219)),
        ("2. Query Parsing", "Parse query, detect analysis types", RGBColor(46, 204, 113)),
        ("3. Content Filtering", "Azure/Llama Guard safety check", RGBColor(155, 89, 182)),
        ("4. Embedding Generation",
         "Generate query embedding (AI Core)", RGBColor(230, 126, 34)),
        ("5. Multi-Table Search",
         "Parallel search in AI Core + Ollama tables", RGBColor(231, 76, 60)),
        ("6. Cosine Similarity", "Rank documents by similarity score",
         RGBColor(241, 196, 15)),
        ("7. Context Merging", "Merge top-k results from all sources",
         RGBColor(142, 68, 173)),
        ("8. LLM Processing", "GenAI Hub orchestration for analysis", RGBColor(52, 73, 94)),
        ("9. HTML Response", "Format as HTML with citations", RGBColor(26, 188, 156)),
        ("10. UI Display", "Stream response to user via SSE", RGBColor(41, 128, 185))
    ]

    for i, (title, desc, color) in enumerate(steps):
        add_process_step(slide, Inches(1.5), Inches(y + i * spacing),
                         Inches(10), 0.5, title, desc, color)
        if i < len(steps) - 1:
            add_arrow(slide, Inches(6.5), Inches(y + i * spacing + 0.5),
                      Inches(6.5), Inches(y + (i + 1) * spacing))


def create_a2a_protocol_slide(prs):
    """Create A2A protocol slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_title(slide, "Agent-to-Agent (A2A) Communication Protocol")

    # Registry
    add_box(slide, Inches(5.5), Inches(1.5), Inches(2.5), Inches(0.6),
            "Agent Registry\n(Central Directory)", RGBColor(52, 152, 219))

    # Agents
    agents = [
        ("GateKeeper", Inches(1.5), RGBColor(230, 126, 34)),
        ("Local AI", Inches(4.5), RGBColor(231, 76, 60)),
        ("Document Processor", Inches(7.5), RGBColor(46, 204, 113)),
        ("Query Handler", Inches(10.5), RGBColor(155, 89, 182))
    ]

    for name, x, color in agents:
        add_box(slide, x, Inches(3), Inches(2), Inches(0.7),
                f"{name}\nAgent", color)
        # Connect to registry
        add_arrow(slide, x + Inches(1), Inches(2.7), Inches(6.75), Inches(2.1))

    # Communication Flow
    add_text_box(slide, Inches(1), Inches(4.2), Inches(11), Inches(0.4),
                 "Communication Flow:", 16, RGBColor(0, 0, 0), bold=True)

    comm_steps = [
        "1. Agent Registration: Each agent registers capabilities in central registry",
        "2. Capability Discovery: Agents query registry to find other agents",
        "3. Task Routing: Orchestrator routes tasks based on agent capabilities",
        "4. Progress Streaming: Real-time progress updates via ProgressStreamer",
        "5. Error Handling: Automatic fallback and retry mechanisms"
    ]

    y = 4.7
    for step in comm_steps:
        add_text_box(slide, Inches(1.5), Inches(y), Inches(10), Inches(0.3),
                     step, 12, RGBColor(50, 50, 50))
        y += 0.4

    # Key benefits
    add_text_box(slide, Inches(0.5), Inches(6.8), Inches(12), Inches(0.5),
                 "Benefits: Loose coupling • Dynamic agent discovery • Scalable architecture • Fault tolerance",
                 11, RGBColor(100, 100, 100))


def create_tech_stack_slide(prs):
    """Create technology stack slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_title(slide, "Technology Stack")

    stacks = [
        ("Frontend", [
            "SAPUI5 / OpenUI5",
            "JavaScript",
            "SAP Fiori Design"
        ], RGBColor(52, 152, 219)),

        ("Backend", [
            "Python 3.x",
            "Flask Framework",
            "LangChain",
            "GenAI Hub SDK"
        ], RGBColor(46, 204, 113)),

        ("AI/ML", [
            "SAP AI Core",
            "Ollama (Local)",
            "text-embedding-3-large",
            "nomic-embed-text",
            "GPT-4 / Claude"
        ], RGBColor(155, 89, 182)),

        ("Data Storage", [
            "SAP HANA Cloud",
            "Vector Storage",
            "BLOB Storage",
            "Cosine Similarity"
        ], RGBColor(230, 126, 34)),

        ("Integration", [
            "A2A Protocol",
            "RESTful APIs",
            "Server-Sent Events",
            "Progress Streaming"
        ], RGBColor(231, 76, 60)),

        ("Security", [
            "XSUAA Auth",
            "Content Filtering",
            "Copyright Detection",
            "User Consent Mgmt"
        ], RGBColor(142, 68, 173))
    ]

    x_start = 0.8
    y_start = 1.8
    box_width = 2
    box_height = 2
    x_spacing = 2.15

    for i, (category, items, color) in enumerate(stacks):
        col = i % 3
        row = i // 3

        x = x_start + (col * (box_width + x_spacing))
        y = y_start + (row * (box_height + 0.5))

        # Category box
        add_box(slide, Inches(x), Inches(y), Inches(box_width), Inches(0.4),
                category, color)

        # Items
        for j, item in enumerate(items):
            add_text_box(slide, Inches(x + 0.1), Inches(y + 0.5 + j * 0.3),
                         Inches(box_width - 0.2), Inches(0.25),
                         f"• {item}", 10, RGBColor(50, 50, 50))

# Helper functions


def add_slide_title(slide, title_text):
    """Add title to slide"""
    title_box = slide.shapes.add_textbox(
        Inches(0.5), Inches(0.3), Inches(12), Inches(0.6))
    title_frame = title_box.text_frame
    title_frame.text = title_text
    title_para = title_frame.paragraphs[0]
    title_para.font.size = Pt(32)
    title_para.font.bold = True
    title_para.font.color.rgb = RGBColor(0, 51, 102)


def add_box(slide, left, top, width, height, text, fill_color, line_color=None):
    """Add a rectangular box with text"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color

    if line_color:
        shape.line.color.rgb = line_color
    else:
        shape.line.color.rgb = RGBColor(255, 255, 255)

    shape.line.width = Pt(1)

    text_frame = shape.text_frame
    text_frame.text = text
    text_frame.word_wrap = True
    text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE

    for paragraph in text_frame.paragraphs:
        paragraph.alignment = PP_ALIGN.CENTER
        paragraph.font.size = Pt(11)
        paragraph.font.bold = True
        paragraph.font.color.rgb = RGBColor(255, 255, 255)


def add_diamond(slide, left, top, width, height, text, fill_color):
    """Add a diamond shape for decision points"""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.DIAMOND, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.color.rgb = RGBColor(255, 255, 255)
    shape.line.width = Pt(1)

    text_frame = shape.text_frame
    text_frame.text = text
    text_frame.word_wrap = True
    text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE

    for paragraph in text_frame.paragraphs:
        paragraph.alignment = PP_ALIGN.CENTER
        paragraph.font.size = Pt(11)
        paragraph.font.bold = True
        paragraph.font.color.rgb = RGBColor(255, 255, 255)


def add_arrow(slide, x1, y1, x2, y2, label=""):
    """Add an arrow connector"""
    connector = slide.shapes.add_connector(
        1, x1, y1, x2, y2  # 1 = straight connector
    )
    connector.line.color.rgb = RGBColor(100, 100, 100)
    connector.line.width = Pt(2)

    if label:
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        label_box = slide.shapes.add_textbox(
            mid_x - Inches(0.3), mid_y - Inches(0.2),
            Inches(0.6), Inches(0.3)
        )
        label_frame = label_box.text_frame
        label_frame.text = label
        label_para = label_frame.paragraphs[0]
        label_para.font.size = Pt(9)
        label_para.font.bold = True
        label_para.font.color.rgb = RGBColor(200, 0, 0)
        label_para.alignment = PP_ALIGN.CENTER


def add_process_step(slide, left, top, width, height, title, description, color):
    """Add a process step box with title and description"""
    # Main box
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = RGBColor(255, 255, 255)
    shape.line.width = Pt(1)

    # Title
    title_box = slide.shapes.add_textbox(left + Inches(0.1), top + Inches(0.05),
                                         Inches(3), height - Inches(0.1))
    title_frame = title_box.text_frame
    title_frame.text = title
    title_para = title_frame.paragraphs[0]
    title_para.font.size = Pt(12)
    title_para.font.bold = True
    title_para.font.color.rgb = RGBColor(255, 255, 255)

    # Description
    desc_box = slide.shapes.add_textbox(left + Inches(3.2), top + Inches(0.05),
                                        width - Inches(3.3), height - Inches(0.1))
    desc_frame = desc_box.text_frame
    desc_frame.text = description
    desc_para = desc_frame.paragraphs[0]
    desc_para.font.size = Pt(10)
    desc_para.font.color.rgb = RGBColor(255, 255, 255)
    desc_frame.vertical_anchor = MSO_ANCHOR.MIDDLE


def add_text_box(slide, left, top, width, height, text, font_size, color, bold=False):
    """Add a text box"""
    text_box = slide.shapes.add_textbox(left, top, width, height)
    text_frame = text_box.text_frame
    text_frame.text = text
    text_frame.word_wrap = True

    para = text_frame.paragraphs[0]
    para.font.size = Pt(font_size)
    para.font.color.rgb = color
    para.font.bold = bold
    para.alignment = PP_ALIGN.CENTER


if __name__ == "__main__":
    create_presentation()
