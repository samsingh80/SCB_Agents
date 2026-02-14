#!/usr/bin/env python3
"""
Single Slide - Complete Agent Communication Flow
End-to-end document processing with agent interactions
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE


def create_presentation():
    """Create single-slide PowerPoint with complete agent flow"""
    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)

    slide = prs.slides.add_slide(prs.slide_layouts[6])

    # Title
    title_box = slide.shapes.add_textbox(
        Inches(0.3), Inches(0.2), Inches(12.7), Inches(0.5))
    title_frame = title_box.text_frame
    title_frame.text = "Document Processing - Complete Agent Communication Flow"
    title_para = title_frame.paragraphs[0]
    title_para.font.size = Pt(28)
    title_para.font.bold = True
    title_para.font.color.rgb = RGBColor(0, 51, 102)
    title_para.alignment = PP_ALIGN.CENTER

    # === LEFT SIDE: DOCUMENT UPLOAD FLOW ===
    y_start = 1.0
    x_left = 0.5

    add_section_label(slide, x_left, y_start,
                      "📤 DOCUMENT UPLOAD", RGBColor(52, 152, 219))

    # 1. User uploads document
    add_flow_box(slide, x_left, y_start + 0.4, 2.8, 0.4,
                 "1. User Upload", "UI (SAPUI5)", RGBColor(52, 152, 219))
    add_arrow_down(slide, x_left + 1.4, y_start + 0.8)

    # 2. API Gateway
    add_flow_box(slide, x_left, y_start + 1.0, 2.8, 0.4,
                 "2. API Gateway", "POST /api/upload", RGBColor(46, 204, 113))
    add_arrow_down(slide, x_left + 1.4, y_start + 1.4)

    # 3. Document Orchestrator
    add_flow_box(slide, x_left, y_start + 1.6, 2.8, 0.4,
                 "3. Orchestrator", "Coordinates workflow", RGBColor(155, 89, 182))
    add_arrow_down(slide, x_left + 1.4, y_start + 2.0)

    # 4. GateKeeper Agent
    add_flow_box(slide, x_left, y_start + 2.2, 2.8, 0.5, "4. GateKeeper Agent",
                 "Copyright scan + Metadata", RGBColor(230, 126, 34))

    # Decision point
    add_decision_diamond(slide, x_left + 0.7, y_start + 2.9,
                         1.4, 0.6, "Copyright?", RGBColor(241, 196, 15))

    # === MIDDLE: ROUTING DECISION ===

    # NO - AI Core Path (Left branch)
    add_arrow_left(slide, x_left + 0.7, y_start +
                   3.2, x_left - 0.5, y_start + 3.2)
    add_text_label(slide, x_left - 0.5, y_start +
                   3.0, "NO", RGBColor(46, 204, 113))
    add_flow_box(slide, x_left - 1.2, y_start + 3.5, 1.6, 0.5, "AI Core Path",
                 "Public domain\n3072→768 dim", RGBColor(46, 204, 113))

    # YES - Local AI Path (Right branch)
    add_arrow_right(slide, x_left + 2.1, y_start +
                    3.2, x_left + 3.9, y_start + 3.2)
    add_text_label(slide, x_left + 3.0, y_start +
                   3.0, "YES", RGBColor(231, 76, 60))
    add_flow_box(slide, x_left + 3.9, y_start + 3.5, 1.6, 0.5, "Local AI Agent",
                 "Ollama on-premise\n768 dim", RGBColor(231, 76, 60))

    # === CENTER: STORAGE LAYER ===
    x_center = 4.0
    y_storage = y_start + 4.3

    # Arrows converging to storage
    add_arrow_down(slide, x_left - 0.4, y_start + 4.0, length=0.3)
    add_arrow_down(slide, x_left + 4.7, y_start + 4.0, length=0.3)

    add_section_label(slide, x_center, y_storage,
                      "💾 VECTOR STORAGE", RGBColor(52, 73, 94))

    # Storage boxes
    add_storage_box(slide, x_center - 0.5, y_storage + 0.4, 1.8, 0.4,
                    "AI Core Vectors", "768-dim", RGBColor(41, 128, 185))
    add_storage_box(slide, x_center + 1.4, y_storage + 0.4, 1.8, 0.4,
                    "Ollama Vectors", "768-dim", RGBColor(41, 128, 185))
    add_storage_box(slide, x_center + 3.3, y_storage + 0.4, 1.8, 0.4,
                    "HANA BLOB", "Documents", RGBColor(52, 73, 94))

    # === RIGHT SIDE: QUERY FLOW ===
    x_right = 8.5
    y_query = 1.0

    add_section_label(slide, x_right, y_query,
                      "🔍 QUERY RETRIEVAL", RGBColor(142, 68, 173))

    # Query flow boxes
    add_flow_box(slide, x_right, y_query + 0.4, 2.8, 0.4,
                 "1. User Query", "Chat interface", RGBColor(52, 152, 219))
    add_arrow_down(slide, x_right + 1.4, y_query + 0.8)

    add_flow_box(slide, x_right, y_query + 1.0, 2.8, 0.4,
                 "2. Query Parser", "Content filtering", RGBColor(46, 204, 113))
    add_arrow_down(slide, x_right + 1.4, y_query + 1.4)

    add_flow_box(slide, x_right, y_query + 1.6, 2.8, 0.4,
                 "3. Embedding Gen", "Query → Vector", RGBColor(155, 89, 182))
    add_arrow_down(slide, x_right + 1.4, y_query + 2.0)

    add_flow_box(slide, x_right, y_query + 2.2, 2.8, 0.5, "4. Multi-Search",
                 "AI Core + Ollama tables", RGBColor(230, 126, 34))
    add_arrow_down(slide, x_right + 1.4, y_query + 2.7)

    add_flow_box(slide, x_right, y_query + 2.9, 2.8, 0.4,
                 "5. Rank Results", "Cosine similarity", RGBColor(231, 76, 60))
    add_arrow_down(slide, x_right + 1.4, y_query + 3.3)

    add_flow_box(slide, x_right, y_query + 3.5, 2.8, 0.4,
                 "6. LLM Process", "GenAI Hub", RGBColor(241, 196, 15))
    add_arrow_down(slide, x_right + 1.4, y_query + 3.9)

    add_flow_box(slide, x_right, y_query + 4.1, 2.8, 0.4,
                 "7. Response", "HTML + SSE", RGBColor(26, 188, 156))

    # === A2A PROTOCOL BOX ===
    add_protocol_box(slide, 11.8, 1.0, 1.3, 3.5, "A2A Protocol",
                     ["Registry", "Discovery", "Routing", "Progress", "Fallback"],
                     RGBColor(142, 68, 173))

    # === BOTTOM: KEY COMPONENTS ===
    add_key_components(slide, 0.3, 6.7, 12.7, 0.6)

    # Save
    prs.save('Agent_Communication_Flow_Single_Slide.pptx')
    print("✅ Single-slide presentation created: Agent_Communication_Flow_Single_Slide.pptx")


def add_section_label(slide, x, y, text, color):
    """Add section header label"""
    box = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(2.8), Inches(0.3))
    frame = box.text_frame
    frame.text = text
    para = frame.paragraphs[0]
    para.font.size = Pt(14)
    para.font.bold = True
    para.font.color.rgb = color
    para.alignment = PP_ALIGN.CENTER


def add_flow_box(slide, x, y, width, height, title, desc, color):
    """Add a flow process box"""
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                   Inches(x), Inches(y), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = RGBColor(255, 255, 255)
    shape.line.width = Pt(2)

    frame = shape.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE

    # Title
    p1 = frame.paragraphs[0]
    p1.text = title
    p1.font.size = Pt(11)
    p1.font.bold = True
    p1.font.color.rgb = RGBColor(255, 255, 255)
    p1.alignment = PP_ALIGN.CENTER

    # Description
    p2 = frame.add_paragraph()
    p2.text = desc
    p2.font.size = Pt(9)
    p2.font.color.rgb = RGBColor(255, 255, 255)
    p2.alignment = PP_ALIGN.CENTER


def add_decision_diamond(slide, x, y, width, height, text, color):
    """Add decision diamond"""
    shape = slide.shapes.add_shape(MSO_SHAPE.DIAMOND,
                                   Inches(x), Inches(y), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = RGBColor(255, 255, 255)
    shape.line.width = Pt(2)

    frame = shape.text_frame
    frame.text = text
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE

    para = frame.paragraphs[0]
    para.font.size = Pt(11)
    para.font.bold = True
    para.font.color.rgb = RGBColor(255, 255, 255)
    para.alignment = PP_ALIGN.CENTER


def add_storage_box(slide, x, y, width, height, title, subtitle, color):
    """Add storage box"""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                                   Inches(x), Inches(y), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = RGBColor(255, 255, 255)
    shape.line.width = Pt(1)

    frame = shape.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE

    p1 = frame.paragraphs[0]
    p1.text = title
    p1.font.size = Pt(10)
    p1.font.bold = True
    p1.font.color.rgb = RGBColor(255, 255, 255)
    p1.alignment = PP_ALIGN.CENTER

    p2 = frame.add_paragraph()
    p2.text = subtitle
    p2.font.size = Pt(8)
    p2.font.color.rgb = RGBColor(255, 255, 255)
    p2.alignment = PP_ALIGN.CENTER


def add_protocol_box(slide, x, y, width, height, title, items, color):
    """Add A2A protocol info box"""
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                   Inches(x), Inches(y), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.color.rgb = RGBColor(255, 255, 255)
    shape.line.width = Pt(2)

    frame = shape.text_frame
    frame.word_wrap = True

    p = frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(11)
    p.font.bold = True
    p.font.color.rgb = RGBColor(255, 255, 255)
    p.alignment = PP_ALIGN.CENTER

    for item in items:
        p = frame.add_paragraph()
        p.text = f"• {item}"
        p.font.size = Pt(8)
        p.font.color.rgb = RGBColor(255, 255, 255)
        p.alignment = PP_ALIGN.LEFT
        p.level = 0


def add_arrow_down(slide, x, y, length=0.2):
    """Add downward arrow"""
    connector = slide.shapes.add_connector(1, Inches(x), Inches(y),
                                           Inches(x), Inches(y + length))
    connector.line.color.rgb = RGBColor(100, 100, 100)
    connector.line.width = Pt(2)


def add_arrow_right(slide, x1, y1, x2, y2):
    """Add horizontal arrow"""
    connector = slide.shapes.add_connector(1, Inches(x1), Inches(y1),
                                           Inches(x2), Inches(y2))
    connector.line.color.rgb = RGBColor(100, 100, 100)
    connector.line.width = Pt(2)


def add_arrow_left(slide, x1, y1, x2, y2):
    """Add horizontal arrow left"""
    connector = slide.shapes.add_connector(1, Inches(x1), Inches(y1),
                                           Inches(x2), Inches(y2))
    connector.line.color.rgb = RGBColor(100, 100, 100)
    connector.line.width = Pt(2)


def add_text_label(slide, x, y, text, color):
    """Add text label"""
    box = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(0.5), Inches(0.2))
    frame = box.text_frame
    frame.text = text
    para = frame.paragraphs[0]
    para.font.size = Pt(9)
    para.font.bold = True
    para.font.color.rgb = color


def add_key_components(slide, x, y, width, height):
    """Add key components legend at bottom"""
    box = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True

    text = "🔑 KEY: Document flow → GateKeeper validates copyright → Routes to AI Core (public) OR Local AI (copyrighted) → " + \
           "Stores embeddings → Query retrieval searches both stores → LLM generates response | A2A Protocol coordinates all agents"

    frame.text = text
    para = frame.paragraphs[0]
    para.font.size = Pt(10)
    para.font.color.rgb = RGBColor(60, 60, 60)
    para.alignment = PP_ALIGN.CENTER


if __name__ == "__main__":
    create_presentation()
