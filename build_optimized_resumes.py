from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "resumes" / "targeted"
OUT.mkdir(parents=True, exist_ok=True)

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


BASE_EXPERIENCE = [
    {
        "company": "上海万得信息技术股份有限公司",
        "date": "2022.03 - 2026.05",
        "role": "前台开发/Web | OSC-数据质量-技术部 | 苏州",
        "bullets": [
            "主导 Woodpecker 质检管理系统从 2022.03 持续建设与迭代，覆盖 SQL/Python 版权校验、投诉追踪、算法比对、权限管理、培训考核等 70+ 业务模块。",
            "设计动态 Store 自动注册、85 个 RTK Query API 扫描注入、权限驱动路由、KeepAlive 标签页、多层 API 拦截器与 CI/CD 多环境构建，支撑大型 React 后台长期演进。",
            "参与 Wind.QC.AI.Service AI 质检中台建设，基于 FastAPI + Redis + MCP 落地 API Key 安全体系、声明式权限管控、MCP Server 动态加载与热重载、工具调用鉴权。",
            "独立设计 GenerativeUI 动态 UI Runtime，基于 MCP + iframe sandbox 定义消息通信协议，让 AI Agent 从返回文本升级为返回可交互界面。",
        ],
    },
    {
        "company": "科天智慧云（广州）科技信息有限公司",
        "date": "2018.11 - 2022.03",
        "role": "Web前端开发 | 苏州",
        "bullets": [
            "负责智能客服 IM、CRM、知识库等企业级 SaaS 系统前端开发，使用 Vue 重构访客端并解决性能瓶颈，参与坐席端在线沟通、机器人接待、人工转接、质检等业务链路。",
            "基于 umi + React + Ant Design 搭建 CRM 后台，落地自定义字段、分配规则引擎、自研电话条集成；开发知识库系统并沉淀公共组件。",
        ],
    },
    {
        "company": "爱蜂巢（苏州）/ 苏州必答网络",
        "date": "2017.06 - 2018.11",
        "role": "Web前端开发 | 苏州",
        "bullets": [
            "独立负责 App 与业务系统前端模块需求分析、页面开发、接口联调和上线交付，积累从 0 到 1 交付业务功能的完整经验。",
        ],
    },
]


COMMON_SMALL_PROJECTS = [
    {
        "title": "workout-script — 工单自动化同步",
        "tag": "Tampermonkey · Vite · Cron",
        "body": "Vite + vite-plugin-monkey 现代油猴开发；手写任务队列 + CronJob 双流程调度；Gitea CI → 构建 → 部署 → 用户自动更新全链路自动化。",
    },
    {
        "title": "IM 智能客服系统",
        "tag": "Vue · 全链路",
        "body": "Vue 重构访客端解决性能瓶颈；坐席端（通信、知识库、质检）+ 访客端（机器人、人工转接）全链路平台。",
    },
    {
        "title": "CRM 客户关系管理系统",
        "tag": "umi · React · Ant Design",
        "body": "自定义字段配置、分配规则引擎、自研电话条集成、坐席监控与快速拨号；抽离公共组件提高复用率。",
    },
    {
        "title": "小程序视频会议系统",
        "tag": "小程序 · 推拉流",
        "body": "从 0 到 1 独立完成产品设计与开发；集成推拉流组件、WebSocket 消息监听，分享卡片快速入会。",
    },
]


PROJECTS = {
    "wind": {
        "title": "Wind.QC.AI.Service — 万得 AI 质检中台",
        "badge": "FastAPI · MCP · Agent工具链",
        "stack": "Python 3 · FastAPI · MCP · Redis · httpx · AES-256-GCM · Pydantic",
        "bullets": [
            "<b>API Key 安全体系：</b>从零设计 Key 生命周期管理（sk-qc.{KeyID}.{Secret}），AES-256-GCM 加密、HMAC-SHA256 哈希、pepper 盐、hmac.compare_digest 防时序攻击。",
            "<b>声明式权限管控：</b>通过 @access_api 声明接口权限，启动时自动扫描构建 PermissionRegistry，支持 AND/OR 逻辑组合；Redis HIT/MISS 双缓存保护鉴权热点。",
            "<b>MCP Server 管理：</b>实现 McpServerManager 动态 importlib 加载、热重载（下载代码→卸载旧版→加载新版，不重启服务）、工具调用鉴权中间件。",
            "<b>异步服务链路：</b>Uvicorn 生产部署、httpx 异步客户端、Redis 连接池、asyncio.create_task 异步任务 + 轮询模式。",
        ],
    },
    "generative": {
        "title": "GenerativeUI — Dynamic UI MCP Server",
        "badge": "独立开发 · 2,200行 + 41 tests",
        "stack": "React 18 · TypeScript · Vite · MCP 协议 · iframe sandbox · Vitest",
        "bullets": [
            "<b>协议优先：</b>定义 host_ready / tool_result / ui_action 三类消息通信闭环，让 AI Agent 从“返回文字”升级为“返回可交互界面”。",
            "<b>状态机 Runtime：</b>useReducer 驱动 idle→waiting→rendering→error 生命周期，纯函数状态转换 100% 可测试。",
            "<b>三层安全隔离：</b>postMessage origin 白名单→字段白名单→6 种组件白名单渲染；异常兜底覆盖超时/坏 Schema/非法来源/组件崩溃。",
        ],
    },
    "woodpecker": {
        "title": "Woodpecker（啄木鸟）质检管理系统",
        "badge": "2022.03 - 2026.05 · 636 commits · 223 PRs",
        "stack": "React 18 · Redux Toolkit · RTK Query · Webpack 5 · ECharts · Jest · CI/CD",
        "bullets": [
            "<b>从 0 到 1 主导</b>万得内部 QC 前端管理系统，覆盖 SQL/Python 版权校验、投诉追踪、算法比对、权限管理、培训考核等 70+ 模块。",
            "<b>动态 Store 注入：</b>require.context 自动扫描并注册 85 个 RTK Query API；实现权限驱动动态路由及 KeepAlive 标签页保活。",
            "<b>工程化闭环：</b>认证失效全局拦截、菜单层级自动解析、IndexedDB 开发环境请求监控与导出；结合 AI 辅助研发做功能开发、Bug 定位、测试补充与重构 Review。",
        ],
    },
}


RESUMES = [
    {
        "key": "suzhou",
        "file": "姚焱舒-AI全栈开发-苏州18-22K-内容优化版",
        "subtitle": "AI应用全栈开发 / 高级React前端 · 苏州 · 18-22K",
        "cards": [
            ("大型 React 架构能力", "主导 70+ 模块 QC 管理系统，设计动态 Store、85 个 RTK Query API、权限路由与 KeepAlive 标签页"),
            ("AI 应用工程化落地", "FastAPI + Redis + MCP 质检中台，Agent 工具调用、动态 UI Runtime、OpenAI SDK 与异步任务链路"),
            ("安全 / 协议 / 质量", "API Key 生命周期、AES-256-GCM、HMAC、防时序攻击、iframe sandbox、Jest/Vitest、CI/CD"),
        ],
        "projects": ["woodpecker", "wind", "generative"],
    },
    {
        "key": "shanghai",
        "file": "姚焱舒-AI全栈开发-上海25-30K-内容优化版",
        "subtitle": "AI平台 / Agent全栈开发 · 上海 · 25-30K",
        "cards": [
            ("AI 平台 & Agent 工具链", "基于 FastAPI、Redis、MCP 构建 AI 质检中台，落地 MCP Server 管理、工具调用鉴权与热重载"),
            ("React / Python 全栈", "9 年 Web 工程经验，React/TypeScript 前端架构 + Python FastAPI 后端服务，能交付端到端 AI 应用"),
            ("协议驱动与安全隔离", "API Key、声明式权限、AES/HMAC、防时序攻击、postMessage 白名单、动态 UI 组件白名单渲染"),
        ],
        "projects": ["wind", "generative", "woodpecker"],
    },
]


def html_escape(text):
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_cards(cards):
    return "\n".join(
        f"""
        <div class="adv-card">
          <div class="adv-title">{html_escape(title)}</div>
          <div class="adv-text">{html_escape(text)}</div>
        </div>
        """
        for title, text in cards
    )


def render_experience():
    parts = []
    for item in BASE_EXPERIENCE:
        bullets = "".join(f"<li>{html_escape(b)}</li>" for b in item["bullets"])
        parts.append(
            f"""
            <div class="exp">
              <div class="row-title">
                <div class="company">{html_escape(item['company'])}</div>
                <div class="date">{html_escape(item['date'])}</div>
              </div>
              <div class="role">{html_escape(item['role'])}</div>
              <ul>{bullets}</ul>
            </div>
            """
        )
    return "\n".join(parts)


def render_project(project):
    bullets = "".join(f"<li>{b}</li>" for b in project["bullets"])
    return f"""
    <div class="project">
      <div class="project-head">
        <div class="project-title">{project['title']}</div>
        <div class="badge">{project['badge']}</div>
      </div>
      <div class="stack">{project['stack']}</div>
      <ul>{bullets}</ul>
    </div>
    """


def render_small_projects():
    return "\n".join(
        f"""
        <div class="small-project">
          <div><span class="small-title">{html_escape(p['title'])}</span> <span class="small-tag">{html_escape(p['tag'])}</span></div>
          <div class="small-body">{html_escape(p['body'])}</div>
        </div>
        """
        for p in COMMON_SMALL_PROJECTS
    )


def page_html(resume):
    projects = "\n".join(render_project(PROJECTS[key]) for key in resume["projects"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{resume['file']}</title>
<style>
  @page {{ size: A4; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: #fff;
    font-family: "Microsoft YaHei", "PingFang SC", Arial, sans-serif;
    color: #404756;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{
    width: 210mm;
    height: 297mm;
    padding: 10mm 13mm 8mm 13mm;
    overflow: hidden;
  }}
  .name {{ font-size: 24px; line-height: 1; font-weight: 800; color: #1d5ee8; margin-bottom: 7px; }}
  .subtitle {{ font-size: 15px; line-height: 1; color: #0f5de8; margin-bottom: 8px; }}
  .contact {{ font-size: 10px; line-height: 1; color: #575f6d; display: flex; gap: 14px; align-items: center; }}
  .rule {{ height: 2px; background: #1d5ee8; margin: 8px 0 9px; }}
  .section {{ margin-top: 7px; }}
  .section-title {{ display: flex; align-items: center; gap: 5px; color: #0f5de8; font-size: 13px; font-weight: 800; margin-bottom: 6px; }}
  .section-title::before {{ content: ""; display: inline-block; width: 4px; height: 14px; border-radius: 2px; background: #1d5ee8; }}
  .advantages {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 7px; }}
  .adv-card {{ background: #f2f6ff; border-left: 2px solid #1d5ee8; border-radius: 4px; padding: 8px 9px; min-height: 54px; }}
  .adv-title {{ font-size: 11px; line-height: 1.15; color: #0f5de8; font-weight: 800; margin-bottom: 4px; }}
  .adv-text {{ font-size: 9px; line-height: 1.32; color: #4a5364; }}
  .exp {{ margin-bottom: 7px; }}
  .row-title {{ display: flex; justify-content: space-between; align-items: baseline; }}
  .company {{ font-size: 12px; line-height: 1.2; color: #0f5de8; font-weight: 800; }}
  .date {{ font-size: 10px; color: #7a7f89; }}
  .role {{ font-size: 10px; color: #434b58; margin-top: 1px; }}
  ul {{ margin: 3px 0 0 0; padding-left: 13px; }}
  li {{ font-size: 8.8px; line-height: 1.36; margin: 1px 0; padding-left: 1px; }}
  li::marker {{ color: #1d5ee8; font-size: 8px; }}
  .project {{ background: #fbf9ff; border-left: 2px solid #1d5ee8; border-radius: 4px; padding: 8px 9px 7px; margin-bottom: 6px; }}
  .project-head {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; }}
  .project-title {{ color: #0f5de8; font-weight: 800; font-size: 12px; line-height: 1.15; }}
  .badge {{ color: #0f5de8; background: #e8f0ff; border-radius: 4px; padding: 2px 6px; font-size: 9px; white-space: nowrap; }}
  .stack {{ color: #697180; font-size: 9px; line-height: 1.2; margin-top: 4px; }}
  .project li {{ font-size: 8.4px; line-height: 1.34; }}
  .small-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5px 8px; }}
  .small-project {{ background: #fbf9ff; border-left: 2px solid #1d5ee8; border-radius: 4px; padding: 6px 8px; min-height: 36px; }}
  .small-title {{ color: #0f5de8; font-weight: 800; font-size: 10px; }}
  .small-tag {{ color: #6b7280; font-size: 8.5px; }}
  .small-body {{ color: #4c5565; font-size: 8.3px; line-height: 1.32; margin-top: 2px; }}
  .skills {{ display: grid; grid-template-columns: 0.28fr 1fr 0.28fr 1fr; column-gap: 9px; row-gap: 5px; font-size: 9px; line-height: 1.35; margin-top: 2px; }}
  .skill-label {{ color: #0f5de8; font-weight: 800; }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 4px; margin-top: 3px; }}
  .chip {{ font-size: 8.5px; color: #0f5de8; background: #e8f0ff; border-radius: 4px; padding: 2px 6px; }}
  .chip.strong {{ color: #fff; background: #1d5ee8; }}
  .edu {{ display: flex; justify-content: space-between; font-size: 10px; line-height: 1.3; color: #4b5563; }}
  .edu b {{ color: #0f5de8; font-size: 12px; }}
</style>
</head>
<body>
<main class="page">
  <div class="name">姚焱舒</div>
  <div class="subtitle">{html_escape(resume['subtitle'])}</div>
  <div class="contact"><span>📞 18306133926</span><span>📧 yanshu_yao_1993@163.com</span><span>📍 苏州</span><span>🎂 1993年</span></div>
  <div class="rule"></div>

  <section class="section">
    <div class="section-title">核心优势</div>
    <div class="advantages">{render_cards(resume['cards'])}</div>
  </section>

  <section class="section">
    <div class="section-title">工作经历</div>
    {render_experience()}
  </section>

  <section class="section">
    <div class="section-title">核心项目</div>
    {projects}
    <div class="small-grid">{render_small_projects()}</div>
  </section>

  <section class="section">
    <div class="section-title">专业技能</div>
    <div class="skills">
      <div class="skill-label">前端框架</div><div>React 18 · Redux Toolkit · RTK Query · Vue · Ant Design · ElementUI · 小程序</div>
      <div class="skill-label">后端 / 语言</div><div>Python FastAPI · Redis · TypeScript · JavaScript · Node.js · Pydantic</div>
      <div class="skill-label">AI & 协议</div><div>MCP 协议 · AI Agent 工具链 · Prompt Engineering · OpenAI SDK · SSE 异步轮询</div>
      <div class="skill-label">安全 & 质量</div><div>AES-256-GCM · HMAC · JWT · Jest · Vitest · @testing-library · CI/CD · 多环境构建</div>
    </div>
    <div class="chips">
      <span class="chip strong">Claude Code</span><span class="chip strong">Cursor</span><span class="chip">Codex</span><span class="chip">GitHub Copilot</span><span class="chip strong">MCP 协议开发</span><span class="chip">AI Agent Skills</span><span class="chip">Prompt Engineering</span><span class="chip">AI 辅助重构</span>
    </div>
  </section>

  <section class="section">
    <div class="section-title">教育背景</div>
    <div class="edu"><div><b>徐州工程学院</b><br>计算机科学与技术 · 本科</div><div>2013 - 2017</div></div>
  </section>
</main>
</body>
</html>"""


def build_pdf(resume):
    html_path = OUT / f"{resume['file']}.html"
    pdf_path = OUT / f"{resume['file']}.pdf"
    html_path.write_text(page_html(resume), encoding="utf-8")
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
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return html_path, pdf_path


def render_preview(pdf_path):
    sys.path.insert(0, str((ROOT / ".pdf_render_deps").resolve()))
    import fitz

    doc = fitz.open(str(pdf_path))
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    out = pdf_path.with_name(pdf_path.stem + "-preview.png")
    pix.save(str(out))
    return out


if __name__ == "__main__":
    for resume in RESUMES:
        html, pdf = build_pdf(resume)
        preview = render_preview(pdf)
        print(pdf)
        print(preview)
