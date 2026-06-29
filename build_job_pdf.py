from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output" / "pdf"
TMP = ROOT / "tmp" / "pdfs"
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


JOB = {
    "file": "上海前端开发工程师-AI平台方向-JD",
    "name": "姚焱舒",
    "title": "前端开发工程师",
    "subtitle": "AI 平台 / Agent 工具链方向 - 上海 - 25-30K",
    "contact": ["18306133926", "yanshu_yao_1993@163.com", "当前苏州", "目标上海"],
    "meta": ["上海", "全职", "5 年及以上", "25-30K"],
    "cards": [
        ("React / TypeScript 主线", "负责 AI 平台、Agent 平台、企业级后台等 Web 产品，重视组件化、状态管理、接口联调和工程化质量。"),
        ("AI 应用交互落地", "参与 Agent 工具调用、SSE / 异步任务、动态 UI、结果渲染、权限鉴权等前端到服务端协作链路。"),
        ("平台型系统演进", "面向大型 B 端系统，持续优化动态路由、权限控制、接口管理、缓存策略、测试和 CI/CD 流程。"),
    ],
    "responsibilities": [
        "负责 AI 平台、Agent 平台、企业级管理后台等 Web 产品的前端开发与持续迭代。",
        "基于 React、TypeScript 构建高质量前端页面、业务组件、状态管理和接口联调能力。",
        "参与 AI 应用交互能力建设，包括 Agent 工具调用、SSE / 异步任务、动态 UI、结果渲染等前端链路。",
        "负责大型后台系统的前端架构优化，包括动态路由、权限控制、接口管理、缓存策略、性能优化和工程化建设。",
        "与产品、设计、后端、算法 / AI 工程团队协作，推动 AI 工具链、数据平台或业务中台产品落地。",
        "参与代码 Review、测试补充、CI/CD 流程优化，提升系统稳定性、可维护性和交付效率。",
    ],
    "requirements": [
        "熟练掌握 JavaScript、TypeScript、HTML、CSS，具备扎实的前端基础。",
        "熟悉 React 技术栈，有 React 18、Hooks、Redux Toolkit、RTK Query 或类似状态管理经验。",
        "熟悉企业级后台系统开发，理解权限管理、动态菜单、接口拦截、表单、图表、复杂列表等常见业务场景。",
        "熟悉 Vite / Webpack 等前端工程化工具，具备组件化、模块化、自动化构建经验。",
        "具备良好的接口联调能力，理解 RESTful API、异步任务、轮询、SSE 等常见通信模式。",
        "有良好的代码质量意识，熟悉 Jest、Vitest、Testing Library 等测试工具者优先。",
        "具备良好的沟通能力和问题拆解能力，能独立推进需求从开发到上线交付。",
    ],
    "bonus": [
        "有 AI Agent、AI 平台、MCP、OpenAI SDK、Prompt Engineering 或 Generative UI 相关经验。",
        "熟悉 Python、FastAPI、Redis、Node.js，能参与前后端一体化 AI 应用开发。",
        "有 API Key、JWT、HMAC、AES、iframe sandbox、postMessage 安全通信等安全相关实践。",
        "有大型 B 端系统、SaaS、数据质量平台、质检平台、CRM、IM 或知识库系统经验。",
        "有复杂后台架构经验，如动态路由、KeepAlive、多环境构建、API 自动注册、权限驱动 UI。",
        "有 AI 辅助研发工具使用经验，如 Cursor、Claude Code、Codex、GitHub Copilot 等。",
    ],
    "stack": [
        ("前端框架", "React 18 / TypeScript / Redux Toolkit / RTK Query / Vue / Ant Design / ECharts"),
        ("工程质量", "Vite / Webpack / Jest / Vitest / Testing Library / CI/CD / 多环境构建"),
        ("AI & 服务端", "AI Agent / MCP / OpenAI SDK / FastAPI / Redis / Node.js / SSE / 异步任务"),
        ("安全能力", "API Key / JWT / AES / HMAC / iframe sandbox / postMessage origin 白名单"),
    ],
    "chips": [
        "AI 平台",
        "Agent 工具链",
        "React 架构",
        "TypeScript",
        "MCP",
        "FastAPI",
        "Generative UI",
        "企业级后台",
        "权限系统",
        "工程化",
    ],
}


def esc(text):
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
          <div class="adv-title">{esc(title)}</div>
          <div class="adv-text">{esc(text)}</div>
        </div>
        """
        for title, text in cards
    )


def render_list(items):
    return "<ul>" + "".join(f"<li>{esc(item)}</li>" for item in items) + "</ul>"


def render_stack(rows):
    return "\n".join(
        f"""
        <div class="stack-row">
          <div class="stack-label">{esc(label)}</div>
          <div class="stack-text">{esc(text)}</div>
        </div>
        """
        for label, text in rows
    )


def html():
    chips = "".join(f'<span class="chip">{esc(chip)}</span>' for chip in JOB["chips"])
    meta = "".join(f"<span>{esc(item)}</span>" for item in JOB["meta"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>{esc(JOB['file'])}</title>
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
    padding: 11mm 13mm 9mm 13mm;
    overflow: hidden;
  }}
  .eyebrow {{ font-size: 10px; color: #697180; letter-spacing: 0; margin-bottom: 6px; }}
  .candidate {{ font-size: 13px; line-height: 1; color: #404756; font-weight: 800; margin-bottom: 7px; }}
  .title {{ font-size: 27px; line-height: 1; font-weight: 800; color: #1d5ee8; margin-bottom: 7px; }}
  .subtitle {{ font-size: 15px; line-height: 1.2; color: #0f5de8; margin-bottom: 8px; }}
  .contact {{ font-size: 10px; line-height: 1; color: #575f6d; display: flex; gap: 14px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }}
  .meta {{ font-size: 10px; line-height: 1; color: #575f6d; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }}
  .meta span {{ background: #eef4ff; color: #0f5de8; border-radius: 4px; padding: 4px 8px; font-weight: 700; }}
  .rule {{ height: 2px; background: #1d5ee8; margin: 9px 0 10px; }}
  .section {{ margin-top: 8px; }}
  .section-title {{ display: flex; align-items: center; gap: 5px; color: #0f5de8; font-size: 13px; font-weight: 800; margin-bottom: 6px; }}
  .section-title::before {{ content: ""; display: inline-block; width: 4px; height: 14px; border-radius: 2px; background: #1d5ee8; }}
  .advantages {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 5px; }}
  .adv-card {{ background: #f2f6ff; border-left: 2px solid #1d5ee8; border-radius: 4px; padding: 8px 9px; min-height: 58px; }}
  .adv-title {{ font-size: 11px; line-height: 1.15; color: #0f5de8; font-weight: 800; margin-bottom: 4px; }}
  .adv-text {{ font-size: 9px; line-height: 1.38; color: #4a5364; }}
  .panel {{ background: #fbf9ff; border-left: 2px solid #1d5ee8; border-radius: 4px; padding: 8px 10px 7px; margin-bottom: 7px; }}
  ul {{ margin: 0; padding-left: 14px; }}
  li {{ font-size: 9.25px; line-height: 1.48; margin: 1px 0; padding-left: 1px; }}
  li::marker {{ color: #1d5ee8; font-size: 8px; }}
  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; align-items: start; }}
  .stack-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px 8px; }}
  .stack-row {{ background: #fbf9ff; border-left: 2px solid #1d5ee8; border-radius: 4px; padding: 7px 9px; min-height: 42px; }}
  .stack-label {{ color: #0f5de8; font-weight: 800; font-size: 10.5px; margin-bottom: 3px; }}
  .stack-text {{ color: #4c5565; font-size: 8.8px; line-height: 1.35; }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 5px; margin-top: 7px; }}
  .chip {{ font-size: 8.8px; color: #0f5de8; background: #e8f0ff; border-radius: 4px; padding: 3px 7px; font-weight: 700; }}
  .closing {{ color: #4b5563; font-size: 9.4px; line-height: 1.45; background: #f6f8fc; border-radius: 4px; padding: 8px 10px; margin-top: 7px; }}
</style>
</head>
<body>
<main class="page">
  <div class="eyebrow">Target Job Description</div>
  <div class="candidate">{esc(JOB['name'])}</div>
  <div class="title">{esc(JOB['title'])}</div>
  <div class="subtitle">{esc(JOB['subtitle'])}</div>
  <div class="contact">
    <span>电话 {esc(JOB['contact'][0])}</span>
    <span>邮箱 {esc(JOB['contact'][1])}</span>
    <span>{esc(JOB['contact'][2])}</span>
    <span>{esc(JOB['contact'][3])}</span>
  </div>
  <div class="meta">{meta}</div>
  <div class="rule"></div>

  <section class="section">
    <div class="section-title">岗位定位</div>
    <div class="advantages">{render_cards(JOB['cards'])}</div>
  </section>

  <section class="section">
    <div class="section-title">岗位职责</div>
    <div class="panel">{render_list(JOB['responsibilities'])}</div>
  </section>

  <section class="section two-col">
    <div>
      <div class="section-title">任职要求</div>
      <div class="panel">{render_list(JOB['requirements'])}</div>
    </div>
    <div>
      <div class="section-title">加分项</div>
      <div class="panel">{render_list(JOB['bonus'])}</div>
    </div>
  </section>

  <section class="section">
    <div class="section-title">技术栈参考</div>
    <div class="stack-grid">{render_stack(JOB['stack'])}</div>
    <div class="chips">{chips}</div>
  </section>

  <section class="section">
    <div class="section-title">岗位亮点</div>
    <div class="closing">
      面向 AI 平台与 Agent 工具链方向，前端不仅承担页面交付，也会深度参与动态 UI、工具调用、权限鉴权和平台工程化建设。适合具备 React / TypeScript 大型后台经验，并希望进入 AI 应用工程化落地方向的前端工程师。
    </div>
  </section>
</main>
</body>
</html>"""


def build_pdf():
    html_path = TMP / f"{JOB['file']}.html"
    pdf_path = OUT / f"{JOB['file']}.pdf"
    html_path.write_text(html(), encoding="utf-8")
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
        encoding="utf-8",
        errors="ignore",
    )
    return html_path, pdf_path


def render_preview(pdf_path):
    sys.path.insert(0, str((ROOT / ".pdf_render_deps").resolve()))
    import fitz

    doc = fitz.open(str(pdf_path))
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    out = TMP / f"{pdf_path.stem}-preview.png"
    pix.save(str(out))
    return out


if __name__ == "__main__":
    html_path, pdf_path = build_pdf()
    preview_path = render_preview(pdf_path)
    print(html_path)
    print(pdf_path)
    print(preview_path)
