from pathlib import Path
import subprocess

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "resumes" / "ats"
OUT.mkdir(parents=True, exist_ok=True)
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


COMMON_EXPERIENCE = [
    {
        "company": "上海万得信息技术股份有限公司",
        "title": "前台开发/Web, OSC-数据质量-技术部",
        "location": "苏州",
        "date": "2022.03 - 2026.05",
        "bullets": [
            "主导 Woodpecker 质检管理系统从 2022.03 持续建设与迭代，覆盖 SQL/Python 版权校验、投诉追踪、算法比对、权限管理、培训考核等 70+ 业务模块。",
            "设计动态 Store 自动注册、85 个 RTK Query API 扫描注入、权限驱动路由、KeepAlive 标签页、多层 API 拦截器与 CI/CD 多环境构建，支撑大型 React 后台长期演进。",
            "参与 Wind.QC.AI.Service AI 质检中台建设，基于 FastAPI、Redis、MCP 协议落地 API Key 安全体系、声明式权限管控、MCP Server 动态加载与热重载、工具调用鉴权。",
            "独立设计 GenerativeUI 动态 UI Runtime，基于 MCP + iframe sandbox 定义消息通信协议，让 AI Agent 从返回文本升级为返回可交互界面。",
        ],
    },
    {
        "company": "科天智慧云（广州）科技信息有限公司",
        "title": "Web 前端开发",
        "location": "苏州",
        "date": "2018.11 - 2022.03",
        "bullets": [
            "负责智能客服 IM、CRM、知识库等企业级 SaaS 系统前端开发，使用 Vue 重构访客端并解决性能瓶颈，参与坐席端在线沟通、机器人接待、人工转接、质检等业务链路。",
            "基于 umi、React、Ant Design 搭建 CRM 后台，落地自定义字段、分配规则引擎、自研电话条集成；开发知识库系统并沉淀公共组件。",
        ],
    },
    {
        "company": "爱蜂巢（苏州）/ 苏州必答网络",
        "title": "Web 前端开发",
        "location": "苏州",
        "date": "2017.06 - 2018.11",
        "bullets": [
            "独立负责 App 与业务系统前端模块需求分析、页面开发、接口联调和上线交付，积累从 0 到 1 交付业务功能的完整经验。",
        ],
    },
]


PROJECTS = {
    "wind": {
        "name": "Wind.QC.AI.Service - 万得 AI 质检中台",
        "date": "2025 - 2026",
        "stack": "Python 3, FastAPI, MCP, Redis, httpx, AES-256-GCM, Pydantic",
        "bullets": [
            "从零设计 API Key 生命周期管理，包含 sk-qc.{KeyID}.{Secret} 格式、AES-256-GCM 加密、HMAC-SHA256 哈希、pepper 盐、hmac.compare_digest 防时序攻击。",
            "设计 @access_api 声明式权限体系，启动时自动扫描构建 PermissionRegistry，支持 AND/OR 权限组合与 Redis HIT/MISS 双缓存防穿透。",
            "参与 McpServerManager 动态 importlib 加载与热重载流程，实现数据库下载代码、卸载旧版、加载新版、工具调用鉴权等能力。",
            "使用 Uvicorn、httpx 异步客户端、Redis 连接池、asyncio.create_task 实现异步任务与轮询处理链路。",
        ],
    },
    "generative": {
        "name": "GenerativeUI - Dynamic UI MCP Server",
        "date": "2026.05",
        "stack": "React 18, TypeScript, Vite, MCP, iframe sandbox, Vitest",
        "bullets": [
            "独立完成约 2,200 行代码与 41 个测试用例，定义 host_ready、tool_result、ui_action 三类消息通信协议。",
            "基于 useReducer 设计 Runtime 生命周期状态机，覆盖 idle、waiting、rendering、error 状态，保证状态流转可测试。",
            "设计三层安全隔离机制：postMessage origin 白名单、字段白名单、组件白名单渲染，并覆盖超时、坏 Schema、非法来源、组件崩溃等异常兜底。",
        ],
    },
    "woodpecker": {
        "name": "Woodpecker（啄木鸟）质检管理系统",
        "date": "2022.03 - 2026.05",
        "stack": "React 18, Redux Toolkit, RTK Query, Webpack 5, ECharts, Jest, CI/CD",
        "bullets": [
            "从 0 到 1 主导万得内部 QC 前端管理系统，覆盖 SQL/Python 版权校验、投诉追踪、算法比对、权限管理、培训考核等 70+ 模块。",
            "通过 require.context 自动扫描并注册 85 个 RTK Query API，减少手动注册成本；实现权限驱动动态路由和 KeepAlive 标签页保活。",
            "建设认证失效全局拦截、菜单层级自动解析、IndexedDB 开发环境请求监控与导出；累计参与 636 commits、223 PRs。",
            "在功能开发、Bug 定位、修复方案、测试补充、代码重构中使用 AI 辅助研发，人负责技术判断、边界确认和 Review。",
        ],
    },
    "workout": {
        "name": "workout-script - 工单自动化同步",
        "date": "",
        "stack": "Tampermonkey, Vite, Cron",
        "bullets": [
            "使用 Vite + vite-plugin-monkey 建设现代油猴开发流程，手写任务队列与 CronJob 双流程调度，支持 Gitea CI 构建、部署和用户自动更新。",
        ],
    },
}


RESUMES = [
    {
        "key": "suzhou",
        "filename": "姚焱舒-AI全栈开发-苏州18-22K-ATS解析版",
        "target": "AI应用全栈开发 / 高级React前端",
        "city": "苏州",
        "salary": "18-22K",
        "summary": [
            "9 年 Web 开发经验，主栈 React、TypeScript、Redux Toolkit、RTK Query，具备大型 React 后台从 0 到 1 架构和长期迭代经验。",
            "近两年深入 AI 应用工程化，参与 FastAPI + Redis + MCP AI 质检中台、MCP Server 动态加载、工具调用鉴权和 GenerativeUI 动态 UI Runtime。",
            "适合苏州 AI 应用全栈、高级前端、企业级业务系统架构、AI 工程化落地岗位。",
        ],
        "skills_order": [
            "React 18", "TypeScript", "Redux Toolkit", "RTK Query", "Vue", "FastAPI", "Redis", "MCP 协议", "AI Agent", "OpenAI SDK", "Jest", "Vitest", "CI/CD",
        ],
        "project_order": ["woodpecker", "wind", "generative", "workout"],
    },
    {
        "key": "shanghai",
        "filename": "姚焱舒-AI全栈开发-上海25-30K-ATS解析版",
        "target": "AI平台 / Agent全栈开发",
        "city": "上海",
        "salary": "25-30K",
        "summary": [
            "9 年 Web 工程经验，具备 React/TypeScript 前端架构与 Python FastAPI 后端服务经验，可交付端到端 AI 应用。",
            "AI 平台方向经验包括 FastAPI、Redis、MCP 协议、MCP Server 管理、Agent 工具调用鉴权、API Key 安全体系、动态 UI Runtime 和多层安全隔离。",
            "适合上海 AI 平台、Agent 平台、AI 应用全栈、企业级 AI 工具链开发岗位。",
        ],
        "skills_order": [
            "AI Agent", "MCP 协议", "FastAPI", "Python", "Redis", "OpenAI SDK", "React 18", "TypeScript", "Redux Toolkit", "RTK Query", "Pydantic", "httpx", "asyncio", "Jest", "Vitest",
        ],
        "project_order": ["wind", "generative", "woodpecker", "workout"],
    },
]


SKILLS = {
    "Frontend": "React 18, TypeScript, JavaScript, Redux Toolkit, RTK Query, Vue, Ant Design, ElementUI, Webpack 5, ECharts, 小程序",
    "Backend": "Python, FastAPI, Redis, Node.js, Pydantic, httpx, asyncio, Uvicorn",
    "AI": "MCP 协议, AI Agent 工具链, OpenAI SDK, Prompt Engineering, SSE, 异步轮询, Generative UI",
    "Security": "API Key, AES-256-GCM, HMAC-SHA256, JWT, hmac.compare_digest, iframe sandbox, postMessage origin 白名单",
    "Quality": "Jest, Vitest, @testing-library, CI/CD, 多环境构建, GitHub Copilot, Cursor, Claude Code, Codex",
}


def as_text(resume):
    lines = [
        "姚焱舒",
        f"Target Role: {resume['target']}",
        f"Target City: {resume['city']}",
        f"Expected Salary: {resume['salary']}",
        "Phone: 18306133926",
        "Email: yanshu_yao_1993@163.com",
        "Location: 苏州",
        "",
        "Summary",
    ]
    lines += [f"- {x}" for x in resume["summary"]]
    lines += ["", "Skills", f"Key Skills: {', '.join(resume['skills_order'])}"]
    for k, v in SKILLS.items():
        lines.append(f"{k}: {v}")
    lines += ["", "Experience"]
    for exp in COMMON_EXPERIENCE:
        lines += [
            f"{exp['company']}",
            f"{exp['title']} | {exp['location']} | {exp['date']}",
        ]
        lines += [f"- {x}" for x in exp["bullets"]]
        lines.append("")
    lines += ["Projects"]
    for key in resume["project_order"]:
        p = PROJECTS[key]
        date = f" | {p['date']}" if p["date"] else ""
        lines += [f"{p['name']}{date}", f"Tech Stack: {p['stack']}"]
        lines += [f"- {x}" for x in p["bullets"]]
        lines.append("")
    lines += [
        "Education",
        "徐州工程学院 | 计算机科学与技术 | 本科 | 2013 - 2017",
    ]
    return "\n".join(lines)


def set_font(run, size=10.5, bold=False):
    run.font.name = "Arial"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(size)
    run.bold = bold


def add_para(doc, text="", size=10.5, bold=False, style=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    set_font(r, size=size, bold=bold)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.08
    return p


def add_heading(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    set_font(r, size=13, bold=True)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(0.55)
    p.paragraph_format.first_line_indent = Cm(-0.2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.06
    r = p.add_run(text)
    set_font(r, size=9.5)


def build_docx(resume, text):
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(1.5)
    section.bottom_margin = Cm(1.5)
    section.left_margin = Cm(1.6)
    section.right_margin = Cm(1.6)

    styles = doc.styles
    styles["Normal"].font.name = "Arial"
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    styles["Normal"].font.size = Pt(10.5)

    p = add_para(doc, "姚焱舒", size=18, bold=True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = add_para(doc, f"{resume['target']} | {resume['city']} | {resume['salary']}", size=11, bold=True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = add_para(doc, "Phone: 18306133926 | Email: yanshu_yao_1993@163.com | Location: 苏州", size=10)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for block in text.split("\n\n")[1:]:
        lines = block.splitlines()
        if not lines:
            continue
        heading = lines[0]
        if heading in {"Summary", "Skills", "Experience", "Projects", "Education"}:
            add_heading(doc, heading)
            body = lines[1:]
        else:
            add_para(doc, heading, size=10.5, bold=True)
            body = lines[1:]
        for line in body:
            if line.startswith("- "):
                add_bullet(doc, line[2:])
            elif line:
                add_para(doc, line, size=9.7)

    path = OUT / f"{resume['filename']}.docx"
    doc.save(path)
    return path


def html_escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_html_pdf(resume, text):
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{resume['filename']}</title>
<style>
  @page {{ size: A4; margin: 16mm; }}
  body {{ font-family: Arial, "Microsoft YaHei", sans-serif; font-size: 10.5pt; line-height: 1.28; color: #111; }}
  h1 {{ text-align: center; font-size: 18pt; margin: 0 0 4pt; }}
  .target {{ text-align: center; font-weight: 700; margin-bottom: 4pt; }}
  .contact {{ text-align: center; margin-bottom: 12pt; }}
  h2 {{ font-size: 13pt; margin: 12pt 0 5pt; border-bottom: 1px solid #999; }}
  p {{ margin: 0 0 4pt; }}
  ul {{ margin: 0 0 6pt 18pt; padding: 0; }}
  li {{ margin: 0 0 3pt; }}
</style>
</head>
<body>
<h1>姚焱舒</h1>
<div class="target">{html_escape(resume['target'])} | {html_escape(resume['city'])} | {html_escape(resume['salary'])}</div>
<div class="contact">Phone: 18306133926 | Email: yanshu_yao_1993@163.com | Location: 苏州</div>
"""
    for block in text.split("\n\n")[1:]:
        lines = block.splitlines()
        if not lines:
            continue
        heading = lines[0]
        if heading in {"Summary", "Skills", "Experience", "Projects", "Education"}:
            html += f"<h2>{heading}</h2>\n"
            body = lines[1:]
        else:
            html += f"<p><strong>{html_escape(heading)}</strong></p>\n"
            body = lines[1:]
        in_ul = False
        for line in body:
            if line.startswith("- "):
                if not in_ul:
                    html += "<ul>\n"
                    in_ul = True
                html += f"<li>{html_escape(line[2:])}</li>\n"
            else:
                if in_ul:
                    html += "</ul>\n"
                    in_ul = False
                if line:
                    html += f"<p>{html_escape(line)}</p>\n"
        if in_ul:
            html += "</ul>\n"
    html += "</body></html>"

    html_path = OUT / f"{resume['filename']}.html"
    pdf_path = OUT / f"{resume['filename']}.pdf"
    html_path.write_text(html, encoding="utf-8")
    subprocess.run(
        [
            str(EDGE),
            "--headless",
            "--disable-gpu",
            "--no-first-run",
            "--disable-extensions",
            "--print-to-pdf-no-header",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ],
        cwd=str(ROOT),
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return html_path, pdf_path


if __name__ == "__main__":
    for resume in RESUMES:
        text = as_text(resume)
        txt_path = OUT / f"{resume['filename']}.txt"
        txt_path.write_text(text, encoding="utf-8")
        docx_path = build_docx(resume, text)
        html_path, pdf_path = build_html_pdf(resume, text)
        print(txt_path)
        print(docx_path)
        print(pdf_path)
