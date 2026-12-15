"""
generate_pdf.py - Generates a comprehensive, professional PDF manual for fasttg.
"""
import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Group, Polygon

PDF_FILE = "Telegram_Bot_Fast_Development_Guide.pdf"


def draw_header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#718096"))
    
    # Header (pages after 1)
    if doc.page > 1:
        canvas.drawString(54, 750, "fasttg - High-Speed Telegram Bot Framework")
        canvas.setStrokeColor(colors.HexColor("#E2E8F0"))
        canvas.setLineWidth(0.5)
        canvas.line(54, 742, 558, 742)
        
    # Footer
    page_text = f"Page {doc.page}"
    canvas.drawRightString(558, 35, page_text)
    canvas.drawString(54, 35, "Confidential & Practical Developer Guide")
    canvas.setStrokeColor(colors.HexColor("#E2E8F0"))
    canvas.setLineWidth(0.5)
    canvas.line(54, 48, 558, 48)
    canvas.restoreState()


def create_role_diagram():
    """Generates a clean vector diagram for Role Authorization Flowchart."""
    d = Drawing(504, 130)
    
    # Background
    d.add(Rect(0, 0, 504, 130, fillColor=colors.HexColor("#F8FAFC"), strokeColor=colors.HexColor("#E2E8F0"), rx=8, ry=8))
    
    # Node: Incoming User
    d.add(Rect(20, 45, 90, 40, fillColor=colors.HexColor("#3182CE"), strokeColor=None, rx=6, ry=6))
    d.add(String(65, 68, "Telegram User", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white, textAnchor="middle"))
    d.add(String(65, 54, "Sends /start", fontName="Helvetica", fontSize=8, fillColor=colors.HexColor("#EBF8FF"), textAnchor="middle"))
    
    # Arrow 1
    d.add(Line(110, 65, 140, 65, strokeColor=colors.HexColor("#4A5568"), strokeWidth=1.5))
    
    # Decision Diamond / Check Role
    d.add(Rect(140, 45, 95, 40, fillColor=colors.HexColor("#4A5568"), strokeColor=None, rx=6, ry=6))
    d.add(String(187, 68, "bot.role(id)", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white, textAnchor="middle"))
    d.add(String(187, 54, "Permission Check", fontName="Helvetica", fontSize=8, fillColor=colors.HexColor("#E2E8F0"), textAnchor="middle"))
    
    # Branch 1 -> Admin (Top)
    d.add(Line(235, 75, 275, 100, strokeColor=colors.HexColor("#DD6B20"), strokeWidth=1.5))
    d.add(Rect(275, 82, 100, 34, fillColor=colors.HexColor("#ED8936"), strokeColor=None, rx=5, ry=5))
    d.add(String(325, 101, "ADMIN ROLE", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.white, textAnchor="middle"))
    d.add(String(325, 90, "Full Panel & Approvals", fontName="Helvetica", fontSize=7.5, fillColor=colors.white, textAnchor="middle"))
    
    # Branch 2 -> Authorized Member (Middle)
    d.add(Line(235, 65, 275, 65, strokeColor=colors.HexColor("#38A169"), strokeWidth=1.5))
    d.add(Rect(275, 48, 100, 34, fillColor=colors.HexColor("#38A169"), strokeColor=None, rx=5, ry=5))
    d.add(String(325, 67, "AUTHORIZED USER", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.white, textAnchor="middle"))
    d.add(String(325, 56, "Protected Content / Bots", fontName="Helvetica", fontSize=7.5, fillColor=colors.white, textAnchor="middle"))

    # Branch 3 -> Guest / Unauthorized (Bottom)
    d.add(Line(235, 55, 275, 30, strokeColor=colors.HexColor("#E53E3E"), strokeWidth=1.5))
    d.add(Rect(275, 14, 100, 34, fillColor=colors.HexColor("#E53E3E"), strokeColor=None, rx=5, ry=5))
    d.add(String(325, 33, "UNAUTHORIZED", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.white, textAnchor="middle"))
    d.add(String(325, 22, "Request Approval Btn", fontName="Helvetica", fontSize=7.5, fillColor=colors.white, textAnchor="middle"))

    # Admin approval connector
    d.add(Line(375, 31, 400, 31, strokeColor=colors.HexColor("#718096"), strokeWidth=1.2))
    d.add(Rect(400, 20, 95, 55, fillColor=colors.HexColor("#2D3748"), strokeColor=None, rx=5, ry=5))
    d.add(String(447, 58, "Admin Approval", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.HexColor("#F6E05E"), textAnchor="middle"))
    d.add(String(447, 46, "bot.alert_admin()", fontName="Helvetica-Oblique", fontSize=7.5, fillColor=colors.white, textAnchor="middle"))
    d.add(String(447, 32, "bot.add_auth(id)", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor("#68D391"), textAnchor="middle"))

    return d


def create_flow_diagram():
    """Generates a vector diagram for Conversation Flow."""
    d = Drawing(504, 80)
    d.add(Rect(0, 0, 504, 80, fillColor=colors.HexColor("#F8FAFC"), strokeColor=colors.HexColor("#E2E8F0"), rx=8, ry=8))

    steps = [
        ("1. bot.ask(msg, steps)", "Trigger Prompt", "#2B6CB0"),
        ("2. step_1(msg, ctx)", "Save to ctx['name']", "#2C7A7B"),
        ("3. step_2(msg, ctx)", "Save to ctx['age']", "#2F855A"),
        ("4. Summary & DB", "Complete flow", "#4A5568")
    ]
    
    x = 15
    for i, (title, sub, color) in enumerate(steps):
        d.add(Rect(x, 18, 102, 44, fillColor=colors.HexColor(color), strokeColor=None, rx=5, ry=5))
        d.add(String(x + 51, 44, title, fontName="Helvetica-Bold", fontSize=7.5, fillColor=colors.white, textAnchor="middle"))
        d.add(String(x + 51, 30, sub, fontName="Helvetica", fontSize=7, fillColor=colors.HexColor("#EDF2F7"), textAnchor="middle"))
        if i < len(steps) - 1:
            d.add(Line(x + 102, 40, x + 120, 40, strokeColor=colors.HexColor("#4A5568"), strokeWidth=1.5))
        x += 123

    return d


def build_pdf():
    doc = SimpleDocTemplate(
        PDF_FILE,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor("#1A365D"),
        spaceAfter=6
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#4A5568"),
        spaceAfter=15
    )
    
    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        textColor=colors.HexColor("#2B6CB0"),
        spaceBefore=14,
        spaceAfter=8
    )

    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor("#2D3748"),
        spaceBefore=10,
        spaceAfter=4
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#2D3748"),
        spaceAfter=6
    )

    code_style = ParagraphStyle(
        'Code',
        parent=styles['Code'],
        fontName='Courier',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#C53030"),
        backColor=colors.HexColor("#EDF2F7"),
        borderColor=colors.HexColor("#CBD5E0"),
        borderWidth=0.5,
        borderPadding=6,
        spaceBefore=4,
        spaceAfter=8
    )

    story = []

    # Title & Badge
    story.append(Paragraph("fasttg Development Manual", title_style))
    story.append(Paragraph("The Comprehensive Guide to Building High-Performance Telegram Bots with Roles, Protected Content & Fast UI", subtitle_style))
    story.append(Spacer(1, 10))

    # Introduction Box
    intro_text = (
        "<b>Executive Summary:</b> Developing Telegram bots in standard Python typically requires "
        "verbose boilerplate code for markup objects, deep callbacks, role validation, and state trees. "
        "The <b>fasttg</b> module collapses hours of repetitive development into clean 1-line functions. "
        "This manual covers architecture, user access tiers, content protection, channel routing, and step-by-step conversations."
    )
    intro_table = Table([[Paragraph(intro_text, body_style)]], colWidths=[504])
    intro_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#EBF8FF")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#BEE3F8")),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 12),
        ('RIGHTPADDING', (0,0), (-1,-1), 12),
    ]))
    story.append(intro_table)
    story.append(Spacer(1, 12))

    # SECTION 1: Architecture & User Roles
    story.append(Paragraph("1. User Role Management & Security Architecture", h1_style))
    story.append(Paragraph(
        "Bots often require strict access boundaries. <b>fasttg</b> provides 3 distinct user tiers out of the box with zero database configuration:",
        body_style
    ))

    roles_data = [
        [Paragraph("<b>Role Tier</b>", body_style), Paragraph("<b>Decorator / Check</b>", body_style), Paragraph("<b>Privileges & Description</b>", body_style)],
        [
            Paragraph("<b>Admin</b>", body_style),
            Paragraph("<code>@bot.admin()</code><br/><code>bot.is_admin(uid)</code>", body_style),
            Paragraph("Full control: user approvals, broadcasts, channel copy, sensitive tools.", body_style)
        ],
        [
            Paragraph("<b>Authorized</b>", body_style),
            Paragraph("<code>@bot.auth()</code><br/><code>bot.is_auth(uid)</code>", body_style),
            Paragraph("Whitelisted members allowed to access normal bot features & protected content.", body_style)
        ],
        [
            Paragraph("<b>Guest / Unauth</b>", body_style),
            Paragraph("<code>@bot.guest()</code><br/><code>bot.role(uid) == 'guest'</code>", body_style),
            Paragraph("Unregistered users. Can trigger an access request to admins with 1 click.", body_style)
        ],
    ]
    roles_table = Table(roles_data, colWidths=[90, 150, 264])
    roles_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2B6CB0")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(roles_table)
    story.append(Spacer(1, 12))

    # Role Flowchart
    story.append(Paragraph("User Role Authentication Flowchart:", h2_style))
    story.append(create_role_diagram())
    story.append(Spacer(1, 14))

    # SECTION 2: Keyboards & Smart Routing
    story.append(Paragraph("2. Rapid Keyboards: Inline (`ikb`) & Menu (`menu`)", h1_style))
    story.append(Paragraph(
        "Traditional Telegram code requires instantiating rows, buttons, and markup wrappers. "
        "With <b>fasttg</b>, you pass nested lists. URLs are automatically detected as redirect buttons, "
        "while normal strings are treated as callback triggers.",
        body_style
    ))

    code_kb = (
        "# 1-Line Inline Keyboard (Auto URL redirect vs Callback)\n"
        "kb = ikb([\n"
        "    [(\"👍 Like\", \"like_cb\"), (\"👎 Dislike\", \"dislike_cb\")],\n"
        "    [(\"Google 🌐\", \"https://google.com\"), (\"Our Channel 📢\", \"https://t.me/channel\")]\n"
        "])\n\n"
        "# 1-Line Reply Keyboard (Regular Bottom Menu)\n"
        "my_menu = menu([\n"
        "    [\"Profile 👤\", \"Settings ⚙️\"],\n"
        "    [(\"Share Phone 📱\", \"contact\"), (\"Share Location 📍\", \"location\")]\n"
        "])"
    )
    story.append(Paragraph(code_kb.replace("\n", "<br/>").replace(" ", "&nbsp;"), code_style))

    story.append(PageBreak())

    # SECTION 3: Protected Content & Channel Routing
    story.append(Paragraph("3. Content Protection & Channel Routing", h1_style))
    story.append(Paragraph(
        "Telegram API features like screenshot-prevention, content copy blocking, and cross-channel message forwarding "
        "are pre-packaged into single helper calls.",
        body_style
    ))

    sec_data = [
        [Paragraph("<b>Function</b>", body_style), Paragraph("<b>Signature & Usage</b>", body_style), Paragraph("<b>Protection Behavior</b>", body_style)],
        [
            Paragraph("<b>send_safe</b><br/>(protect)", body_style),
            Paragraph("<code>bot.send_safe(chat_id, text, photo, ...)</code>", body_style),
            Paragraph("Sets <code>protect_content=True</code>. Blocks screenshots, text copying, forward, and saving.", body_style)
        ],
        [
            Paragraph("<b>copy_post</b>", body_style),
            Paragraph("<code>bot.copy_post(from_ch, to_ch, msg_id)</code>", body_style),
            Paragraph("Transfers message without 'Forwarded from' header. Appears native on target channel.", body_style)
        ],
        [
            Paragraph("<b>forward_post</b>", body_style),
            Paragraph("<code>bot.forward_post(from_ch, to_ch, msg_id)</code>", body_style),
            Paragraph("Standard forward retaining original source attribution header.", body_style)
        ],
        [
            Paragraph("<b>send_temp</b>", body_style),
            Paragraph("<code>bot.send_temp(chat_id, text, sec=5)</code>", body_style),
            Paragraph("Self-destructing message. Runs non-blocking background thread to delete message.", body_style)
        ]
    ]
    sec_table = Table(sec_data, colWidths=[90, 180, 234])
    sec_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2B6CB0")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(sec_table)
    story.append(Spacer(1, 14))

    # SECTION 4: Multi-Step Conversations
    story.append(Paragraph("4. Step-by-Step Conversation Flow (Wizards)", h1_style))
    story.append(Paragraph(
        "Multi-step questionnaires (e.g. registration, surveys, ordering) are handled cleanly using "
        "<code>bot.ask(sent_msg, [step1, step2, ...])</code> with a shared context dictionary <code>ctx</code>.",
        body_style
    ))
    story.append(create_flow_diagram())
    story.append(Spacer(1, 10))

    code_flow = (
        "def get_name(msg, ctx):\n"
        "    ctx['name'] = msg.text\n"
        "    bot.send_message(msg.chat.id, f\"Great {ctx['name']}! What is your email?\")\n\n"
        "def get_email(msg, ctx):\n"
        "    ctx['email'] = msg.text\n"
        "    bot.send_message(msg.chat.id, f\"Profile saved: {ctx['name']} ({ctx['email']})\")\n\n"
        "@bot.cmd(\"register\")\n"
        "def on_reg(msg):\n"
        "    sent = bot.send_message(msg.chat.id, \"What is your full name? (/cancel to stop)\")\n"
        "    bot.ask(sent, [get_name, get_email])"
    )
    story.append(Paragraph(code_flow.replace("\n", "<br/>").replace(" ", "&nbsp;"), code_style))
    story.append(Spacer(1, 12))

    # SECTION 5: Production Checklist & Complete Template
    story.append(Paragraph("5. Complete Production Code Template", h1_style))
    code_full = (
        "from fasttg import FastBot, ikb, menu\n\n"
        "bot = FastBot(token=\"YOUR_BOT_TOKEN\", admin_ids=[123456789])\n\n"
        "# 1. Role-Aware Start Command\n"
        "@bot.cmd(\"start\", doc=\"Start bot\")\n"
        "def on_start(msg):\n"
        "    if bot.is_admin(msg.from_user.id):\n"
        "        bot.send_message(msg.chat.id, \"👑 Boss Panel\", reply_markup=menu([[\"Admin Stats\"]]))\n"
        "    elif bot.is_auth(msg.from_user.id):\n"
        "        bot.send_message(msg.chat.id, \"✅ Member Area\", reply_markup=menu([[\"Protected Content\"]]))\n"
        "    else:\n"
        "        # Unauthorized guest prompt\n"
        "        req_btn = ikb([[(\"Request Access 🙋\", f\"req:{msg.from_user.id}\")]])\n"
        "        bot.send_message(msg.chat.id, \"🔒 You need approval to enter:\", reply_markup=req_btn)\n\n"
        "# 2. Admin Approval Handler\n"
        "@bot.click(\"req:\")\n"
        "def on_req(call):\n"
        "    uid = call.data.split(\":\")[1]\n"
        "    bot.alert_admin(f\"New user request from ID {uid}\", menu=ikb([[(\"Approve\", f\"ok:{uid}\")]]))\n"
        "    bot.answer_callback_query(call.id, \"Request sent to admin!\")\n\n"
        "@bot.click(\"ok:\")\n"
        "@bot.admin()\n"
        "def on_ok(call):\n"
        "    uid = int(call.data.split(\":\")[1])\n"
        "    bot.add_auth(uid) # Automatically saves to auth_users.json!\n"
        "    bot.send_message(uid, \"🎉 You have been approved by Admin!\")\n\n"
        "if __name__ == '__main__':\n"
        "    bot.sync_menu() # Pushes commands to Telegram menu bar\n"
        "    bot.infinity_polling()"
    )
    story.append(Paragraph(code_full.replace("\n", "<br/>").replace(" ", "&nbsp;"), code_style))

    # Build PDF
    doc.build(story, onFirstPage=draw_header_footer, onLaterPages=draw_header_footer)
    print(f"Generated {PDF_FILE} successfully!")


if __name__ == "__main__":
    build_pdf()
