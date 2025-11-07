import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Optional, Tuple

# 添加项目根路径，以便导入 repowiki 模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from repowiki.llm.provider_factory import LLMProviderFactory
from repowiki.core.config import settings


class WikiGenerator:
    """Wiki自动生成工具，用于从代码仓库生成完整的文档Wiki"""

    def __init__(self, provider_type: str = "openai", api_key: Optional[str] = None, model: Optional[str] = None):
        """初始化WikiGenerator
        
        Args:
            provider_type: LLM提供商类型 ('openai', 'qwen' 或 'glm')，默认为'openai'
            api_key: API密钥，如果为None则从配置文件读取
            model: 模型名称，如果为None则从配置文件读取
        """
        self.provider_type = provider_type.lower()
        
        # 从配置中获取相应的参数
        if self.provider_type == "qwen":
            self.api_key = api_key or settings.qwen_api_key
            self.model = model or settings.qwen_model or "qwen-max"
            self.api_base = settings.qwen_api_base or "https://dashscope.aliyuncs.com/compatible-mode/v1"
            self.embedding_model = settings.qwen_embedding_model or "text-embedding-v3"
        elif self.provider_type == "glm":
            self.api_key = api_key or settings.glm_api_key
            self.model = model or settings.glm_model or "glm-4.6"
            self.api_base = settings.glm_api_base or "https://open.bigmodel.cn/api/paas/v4"
            self.embedding_model = settings.glm_embedding_model or "embedding-2"
        else:  # openai
            self.api_key = api_key or settings.openai_api_key
            self.model = model or settings.openai_model or "gpt-4-turbo-preview"
            self.api_base = settings.openai_api_base or "https://api.openai.com/v1"
            self.embedding_model = settings.openai_embedding_model or "text-embedding-3-small"
        
        if not self.api_key:
            raise ValueError(f"未设置 {self.provider_type} API密钥")
        
        # 创建 LLM Provider
        self.provider = LLMProviderFactory.create_provider(
            provider_type=self.provider_type,
            api_key=self.api_key,
            api_base=self.api_base,
            model=self.model,
            embedding_model=self.embedding_model
        )
        
        print(f"✓ WikiGenerator 已初始化，使用 {self.provider_type} 提供商，模型: {self.model}")

    def _call_api(self, prompt: str, max_tokens: int = 4000, stream: bool = False) -> str:
        """调用大模型API
        
        Args:
            prompt: 输入提示词
            max_tokens: 最大输出令牌数
            stream: 是否启用流式输出，启用时实时打印到终端
            
        Returns:
            模型的响应内容
        """
        if stream:
            return self._call_api_with_stream(
                prompt=prompt,
                max_tokens=max_tokens
            )
        else:
            return self.provider.generate(
                prompt=prompt,
                temperature=0.3,
                max_tokens=max_tokens
            )
    
    def _call_api_with_stream(self, prompt: str, max_tokens: int = 4000) -> str:
        """使用流式输出调用大模型API
        
        Args:
            prompt: 输入提示词
            max_tokens: 最大输出令牌数
            
        Returns:
            模型的完整响应内容
        """
        import openai
        
        messages = [{"role": "user", "content": prompt}]
        
        # 根据提供商类型选择合适的 API 调用方式
        if self.provider_type == "qwen":
            # Qwen 兼容 OpenAI 的流式输出格式
            openai.api_key = self.api_key
            openai.api_base = self.api_base
        elif self.provider_type == "glm":
            # GLM 兼容 OpenAI 的流式输出格式
            openai.api_key = self.api_key
            openai.api_base = self.api_base
        else:
            # OpenAI 原生流式输出
            openai.api_key = self.api_key
            if self.api_base:
                openai.api_base = self.api_base
        
        full_response = ""
        print("\n📝 流式输出开始：\n", end="", flush=True)
        
        try:
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                max_tokens=max_tokens,
                stream=True  # 启用流式输出
            )
            
            # 逐块处理流式响应
            for chunk in response:
                # 类型检查：确保 chunk 是字典
                if isinstance(chunk, dict):
                    choices = chunk.get("choices", [])
                    if choices and len(choices) > 0:
                        delta = choices[0].get("delta", {})
                        if "content" in delta:
                            content = delta["content"]
                            full_response += content
                            # 实时打印到终端
                            print(content, end="", flush=True)
            
            print("\n\n✓ 流式输出完成\n", flush=True)
            return full_response.strip()
        
        except Exception as e:
            print(f"\n\n❌ 流式输出出错: {e}\n", flush=True)
            # 降级到非流式调用
            print("⚠️  切换为非流式模式...\n")
            return self.provider.generate(
                prompt=prompt,
                temperature=0.3,
                max_tokens=max_tokens
            )

    def _read_file_content(self, file_path: str, max_size: int = 10000) -> str:
        """安全读取文件内容
        
        Args:
            file_path: 文件绝对路径
            max_size: 最大读取字节数（防止过大文件）
            
        Returns:
            文件内容，如果读取失败返回错误信息
        """
        try:
            if not os.path.exists(file_path):
                return f"[文件不存在: {file_path}]"
            
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                return "[文件为空]"
            
            if file_size > max_size:
                # 对于大文件，只读前max_size字节
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read(max_size)
                return content + f"\n\n[文件内容已截断，原大小: {file_size} 字节]"
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            return f"[读取文件失败: {str(e)}]"
    
    def _prepare_file_contents(self, repo_path: str, file_paths: list) -> str:
        """准备文件内容字符串，用于传递给大模型
        
        Args:
            repo_path: 项目根路径
            file_paths: 相对文件路径列表
            
        Returns:
            格式化的文件内容字符串
        """
        if not file_paths:
            return "[No source files provided]"
        
        file_contents = []
        for rel_path in file_paths:
            abs_path = os.path.join(repo_path, rel_path)
            content = self._read_file_content(abs_path)
            
            # 格式化文件内容块
            file_block = f"""--- File: {rel_path} ---
{content}
"""
            file_contents.append(file_block)
        
        return "\n".join(file_contents)
    
    def get_repo_structure(self, repo_path: str) -> Tuple[str, str]:
        """获取项目文件树和README内容
        
        Args:
            repo_path: 项目路径
            
        Returns:
            (文件树字符串, README内容) 元组
        """
        # 需要排除的目录和文件扩展名
        DEFAULT_EXCLUDES = {
            'node_modules', '.git', '.svn', '.hg', '__pycache__', '.pytest_cache',
            'venv', 'env', '.venv', 'dist', 'build', 'target', '.idea', '.vscode',
            'coverage', '.next', '.nuxt', 'out', '.eggs', '*.egg-info'
        }
        
        # 应该收录的文件扩展名
        SOURCE_EXTENSIONS = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h', '.hpp',
            '.go', '.rs', '.rb', '.php', '.swift', '.kt', '.scala', '.cs', '.vb',
            '.m', '.mm', '.r', '.jl', '.dart', '.lua', '.perl', '.pl'
        }
        
        CONFIG_FILES = {
            'package.json', 'pom.xml', 'build.gradle', 'requirements.txt',
            'Pipfile', 'Cargo.toml', 'go.mod', 'setup.py', 'pyproject.toml',
            '.env', 'config.yml', 'config.yaml', 'settings.json'
        }
        
        DOC_EXTENSIONS = {'.md', '.rst', '.txt', '.adoc'}
        
        file_tree = []
        readme_content = ""
        
        for root, dirs, files in os.walk(repo_path):
            # 過濾目錄，帮助加快遍歷送度
            dirs[:] = [d for d in dirs if d not in DEFAULT_EXCLUDES]
            
            for file in files:
                # 過濾文件扩展名和特殊文件
                file_ext = os.path.splitext(file)[1].lower()
                
                # 跳過不配合的文件污算文件，置住特定配置文件和文档
                if file_ext in SOURCE_EXTENSIONS or file in CONFIG_FILES or file_ext in DOC_EXTENSIONS or file.lower() == "readme.md":
                    file_path = os.path.relpath(os.path.join(root, file), repo_path)
                    file_tree.append(file_path)
                
                # 提取 README 内容
                if file.lower() == "readme.md":
                    with open(os.path.join(root, file), "r", encoding="utf-8") as f:
                        readme_content = f.read()
        
        return "\n".join(file_tree), readme_content

    def generate_wiki_structure(self, file_tree: str, readme: str, owner: str, repo: str,
                                language: str = "en", comprehensive: bool = True, stream: bool = False) -> Dict:
        """生成Wiki结构
        
        Args:
            file_tree: 文件树字符串
            readme: README内容
            owner: 仓库所有者
            repo: 仓库名称
            language: 生成语言
            comprehensive: 是否生成完整版本
            
        Returns:
            Wiki结构字典
        """
        wiki_type_prompt = self._get_wiki_type_prompt(comprehensive)
        sections_xml = self._get_sections_xml(comprehensive)
        parent_section_xml = self._get_parent_section_xml(comprehensive)
        page_count = self._get_page_count(comprehensive)
        wiki_type = self._get_wiki_type(comprehensive)
        
        prompt = f'''Analyze this GitHub repository {owner}/{repo} and create a wiki structure for it.

1. The complete file tree of the project:
<file_tree>
{file_tree}
</file_tree>

2. The README file of the project:
<readme>
{readme}
</readme>

I want to create a wiki for this repository. Determine the most logical structure for a wiki based on the repository's content.

IMPORTANT: The wiki content will be generated in {language} language.

When designing the wiki structure, include pages that would benefit from visual diagrams, such as:
- Architecture overviews
- Data flow descriptions
- Component relationships
- Process workflows
- State machines
- Class hierarchies

{wiki_type_prompt}

Return your analysis in the following XML format:
<wiki_structure>
  <title>[Overall title for the wiki]</title>
  <description>[Brief description of the repository]</description>
  {sections_xml}
  <pages>
    <page id="page-1">
      <title>[Page title]</title>
      <description>[Brief description of what this page will cover]</description>
      <importance>high|medium|low</importance>
      <relevant_files>
        <file_path>[Path to a relevant file]</file_path>
      </relevant_files>
      <related_pages>
        <related>page-2</related>
      </related_pages>
      {parent_section_xml}
    </page>
  </pages>
</wiki_structure>

IMPORTANT FORMATTING INSTRUCTIONS:
- Return ONLY the valid XML structure specified above
- DO NOT wrap the XML in markdown code blocks
- DO NOT include any explanation text before or after the XML
- Ensure the XML is properly formatted and valid
- Start directly with <wiki_structure> and end with </wiki_structure>

Create {page_count} pages that would make a {wiki_type} wiki for this repository.
Each page should focus on a specific aspect of the codebase.
The relevant_files should be actual files from the repository that would be used to generate that page.
Return ONLY valid XML with the structure specified above, with no markdown code block delimiters'''
        
        response = self._call_api(prompt, max_tokens=3000, stream=stream)
        return self._parse_wiki_structure(response, comprehensive)

    def _get_wiki_type_prompt(self, comprehensive: bool) -> str:
        """获取Wiki类型提示词"""
        if comprehensive:
            return """Create a structured wiki with the following main sections:
- Overview (general information about the project)
- System Architecture (how the system is designed)
- Core Features (key functionality)
- Data Management/Flow
- Frontend Components
- Backend Systems
- Model Integration
- Deployment/Infrastructure
- Extensibility and Customization"""
        return "Create a concise wiki structure focusing on the most essential aspects of the project."

    def _get_sections_xml(self, comprehensive: bool) -> str:
        """获取章节XML模板"""
        if comprehensive:
            return """<sections>
    <section id="section-1">
      <title>[Section title]</title>
      <pages>
        <page_ref>page-1</page_ref>
      </pages>
      <subsections>
        <section_ref>section-2</section_ref>
      </subsections>
    </section>
  </sections>
  <rootSections>
    <rootSection>section-1</rootSection>
  </rootSections>"""
        return ""

    def _get_parent_section_xml(self, comprehensive: bool) -> str:
        """获取父章节XML模板"""
        return "<parent_section>section-1</parent_section>" if comprehensive else ""

    def _get_page_count(self, comprehensive: bool) -> str:
        """获取页面数量"""
        return "8-12" if comprehensive else "4-6"

    def _get_wiki_type(self, comprehensive: bool) -> str:
        """获取Wiki类型"""
        return "comprehensive" if comprehensive else "concise"

    def _parse_wiki_structure(self, xml_str: str, comprehensive: bool = True) -> Dict:
        """解析Wiki结构XML
        
        Args:
            xml_str: XML字符串
            comprehensive: 是否为完整版本
            
        Returns:
            解析后的Wiki结构字典
        """
        xml_str = xml_str.replace("[\\x00-\\x08\\x0B\\x0C\\x0E-\\x1F\\x7F]", '')
        
        try:
            root = ET.fromstring(xml_str)
        except ET.ParseError as e:
            print(f"XML解析错误: {e}")
            print(f"原始XML: {xml_str[:500]}...")
            raise
        
        # 解析页面
        pages = self._parse_pages(root)
        
        # 解析章节
        sections = []
        root_sections = []
        if comprehensive:
            sections, root_sections = self._parse_sections(root)
        
        title_elem = root.find("title")
        description_elem = root.find("description")
        
        return {
            "title": title_elem.text if title_elem is not None else "Project Wiki",
            "description": description_elem.text if description_elem is not None else "",
            "pages": pages,
            "sections": sections,
            "rootSections": root_sections
        }

    def _parse_pages(self, root: ET.Element) -> list:
        """解析页面信息"""
        pages = []
        pages_elem = root.find("pages")
        if pages_elem is not None:
            for page_elem in pages_elem.findall("page"):
                relevant_files_elem = page_elem.find("relevant_files")
                related_pages_elem = page_elem.find("related_pages")
                
                title_elem = page_elem.find("title")
                description_elem = page_elem.find("description")
                importance_elem = page_elem.find("importance")
                
                page = {
                    "id": page_elem.get("id"),
                    "title": title_elem.text if title_elem is not None else "",
                    "description": description_elem.text if description_elem is not None else "",
                    "importance": importance_elem.text if importance_elem is not None else "medium",
                    "files": [f.text for f in relevant_files_elem.findall("file_path") if f.text] if relevant_files_elem is not None else [],
                    "related": [r.text for r in related_pages_elem.findall("related") if r.text] if related_pages_elem is not None else []
                }
                pages.append(page)
        return pages

    def _parse_sections(self, root: ET.Element) -> Tuple[list, list]:
        """解析章节信息"""
        sections = []
        root_sections = []
        
        sections_elem = root.find("sections")
        if sections_elem is not None:
            for section_elem in sections_elem.findall("section"):
                section_title_elem = section_elem.find("title")
                pages_section_elem = section_elem.find("pages")
                subsections_elem = section_elem.find("subsections")
                
                section = {
                    "id": section_elem.get("id"),
                    "title": section_title_elem.text if section_title_elem is not None else "",
                    "pages": [p.text for p in pages_section_elem.findall("page_ref") if p.text] if pages_section_elem is not None else [],
                    "subsections": [s.text for s in subsections_elem.findall("section_ref") if s.text] if subsections_elem is not None else []
                }
                sections.append(section)
            
            root_sections_elem = root.find("rootSections")
            if root_sections_elem is not None:
                root_sections = [rs.text for rs in root_sections_elem.findall("rootSection") if rs.text]
        
        return sections, root_sections

    def generate_page_content(self, page: Dict, repo_path: str, language: str = "en", stream: bool = False) -> str:
        """生成单个页面内容
        
        Args:
            page: 页面字典
            repo_path: 项目路径
            language: 生成语言
            stream: 是否使用流式输出
            
        Returns:
            生成的页面内容
        """
        file_paths = page["files"]
        
        # 映射语言代码到显示名称
        language_map = {
            'en': 'English',
            'ja': 'Japanese (日本語)',
            'zh': 'Mandarin Chinese (中文)',
            'zh-tw': 'Traditional Chinese (繁體中文)',
            'es': 'Spanish (Español)',
            'kr': 'Korean (한국어)',
            'vi': 'Vietnamese (Tiếng Việt)',
            'pt-br': 'Brazilian Portuguese (Português Brasileiro)',
            'fr': 'Français (French)',
            'ru': 'Русский (Russian)'
        }
        target_language = language_map.get(language, 'English')
        
        # 读取所有相关源文件的实际内容
        file_contents = self._prepare_file_contents(repo_path, file_paths)
        
        # 于是根据线性内容，帮助确保至少 5 个文件
        valid_files_count = min(len([f for f in file_paths if os.path.exists(os.path.join(repo_path, f))]), 5)
        
        prompt = f"""You are an expert technical writer and software architect.
Your task is to generate a comprehensive and accurate technical wiki page in Markdown format about a specific feature, system, or module within a given software project.

You will be given:
1. The "[WIKI_PAGE_TOPIC]" for the page you need to create: {page['title']}
2. The COMPLETE CONTENT of the [RELEVANT_SOURCE_FILES] from the project below. You MUST use AT LEAST {valid_files_count} relevant source files for comprehensive coverage.

=== SOURCE FILES CONTENT ===
{file_contents}
=== END OF SOURCE FILES ===

CRITICAL STARTING INSTRUCTION:
The very first thing on the page MUST be a `<details>` block listing ALL the `[RELEVANT_SOURCE_FILES]` you used to generate the content. There MUST be AT LEAST {valid_files_count} source files listed.
Format it exactly like this:
<details>
<summary>Relevant source files</summary>

Remember, do not provide any acknowledgements, disclaimers, apologies, or any other preface before the `<details>` block. JUST START with the `<details>` block.
The following files were used as context for generating this wiki page:

{chr(10).join(f'- {file_path}' for file_path in file_paths)}
</details>

Immediately after the `<details>` block, the main title of the page should be a H1 Markdown heading: `# {page['title']}`.

Based ONLY on the content of the `[RELEVANT_SOURCE_FILES]` provided above:

1.  **Introduction:** Start with a concise introduction (1-2 paragraphs) explaining the purpose, scope, and high-level overview of "{page['title']}" within the context of the overall project. If relevant, and if information is available in the provided files, link to other potential wiki pages using the format `[Link Text](#page-anchor-or-id)`.

2.  **Detailed Sections:** Break down "{page['title']}" into logical sections using H2 (`##`) and H3 (`###`) Markdown headings. For each section:
    *   Explain the architecture, components, data flow, or logic relevant to the section's focus, as evidenced in the source files.
    *   Identify key functions, classes, data structures, API endpoints, or configuration elements pertinent to that section.

3.  **Mermaid Diagrams:**
    *   EXTENSIVELY use Mermaid diagrams (e.g., `flowchart TD`, `sequenceDiagram`, `classDiagram`, `erDiagram`, `graph TD`) to visually represent architectures, flows, relationships, and schemas found in the source files.
    *   Ensure diagrams are accurate and directly derived from information in the `[RELEVANT_SOURCE_FILES]`.
    *   Provide a brief explanation before or after each diagram to give context.
    *   CRITICAL: All diagrams MUST follow strict vertical orientation:
       - Use "graph TD" (top-down) directive for flow diagrams
       - NEVER use "graph LR" (left-right)
       - Maximum node width should be 3-4 words

4.  **Tables:**
    *   Use Markdown tables to summarize information such as:
        *   Key features or components and their descriptions.
        *   API endpoint parameters, types, and descriptions.
        *   Configuration options, their types, and default values.
        *   Data model fields, types, constraints, and descriptions.

5.  **Code Snippets (ENTIRELY OPTIONAL):**
    *   Include short, relevant code snippets directly from the `[RELEVANT_SOURCE_FILES]` to illustrate key implementation details, data structures, or configurations.
    *   Ensure snippets are well-formatted within Markdown code blocks with appropriate language identifiers.

6.  **Source Citations (EXTREMELY IMPORTANT):**
    *   For EVERY piece of significant information, explanation, diagram, table entry, or code snippet, you MUST cite the specific source file(s) and relevant line numbers from which the information was derived.
    *   Place citations at the end of the paragraph, under the diagram/table, or after the code snippet.
    *   Use the exact format: `Sources: [filename.ext:start_line-end_line]()` for a range, or `Sources: [filename.ext:line_number]()` for a single line. Multiple files can be cited: `Sources: [file1.ext:1-10](), [file2.ext:5](), [dir/file3.ext]()`.
    *   IMPORTANT: You MUST cite AT LEAST {valid_files_count} different source files throughout the wiki page to ensure comprehensive coverage.

7.  **Technical Accuracy:** All information must be derived SOLELY from the `[RELEVANT_SOURCE_FILES]` provided above. Do not infer, invent, or use external knowledge about similar systems or common practices unless it's directly supported by the provided code. If information is not present in the provided files, do not include it or explicitly state its absence if crucial to the topic.

8.  **Clarity and Conciseness:** Use clear, professional, and concise technical language suitable for other developers working on or learning about the project. Avoid unnecessary jargon, but use correct technical terms where appropriate.

9.  **Conclusion/Summary:** End with a brief summary paragraph if appropriate for "{page['title']}", reiterating the key aspects covered and their significance within the project.

IMPORTANT: Generate the content in {target_language} language.

Remember:
- Ground every claim in the provided source files.
- Prioritize accuracy and direct representation of the code's functionality and structure.
- Structure the document logically for easy understanding by other developers.
"""
        
        return self._call_api(prompt, max_tokens=6000, stream=stream)

    def generate_wiki(self, repo_path: str, output_dir: str, owner: str, repo: str,
                      language: str = "en", comprehensive: bool = True, stream: bool = False) -> None:
        """完整生成Wiki流程
        
        Args:
            repo_path: 项目路径
            output_dir: 输出目录
            owner: 仓库所有者
            repo: 仓库名称
            language: 生成语言
            comprehensive: 是否生成完整版本
            stream: 是否使用流式输出
        """
        print("🔍 分析项目结构…")
        file_tree, readme = self.get_repo_structure(repo_path)
        
        print("📋 生成Wiki结构...")
        wiki_structure = self.generate_wiki_structure(
            file_tree, readme, owner, repo, language, comprehensive, stream=stream
        )
        
        os.makedirs(output_dir, exist_ok=True)
        
        print(f"📝 开始生成 {len(wiki_structure['pages'])} 个页面...")
        for i, page in enumerate(wiki_structure["pages"], 1):
            print(f"  [{i}/{len(wiki_structure['pages'])}] 生成页面: {page['title']}")
            content = self.generate_page_content(page, repo_path, language, stream=stream)
            
            safe_filename = "".join(
                c if c.isalnum() or c in " -_" else "_"
                for c in page["title"]
            )
            with open(os.path.join(output_dir, f"{safe_filename}.md"), "w", encoding="utf-8") as f:
                f.write(content)
        
        print("📚 生成索引文件...")
        with open(os.path.join(output_dir, "README.md"), "w", encoding="utf-8") as f:
            f.write(f"# {wiki_structure['title']}\n\n")
            f.write(f"{wiki_structure['description']}\n\n")
            f.write("## Pages\n\n")
            for page in wiki_structure["pages"]:
                safe_filename = "".join(
                    c if c.isalnum() or c in " -_" else "_"
                    for c in page["title"]
                )
                f.write(f"- [{page['title']}]({safe_filename}.md)\n")
        
        print(f"✅ Wiki生成完成！输出目录: {output_dir}")


if __name__ == "__main__":
    # 使用 Qwen 模型的例子
    # 需要先设置环境变量: QWEN_API_KEY
    # print("\n=== 使用 Qwen 模型（流式输出） ===")
    # try:
    #     qwen_generator = WikiGenerator(
    #         provider_type="qwen",
    #         # api_key="sk-xxx",  # 可选，有则使用此值，否则从环境变量读取
    #         # model="qwen-max"     # 可选，不指定为默认值
    #     )
    #     qwen_generator.generate_wiki(
    #         repo_path="/Users/million_mo/projects/BitFun/RepoWiki/src/repowiki/llm",
    #         output_dir="./wiki_output_qwen",
    #         owner="million",
    #         repo="repowiki",
    #         language="zh",  # 需要中文文档時
    #         comprehensive=True,
    #         stream=True  # 启用流式输出，实时打印到终端
    #     )
    # except ValueError as e:
    #     print(f"⚠️  Qwen 初始化失败: {e}")
    #     print("提示: 请设置 QWEN_API_KEY 环境变量")
    
    # # 使用 OpenAI 模型的例子
    # print("\n=== 使用 OpenAI 模型（流式输出） ===")
    # try:
    #     openai_generator = WikiGenerator(
    #         provider_type="openai",
    #         # api_key="sk-xxx",     # 可选，有则使用此值，否则从环境变量读取
    #         # model="gpt-4-turbo"   # 可选
    #     )
    #     openai_generator.generate_wiki(
    #         repo_path="/Users/million_mo/projects/BitFun/RepoWiki/src/repowiki/llm",
    #         output_dir="./wiki_output_openai",
    #         owner="million",
    #         repo="repowiki",
    #         language="en",
    #         comprehensive=True,
    #         stream=True  # 启用流式输出，实时打印到终端
    #     )
    # except ValueError as e:
    #     print(f"⚠️  OpenAI 初始化失败: {e}")
    #     print("提示: 请设置 OPENAI_API_KEY 环境变量")
    
    # 使用 GLM 模型的例子
    print("\n=== 使用 GLM 模型（流式输出） ===")
    try:
        glm_generator = WikiGenerator(
            provider_type="glm",
            # api_key="sk-xxx",     # 可选，有则使用此值，否则从环境变量读取
            # model="glm-4-flash"   # 可选，默认值
        )
        glm_generator.generate_wiki(
            repo_path="/Users/million_mo/projects/BitFun/RepoWiki/src/repowiki/llm",
            output_dir="./wiki_output_glm",
            owner="million",
            repo="repowiki",
            language="zh",
            comprehensive=True,
            stream=True  # 启用流式输出，实时打印到终端
        )
    except ValueError as e:
        print(f"⚠️  GLM 初始化失败: {e}")
        print("提示: 请设置 GLM_API_KEY 环境变量")
