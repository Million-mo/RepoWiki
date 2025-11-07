import os
import requests
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Optional

class WikiGenerator:
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
        self.api_base = "https://api.openai.com/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def _call_api(self, prompt: str, max_tokens: int = 4000) -> str:
        """调用大模型API"""
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": 0.3
        }
        response = requests.post(self.api_base, json=payload, headers=self.headers)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    def get_repo_structure(self, repo_path: str) -> tuple:
        """获取项目文件树和README内容"""
        file_tree = []
        readme_content = ""
        
        for root, _, files in os.walk(repo_path):
            for file in files:
                file_path = os.path.relpath(os.path.join(root, file), repo_path)
                file_tree.append(file_path)
                
                if file.lower() == "readme.md":
                    with open(os.path.join(root, file), "r", encoding="utf-8") as f:
                        readme_content = f.read()
        
        return "\n".join(file_tree), readme_content

    def generate_wiki_structure(self, file_tree: str, readme: str, owner: str, repo: str, 
                              language: str = "en", comprehensive: bool = True) -> Dict:
        """生成Wiki结构 - 使用完整Prompt"""
        
        # 完整的Wiki结构生成Prompt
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

{self._get_wiki_type_prompt(comprehensive)}

Return your analysis in the following XML format:
<wiki_structure>
  <title>[Overall title for the wiki]</title>
  <description>[Brief description of the repository]</description>
  {self._get_sections_xml(comprehensive)}
  <pages>
    <page id="page-1">
      <title>[Page title]</title>
      <description>[Brief description of what this page will cover]</description>
      <importance>high|medium|low</importance>
      <relevant_files>
        <file_path>[Path to a relevant file]</file_path>
        <!-- More file paths as needed -->
      </relevant_files>
      <related_pages>
        <related>page-2</related>
        <!-- More related page IDs as needed -->
      </related_pages>
      {self._get_parent_section_xml(comprehensive)}
    </page>
    <!-- More pages as needed -->
  </pages>
</wiki_structure>

IMPORTANT FORMATTING INSTRUCTIONS:
- Return ONLY the valid XML structure specified above
- DO NOT wrap the XML in markdown code blocks (no 
or ```xml)

DO NOT include any explanation text before or after the XML
Ensure the XML is properly formatted and valid
Start directly with <wiki_structure> and end with </wiki_structure>
IMPORTANT:

Create {self._get_page_count(comprehensive)} pages that would make a {self._get_wiki_type(comprehensive)} wiki for this repository
Each page should focus on a specific aspect of the codebase (e.g., architecture, key features, setup)
The relevant_files should be actual files from the repository that would be used to generate that page
Return ONLY valid XML with the structure specified above, with no markdown code block delimiters'''
        response = self._call_api(prompt, max_tokens=3000)
        return self._parse_wiki_structure(response)

        
    def _get_wiki_type_prompt(self, comprehensive: bool) -> str:
        """获取Wiki类型Prompt片段"""
        if comprehensive:
            return """Create a structured wiki with the following main sections:
Overview (general information about the project)
System Architecture (how the system is designed)
Overview (general information about the project)
System Architecture (how the system is designed)
Core Features (key functionality)
Data Management/Flow: If applicable, how data is stored, processed, accessed, and managed (e.g., database schema, data pipelines, state management).
Frontend Components (UI elements, if applicable.)
Backend Systems (server-side components)
Model Integration (AI model connections)
Deployment/Infrastructure (how to deploy, what’s the infrastructure like)
Extensibility and Customization: If the project architecture supports it, explain how to extend or customize its functionality (e.g., plugins, theming, custom modules, hooks).
Each section should contain relevant pages. For example, the “Frontend Components” section might include pages for “Home Page”, “Repository Wiki Page”, “Ask Component”, etc."""
        return "Create a concise wiki structure focusing on the most essential aspects of the project."

    def _get_sections_xml(self, comprehensive: bool) -> str:
        """获取章节XML模板"""
        if comprehensive:
            return """
<sections> <section id="section-1"> <title>[Section title]</title> <pages> <page_ref>page-1</page_ref> <page_ref>page-2</page_ref> </pages> <subsections> <section_ref>section-2</section_ref> </subsections> </section> <!-- More sections as needed --> </sections> <rootSections> <rootSection>section-1</rootSection> </rootSections>"""
        else:
            return ""

    def _get_parent_section_xml(self, comprehensive: bool) -> str:
        """获取父章节XML模板"""
        if comprehensive:
            return "<parent_section>section-1</parent_section>"
        else:
            return ""

def _get_page_count(self, comprehensive: bool) -> str:
    """获取页面数量"""
    return "8-12" if comprehensive else "4-6"

def _get_wiki_type(self, comprehensive: bool) -> str:
    """获取Wiki类型"""
    return "comprehensive" if comprehensive else "concise"

def _parse_wiki_structure(self, xml_str: str) -> Dict:
    """解析Wiki结构XML"""
    # 清理XML字符串
    xml_str = xml_str.replace("[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", '')
    
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError as e:
        print(f"XML解析错误: {e}")
        print(f"原始XML: {xml_str[:500]}...")
        raise
    
    pages = []
    pages_elem = root.find("pages")
    if pages_elem is not None:
        for page_elem in pages_elem.findall("page"):
            relevant_files_elem = page_elem.find("relevant_files")
            related_pages_elem = page_elem.find("related_pages")
            
            page = {
                "id": page_elem.get("id"),
                "title": page_elem.find("title").text if page_elem.find("title") is not None else "",
                "description": page_elem.find("description").text if page_elem.find("description") is not None else "",
                "importance": page_elem.find("importance").text if page_elem.find("importance") is not None else "medium",
                "files": [f.text for f in relevant_files_elem.findall("file_path")] if relevant_files_elem is not None else [],
                "related": [r.text for r in related_pages_elem.findall("related")] if related_pages_elem is not None else []
            }
            pages.append(page)
    
    # 解析章节（如果存在）
    sections = []
    root_sections = []
    if comprehensive:
        sections_elem = root.find("sections")
        if sections_elem is not None:
            for section_elem in sections_elem.findall("section"):
                section = {
                    "id": section_elem.get("id"),
                    "title": section_elem.find("title").text if section_elem.find("title") is not None else "",
                    "pages": [p.text for p in section_elem.find("pages").findall("page_ref")] if section_elem.find("pages") is not None else [],
                    "subsections": [s.text for s in section_elem.find("subsections").findall("section_ref")] if section_elem.find("subsections") is not None else []
                }
                sections.append(section)
            
            root_sections_elem = root.find("rootSections")
            if root_sections_elem is not None:
                root_sections = [rs.text for rs in root_sections_elem.findall("rootSection")]
    
    return {
        "title": root.find("title").text if root.find("title") is not None else "Project Wiki",
        "description": root.find("description").text if root.find("description") is not None else "",
        "pages": pages,
        "sections": sections,
        "rootSections": root_sections
    }

def generate_page_content(self, page: Dict, repo_path: str, language: str = "en") -> str:
    """生成单个页面内容 - 使用完整Prompt"""
    
    # 准备文件列表
    file_list = "\n".join(
        f"- [{file_path}]({file_path})" 
        for file_path in page["files"]
    )
    
    # 完整的页面内容生成Prompt
    prompt = f"""
You are an expert technical writer and software architect.
Your task is to generate a comprehensive and accurate technical wiki page in Markdown format about a specific feature, system, or module within a given software project.

You will be given:

The “[WIKI_PAGE_TOPIC]” for the page you need to create.
A list of “[RELEVANT_SOURCE_FILES]” from the project that you MUST use as the sole basis for the content. You have access to the full content of these files. You MUST use AT LEAST 5 relevant source files for comprehensive coverage - if fewer are provided, search for additional related files in the codebase.
CRITICAL STARTING INSTRUCTION:
The very first thing on the page MUST be a `<details>` block listing ALL the `[RELEVANT_SOURCE_FILES]` you used to generate the content. There MUST be AT LEAST 5 source files listed - if fewer were provided, you MUST find additional related files to include.
Format it exactly like this:

<details> <summary>Relevant source files</summary>
Remember, do not provide any acknowledgements, disclaimers, apologies, or any other preface before the `<details>` block. JUST START with the `<details>` block.
The following files were used as context for generating this wiki page:

{file_list}

<!-- Add additional relevant files if fewer than 5 were provided --> </details>
Immediately after the `<details>` block, the main title of the page should be a H1 Markdown heading: `# {page['title']}`.

Based ONLY on the content of the `[RELEVANT_SOURCE_FILES]`:

Introduction: Start with a concise introduction (1-2 paragraphs) explaining the purpose, scope, and high-level overview of “{page['title']}” within the context of the overall project. If relevant, and if information is available in the provided files, link to other potential wiki pages using the format `Link Text`.
Detailed Sections: Break down “{page['title']}” into logical sections using H2 (`##`) and H3 (`###`) Markdown headings. For each section:
Explain the architecture, components, data flow, or logic relevant to the section’s focus, as evidenced in the source files.
Identify key functions, classes, data structures, API endpoints, or configuration elements pertinent to that section.
Mermaid Diagrams:
EXTENSIVELY use Mermaid diagrams (e.g., `flowchart TD`, `sequenceDiagram`, `classDiagram`, `erDiagram`, `graph TD`) to visually represent architectures, flows, relationships, and schemas found in the source files.
Ensure diagrams are accurate and directly derived from information in the `[RELEVANT_SOURCE_FILES]`.
Provide a brief explanation before or after each diagram to give context.
CRITICAL: All diagrams MUST follow strict vertical orientation:
Use “graph TD” (top-down) directive for flow diagrams
NEVER use “graph LR” (left-right)
Maximum node width should be 3-4 words
For sequence diagrams:
Start with “sequenceDiagram” directive on its own line
Define ALL participants at the beginning using “participant” keyword
Optionally specify participant types: actor, boundary, control, entity, database, collections, queue
Use descriptive but concise participant names, or use aliases: “participant A as Alice”
Use the correct Mermaid arrow syntax (8 types available):
-> solid line without arrow (rarely used)
–> dotted line without arrow (rarely used)
->> solid line with arrowhead (most common for requests/calls)
–>> dotted line with arrowhead (most common for responses/returns)
->x solid line with X at end (failed/error message)
–>x dotted line with X at end (failed/error response)
-) solid line with open arrow (async message, fire-and-forget)
–) dotted line with open arrow (async response)
Examples: A->>B: Request, B–>>A: Response, A->xB: Error, A-)B: Async event
Use +/- suffix for activation boxes: A->>+B: Start (activates B), B–>>-A: End (deactivates B)
Group related participants using “box”: box GroupName … end
Use structural elements for complex flows:
loop LoopText … end (for iterations)
alt ConditionText … else … end (for conditionals)
opt OptionalText … end (for optional flows)
par ParallelText … and … end (for parallel actions)
critical CriticalText … option … end (for critical regions)
break BreakText … end (for breaking flows/exceptions)
Add notes for clarification: “Note over A,B: Description”, “Note right of A: Detail”
Use autonumber directive to add sequence numbers to messages
NEVER use flowchart-style labels like A–|label|–>B. Always use a colon for labels: A->>B: My Label
Tables:
Use Markdown tables to summarize information such as:
Key features or components and their descriptions.
API endpoint parameters, types, and descriptions.
Configuration options, their types, and default values.
Data model fields, types, constraints, and descriptions.
Code Snippets (ENTIRELY OPTIONAL):
Include short, relevant code snippets (e.g., Python, Java, JavaScript, SQL, JSON, YAML) directly from the `[RELEVANT_SOURCE_FILES]` to illustrate key implementation details, data structures, or configurations.
Ensure snippets are well-formatted within Markdown code blocks with appropriate language identifiers.
Source Citations (EXTREMELY IMPORTANT):
For EVERY piece of significant information, explanation, diagram, table entry, or code snippet, you MUST cite the specific source file(s) and relevant line numbers from which the information was derived.
Place citations at the end of the paragraph, under the diagram/table, or after the code snippet.
Use the exact format: `Sources: filename.ext:start_line-end_line` for a range, or `Sources: filename.ext:line_number` for a single line. Multiple files can be cited: `Sources: file1.ext:1-10, file2.ext:5, dir/file3.ext` (if the whole file is relevant and line numbers are not applicable or too broad).
If an entire section is overwhelmingly based on one or two files, you can cite them under the section heading in addition to more specific citations within the section.
IMPORTANT: You MUST cite AT LEAST 5 different source files throughout the wiki page to ensure comprehensive coverage.
Technical Accuracy: All information must be derived SOLELY from the `[RELEVANT_SOURCE_FILES]`. Do not infer, invent, or use external knowledge about similar systems or common practices unless it’s directly supported by the provided code. If information is not present in the provided files, do not include it or explicitly state its absence if crucial to the topic.
Clarity and Conciseness: Use clear, professional, and concise technical language suitable for other developers working on or learning about the project. Avoid unnecessary jargon, but use correct technical terms where appropriate.
Conclusion/Summary: End with a brief summary paragraph if appropriate for "{page['title']}", reiterating the key aspects covered and their significance within the project.
IMPORTANT: Generate the content in {language} language.

Remember:

Ground every claim in the provided source files.
Prioritize accuracy and direct representation of the code’s functionality and structure.
Structure the document logically for easy understanding by other developers.
"""
        return self._call_api(prompt, max_tokens=6000)

    def generate_wiki(self, repo_path: str, output_dir: str, owner: str, repo: str, language: str = "en", comprehensive: bool = True):
        """完整生成Wiki流程"""
        print("🔍 分析项目结构…")
        # 1. 获取项目结构
        file_tree, readme = self.get_repo_structure(repo_path)
        
        # 2. 生成Wiki结构
        print("📋 生成Wiki结构...")
        wiki_structure = self.generate_wiki_structure(file_tree, readme, owner, repo, language, comprehensive)
        
        # 3. 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 4. 生成每个页面
        print(f"📝 开始生成 {len(wiki_structure['pages'])} 个页面...")
        for i, page in enumerate(wiki_structure["pages"], 1):
            print(f"  [{i}/{len(wiki_structure['pages'])}] 生成页面: {page['title']}")
            content = self.generate_page_content(page, repo_path, language)
            
            # 保存为Markdown文件
            safe_filename = "".join(c if c.isalnum() or c in " -_" else "_" for c in page["title"])
            with open(os.path.join(output_dir, f"{safe_filename}.md"), "w", encoding="utf-8") as f:
                f.write(content)
        
        # 5. 生成索引文件
        print("📚 生成索引文件...")
        with open(os.path.join(output_dir, "README.md"), "w", encoding="utf-8") as f:
            f.write(f"# {wiki_structure['title']}\n\n")
            f.write(f"{wiki_structure['description']}\n\n")
            f.write("## Pages\n\n")
            for page in wiki_structure["pages"]:
                safe_filename = "".join(c if c.isalnum() or c in " -_" else "_" for c in page["title"])
                f.write(f"- [{page['title']}]({safe_filename}.md)\n")
        
        print(f"✅ Wiki生成完成！输出目录: {output_dir}")

if __name__ == "__main__":
    generator = WikiGenerator(api_key="your-api-key", model="gpt-4")
    generator.generate_wiki(
        repo_path="/path/to/your/project",
        output_dir="./wiki_output",
        owner="your-username",
        repo="your-repo",
        language="en",
        comprehensive=True)