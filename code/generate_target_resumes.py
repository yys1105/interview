from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


OUT_DIR = Path("resumes/targeted")
OUT_DIR.mkdir(exist_ok=True)

FONT = "Microsoft YaHei"
ACCENT = RGBColor(31, 77, 120)
MUTED = RGBColor(85, 85, 85)


def set_run_font(run, size=None, bold=False, color=None):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    if size:
        run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color


def set_para(paragraph, before=0, after=2, line=1.05):
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def no_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = OxmlElement(f"w:{edge}")
        tag.set(qn("w:val"), "nil")
        borders.append(tag)
    tbl_pr.append(borders)


def add_text(paragraph, text, size=8.6, bold=False, color=None):
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)
    return run


def add_section_title(doc, text):
    p = doc.add_paragraph()
    set_para(p, before=4, after=2, line=1.0)
    add_text(p, text, size=10.6, bold=True, color=ACCENT)
    p.style = doc.styles["Heading 2"]


def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(0.42 + level * 0.35)
    p.paragraph_format.first_line_indent = Cm(-0.18)
    set_para(p, after=1.2, line=1.03)
    add_text(p, text, size=7.75)


def add_role(doc, company, date, title, bullets):
    p = doc.add_paragraph()
    set_para(p, before=2, after=0, line=1.0)
    add_text(p, company, size=8.6, bold=True)
    add_text(p, f"  |  {date}", size=7.8, color=MUTED)
    p2 = doc.add_paragraph()
    set_para(p2, after=0.8, line=1.0)
    add_text(p2, title, size=7.8, color=MUTED)
    for b in bullets:
        add_bullet(doc, b)


def add_project(doc, name, meta, bullets):
    p = doc.add_paragraph()
    set_para(p, before=2, after=0, line=1.0)
    add_text(p, name, size=8.45, bold=True)
    add_text(p, f"  |  {meta}", size=7.5, color=MUTED)
    for b in bullets:
        add_bullet(doc, b)


def build_resume(city, salary, positioning, summary, filename):
    doc = Document()
    section = doc.sections[0]
    # A4 is a named override for China-market resume delivery.
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.0)
    section.bottom_margin = Cm(0.9)
    section.left_margin = Cm(1.05)
    section.right_margin = Cm(1.05)

    styles = doc.styles
    for style_name in ("Normal", "List Bullet", "Heading 2"):
        style = styles[style_name]
        style.font.name = FONT
        style._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        style.font.size = Pt(8.6)
    styles["Heading 2"].font.color.rgb = ACCENT
    styles["Heading 2"].font.bold = True

    header = doc.add_paragraph()
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para(header, after=1, line=1.0)
    add_text(header, "姚焱舒", size=18, bold=True, color=RGBColor(17, 34, 51))

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para(sub, after=2, line=1.0)
    add_text(sub, f"{positioning} | {city} | {salary}", size=9.4, bold=True, color=ACCENT)

    contact = doc.add_paragraph()
    contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para(contact, after=4, line=1.0)
    add_text(contact, "18306133926 | yanshu_yao_1993@163.com | 1993年 | 徐州工程学院 · 计算机科学与技术 · 本科", size=7.7, color=MUTED)

    table = doc.add_table(rows=1, cols=3)
    table.autofit = False
    widths = [Cm(6.1), Cm(6.1), Cm(6.1)]
    labels = [
        ("9年 Web / React 架构", "React 18、TypeScript、Redux Toolkit、RTK Query、Vue，大型后台 70+ 模块 0-1 交付"),
        ("AI 全栈落地", "FastAPI、Redis、MCP、OpenAI SDK、Agent 工具链，参与 AI 质检中台核心能力建设"),
        ("安全与工程质量", "API Key 生命周期、AES-256-GCM、HMAC、防时序攻击、iframe sandbox、Vitest/Jest"),
    ]
    for i, cell in enumerate(table.rows[0].cells):
        cell.width = widths[i]
        set_cell_shading(cell, "F3F6FA")
        p = cell.paragraphs[0]
        set_para(p, after=0.5, line=1.0)
        add_text(p, labels[i][0], size=7.9, bold=True, color=ACCENT)
        p2 = cell.add_paragraph()
        set_para(p2, after=0, line=1.0)
        add_text(p2, labels[i][1], size=6.8, color=RGBColor(45, 45, 45))
    no_table_borders(table)

    add_section_title(doc, "求职定位")
    p = doc.add_paragraph()
    set_para(p, after=1.5, line=1.05)
    add_text(p, summary, size=7.8)

    add_section_title(doc, "工作经历")
    add_role(
        doc,
        "上海万得信息技术股份有限公司",
        "2022.03 - 2026.05",
        "前台开发/Web | OSC-数据质量-技术部 | 苏州",
        [
            "主导 Woodpecker 质检管理系统从 0 到 1 建设，覆盖 SQL/Python 版权校验、投诉追踪、算法比对、权限管理、培训考核等 70+ 业务模块。",
            "设计动态 Store 注入、85 个 RTK Query API 自动扫描注册、权限驱动动态路由、KeepAlive 标签页和多层 API 拦截器链，支撑复杂后台长期迭代。",
            "参与 Wind.QC.AI.Service AI 质检中台建设，基于 FastAPI + Redis + MCP 落地 API Key 安全体系、声明式权限管控、MCP Server 动态加载与热重载、工具调用鉴权。",
            "独立设计 GenerativeUI 动态 UI 渲染方案，让 AI Agent 从返回文本结果升级为返回可交互界面，并落地 postMessage 白名单、字段白名单、组件白名单等隔离机制。",
        ],
    )
    add_role(
        doc,
        "科天智慧云（广州）科技信息有限公司",
        "2018.11 - 2022.03",
        "Web 前端开发 | 苏州",
        [
            "负责智能客服、CRM、知识库等企业级 SaaS 系统前端开发，使用 Vue 重构访客端并解决性能瓶颈，参与坐席端在线沟通、机器人接待、人工转接、质检等链路。",
            "基于 umi + React + Ant Design 搭建 CRM 后台，落地自定义字段、分配规则引擎、自研电话条集成；开发知识库系统并沉淀公共组件。",
        ],
    )
    add_role(
        doc,
        "苏州必答网络科技有限公司 / 爱蜂巢（苏州）",
        "2017.06 - 2018.11",
        "Web 前端开发 | 苏州",
        ["独立负责 App 与业务系统前端模块需求分析、页面开发、接口联调和上线交付，积累从 0 到 1 交付业务功能的完整经验。"],
    )

    add_section_title(doc, "核心项目")
    add_project(
        doc,
        "Wind.QC.AI.Service — 万得 AI 质检中台",
        "Python · FastAPI · MCP · Redis · httpx · AES-256-GCM · Pydantic",
        [
            "从零设计 API Key 生命周期管理：sk-qc.{KeyID}.{Secret} 格式、AES-256-GCM 加密、HMAC-SHA256 哈希、pepper 盐、hmac.compare_digest 防时序攻击。",
            "设计 @access_api 声明式权限体系，启动时自动扫描构建 PermissionRegistry，支持 AND/OR 权限组合与 Redis HIT/MISS 双缓存防穿透。",
            "参与 McpServerManager 动态 importlib 加载与热重载流程，实现数据库下载代码、卸载旧版、加载新版、工具调用鉴权等能力。",
        ],
    )
    add_project(
        doc,
        "GenerativeUI — Dynamic UI MCP Server",
        "React 18 · TypeScript · Vite · MCP · iframe sandbox · Vitest | 2,200 行 + 41 tests",
        [
            "定义 host_ready / tool_result / ui_action 三类消息通信协议，打通 Host、MCP 工具结果和 iframe Runtime 的通信闭环。",
            "基于 useReducer 设计 Runtime 生命周期状态机，覆盖 idle、waiting、rendering、error；实现 origin 白名单、字段白名单、组件白名单与异常兜底。",
        ],
    )
    add_project(
        doc,
        "Woodpecker（啄木鸟）质检管理系统",
        "React 18 · Redux Toolkit · RTK Query · Webpack 5 · ECharts · Jest | 636 commits · 223 PRs",
        [
            "主导万得内部 QC 前端管理系统建设，覆盖 70+ 模块；通过动态 Store 注入和权限驱动路由降低模块接入成本，支撑数据质量业务持续迭代。",
            "建设认证失效全局拦截、菜单层级自动解析、IndexedDB 开发环境请求监控与导出等工程能力，提升排查效率与系统稳定性。",
        ],
    )

    add_section_title(doc, "专业技能")
    skills = (
        "前端：React 18、TypeScript、Redux Toolkit、RTK Query、Vue、Ant Design、ElementUI、小程序 | "
        "后端：Python、FastAPI、Redis、Node.js、Pydantic、httpx、asyncio | "
        "AI：MCP 协议、AI Agent 工具链、OpenAI SDK、Prompt Engineering、SSE/异步轮询 | "
        "质量安全：AES-256-GCM、HMAC、JWT、Jest、Vitest、CI/CD、多环境构建"
    )
    p = doc.add_paragraph()
    set_para(p, after=0, line=1.05)
    add_text(p, skills, size=7.6)

    path = OUT_DIR / filename
    doc.save(path)
    return path


build_resume(
    city="苏州",
    salary="18-22K",
    positioning="AI 应用全栈开发工程师 / 高级 React 前端",
    summary=(
        "目标苏州 AI 应用全栈/高级前端架构岗位。9 年 Web 开发经验，近两年深入企业级 AI 应用落地，"
        "能够同时承担 React 复杂前端架构、FastAPI/Redis 后端服务、MCP/Agent 工具链接入和安全鉴权设计。"
        "优势在于把 AI 能力工程化到真实业务系统中，适合企业服务、金融科技、数据质量、智能制造等场景。"
    ),
    filename="姚焱舒-AI全栈开发-苏州18-22K.docx",
)

build_resume(
    city="上海",
    salary="25-30K",
    positioning="AI 平台 / Agent 全栈开发工程师",
    summary=(
        "目标上海 AI 平台、Agent 平台、AI 应用全栈岗位。具备 9 年 Web 工程经验和 AI 中台落地经验，"
        "熟悉 React/TypeScript 前端架构、Python FastAPI 异步服务、Redis 缓存、MCP Server 管理、工具调用鉴权、"
        "动态 UI Runtime 与多层安全隔离。适合承担 AI 应用平台从交互层、服务层到 Agent 工具链的核心开发。"
    ),
    filename="姚焱舒-AI全栈开发-上海25-30K.docx",
)

print("generated")


def pdf_para(text):
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )


def build_pdf(city, salary, positioning, summary, filename):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        HRFlowable,
        ListFlowable,
        ListItem,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    pdfmetrics.registerFont(TTFont("YaHei", r"C:\Windows\Fonts\msyh.ttc"))
    pdfmetrics.registerFont(TTFont("Hei", r"C:\Windows\Fonts\simhei.ttf"))
    pdfmetrics.registerFontFamily("YaHei", normal="YaHei", bold="Hei")

    path = OUT_DIR / filename
    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=1.15 * cm,
        rightMargin=1.15 * cm,
        topMargin=0.85 * cm,
        bottomMargin=0.85 * cm,
    )

    styles = getSampleStyleSheet()
    normal = ParagraphStyle(
        "NormalCN",
        parent=styles["Normal"],
        fontName="YaHei",
        fontSize=8.05,
        leading=10.2,
        textColor=colors.HexColor("#222222"),
        spaceAfter=2,
        wordWrap="CJK",
    )
    small = ParagraphStyle(
        "SmallCN",
        parent=normal,
        fontSize=7.4,
        leading=9.1,
        textColor=colors.HexColor("#555555"),
        spaceAfter=1,
        wordWrap="CJK",
    )
    title = ParagraphStyle(
        "TitleCN",
        parent=normal,
        fontName="Hei",
        fontSize=18,
        leading=20,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#102A43"),
        spaceAfter=2,
    )
    subtitle = ParagraphStyle(
        "SubtitleCN",
        parent=normal,
        fontName="Hei",
        fontSize=9.4,
        leading=11,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1F4D78"),
        spaceAfter=2,
    )
    contact_style = ParagraphStyle(
        "ContactCN",
        parent=small,
        alignment=TA_CENTER,
        fontSize=7.4,
        leading=9,
        spaceAfter=5,
    )
    h2 = ParagraphStyle(
        "H2CN",
        parent=normal,
        fontName="Hei",
        fontSize=10.2,
        leading=12.2,
        textColor=colors.HexColor("#1F4D78"),
        spaceBefore=4,
        spaceAfter=2,
    )
    role = ParagraphStyle(
        "RoleCN",
        parent=normal,
        fontName="Hei",
        fontSize=8.6,
        leading=10.3,
        spaceBefore=2.5,
        spaceAfter=0,
        wordWrap="CJK",
    )
    project = ParagraphStyle(
        "ProjectCN",
        parent=role,
        fontSize=8.35,
        leading=10,
    )
    bullet_style = ParagraphStyle(
        "BulletCN",
        parent=normal,
        fontSize=7.65,
        leading=9.4,
        leftIndent=10,
        firstLineIndent=0,
        spaceAfter=1.2,
        wordWrap="CJK",
    )

    def section(name):
        return [
            Spacer(1, 3),
            Paragraph(name, h2),
            HRFlowable(width="100%", thickness=0.45, color=colors.HexColor("#D8DEE8"), spaceBefore=0, spaceAfter=2),
        ]

    def bullets(items):
        return ListFlowable(
            [ListItem(Paragraph(pdf_para(x), bullet_style), leftIndent=8) for x in items],
            bulletType="bullet",
            start="circle",
            leftIndent=8,
            bulletFontName="YaHei",
            bulletFontSize=5.5,
        )

    story = [
        Paragraph("姚焱舒", title),
        Paragraph(pdf_para(f"{positioning} | {city} | {salary}"), subtitle),
        Paragraph("18306133926 | yanshu_yao_1993@163.com | 1993年 | 徐州工程学院 · 计算机科学与技术 · 本科", contact_style),
    ]

    cards = [
        ["9年 Web / React 架构", "React 18、TypeScript、Redux Toolkit、RTK Query、Vue，大型后台 70+ 模块 0-1 交付"],
        ["AI 全栈落地", "FastAPI、Redis、MCP、OpenAI SDK、Agent 工具链，参与 AI 质检中台核心能力建设"],
        ["安全与工程质量", "API Key 生命周期、AES-256-GCM、HMAC、防时序攻击、iframe sandbox、Vitest/Jest"],
    ]
    card_table = Table(
        [[Paragraph(f"<b>{pdf_para(a)}</b><br/><font size='6.8'>{pdf_para(b)}</font>", small) for a, b in cards]],
        colWidths=[6.15 * cm, 6.15 * cm, 6.15 * cm],
    )
    card_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3F6FA")),
                ("BOX", (0, 0), (-1, -1), 0.25, colors.HexColor("#D8DEE8")),
                ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.extend([card_table])

    story.extend(section("求职定位"))
    story.append(Paragraph(pdf_para(summary), normal))

    story.extend(section("工作经历"))
    experiences = [
        (
            "上海万得信息技术股份有限公司",
            "2022.03 - 2026.05",
            "前台开发/Web | OSC-数据质量-技术部 | 苏州",
            [
                "主导 Woodpecker 质检管理系统从 0 到 1 建设，覆盖 SQL/Python 版权校验、投诉追踪、算法比对、权限管理、培训考核等 70+ 业务模块。",
                "设计动态 Store 注入、85 个 RTK Query API 自动扫描注册、权限驱动动态路由、KeepAlive 标签页和多层 API 拦截器链，支撑复杂后台长期迭代。",
                "参与 Wind.QC.AI.Service AI 质检中台建设，基于 FastAPI + Redis + MCP 落地 API Key 安全体系、声明式权限管控、MCP Server 动态加载与热重载、工具调用鉴权。",
                "独立设计 GenerativeUI 动态 UI 渲染方案，让 AI Agent 从返回文本结果升级为返回可交互界面，并落地 postMessage 白名单、字段白名单、组件白名单等隔离机制。",
            ],
        ),
        (
            "科天智慧云（广州）科技信息有限公司",
            "2018.11 - 2022.03",
            "Web 前端开发 | 苏州",
            [
                "负责智能客服、CRM、知识库等企业级 SaaS 系统前端开发，使用 Vue 重构访客端并解决性能瓶颈，参与坐席端在线沟通、机器人接待、人工转接、质检等链路。",
                "基于 umi + React + Ant Design 搭建 CRM 后台，落地自定义字段、分配规则引擎、自研电话条集成；开发知识库系统并沉淀公共组件。",
            ],
        ),
        (
            "苏州必答网络科技有限公司 / 爱蜂巢（苏州）",
            "2017.06 - 2018.11",
            "Web 前端开发 | 苏州",
            ["独立负责 App 与业务系统前端模块需求分析、页面开发、接口联调和上线交付，积累从 0 到 1 交付业务功能的完整经验。"],
        ),
    ]
    for company, date, job, items in experiences:
        story.append(Paragraph(pdf_para(f"{company}  |  {date}"), role))
        story.append(Paragraph(pdf_para(job), small))
        story.append(bullets(items))

    story.extend(section("核心项目"))
    projects = [
        (
            "Wind.QC.AI.Service — 万得 AI 质检中台",
            "Python · FastAPI · MCP · Redis · httpx · AES-256-GCM · Pydantic",
            [
                "从零设计 API Key 生命周期管理：sk-qc.{KeyID}.{Secret} 格式、AES-256-GCM 加密、HMAC-SHA256 哈希、pepper 盐、hmac.compare_digest 防时序攻击。",
                "设计 @access_api 声明式权限体系，启动时自动扫描构建 PermissionRegistry，支持 AND/OR 权限组合与 Redis HIT/MISS 双缓存防穿透。",
                "参与 McpServerManager 动态 importlib 加载与热重载流程，实现数据库下载代码、卸载旧版、加载新版、工具调用鉴权等能力。",
            ],
        ),
        (
            "GenerativeUI — Dynamic UI MCP Server",
            "React 18 · TypeScript · Vite · MCP · iframe sandbox · Vitest | 2,200 行 + 41 tests",
            [
                "定义 host_ready / tool_result / ui_action 三类消息通信协议，打通 Host、MCP 工具结果和 iframe Runtime 的通信闭环。",
                "基于 useReducer 设计 Runtime 生命周期状态机，覆盖 idle、waiting、rendering、error；实现 origin 白名单、字段白名单、组件白名单与异常兜底。",
            ],
        ),
        (
            "Woodpecker（啄木鸟）质检管理系统",
            "React 18 · Redux Toolkit · RTK Query · Webpack 5 · ECharts · Jest | 636 commits · 223 PRs",
            [
                "主导万得内部 QC 前端管理系统建设，覆盖 70+ 模块；通过动态 Store 注入和权限驱动路由降低模块接入成本，支撑数据质量业务持续迭代。",
                "建设认证失效全局拦截、菜单层级自动解析、IndexedDB 开发环境请求监控与导出等工程能力，提升排查效率与系统稳定性。",
            ],
        ),
    ]
    for name, meta, items in projects:
        story.append(Paragraph(pdf_para(name), project))
        story.append(Paragraph(pdf_para(meta), small))
        story.append(bullets(items))

    story.extend(section("专业技能"))
    story.append(
        Paragraph(
            pdf_para(
                "前端：React 18、TypeScript、Redux Toolkit、RTK Query、Vue、Ant Design、ElementUI、小程序 | "
                "后端：Python、FastAPI、Redis、Node.js、Pydantic、httpx、asyncio | "
                "AI：MCP 协议、AI Agent 工具链、OpenAI SDK、Prompt Engineering、SSE/异步轮询 | "
                "质量安全：AES-256-GCM、HMAC、JWT、Jest、Vitest、CI/CD、多环境构建"
            ),
            normal,
        )
    )

    def footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("YaHei", 7)
        canvas.setFillColor(colors.HexColor("#777777"))
        canvas.drawRightString(A4[0] - 1.15 * cm, 0.45 * cm, f"{city}定向版 · 第 {doc_obj.page} 页")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return path


build_pdf(
    city="苏州",
    salary="18-22K",
    positioning="AI 应用全栈开发工程师 / 高级 React 前端",
    summary=(
        "目标苏州 AI 应用全栈/高级前端架构岗位。9 年 Web 开发经验，近两年深入企业级 AI 应用落地，"
        "能够同时承担 React 复杂前端架构、FastAPI/Redis 后端服务、MCP/Agent 工具链接入和安全鉴权设计。"
        "优势在于把 AI 能力工程化到真实业务系统中，适合企业服务、金融科技、数据质量、智能制造等场景。"
    ),
    filename="姚焱舒-AI全栈开发-苏州18-22K.pdf",
)

build_pdf(
    city="上海",
    salary="25-30K",
    positioning="AI 平台 / Agent 全栈开发工程师",
    summary=(
        "目标上海 AI 平台、Agent 平台、AI 应用全栈岗位。具备 9 年 Web 工程经验和 AI 中台落地经验，"
        "熟悉 React/TypeScript 前端架构、Python FastAPI 异步服务、Redis 缓存、MCP Server 管理、工具调用鉴权、"
        "动态 UI Runtime 与多层安全隔离。适合承担 AI 应用平台从交互层、服务层到 Agent 工具链的核心开发。"
    ),
    filename="姚焱舒-AI全栈开发-上海25-30K.pdf",
)

print("pdf generated")
