from pylatex import Document, Section, Subsection, Command, NoEscape, Tabular, FlushLeft
import re

# 根据 pipeline 类型，选择要显示的字段
PIPELINE_DISPLAY_FIELDS = {
    "reasoning": [
        "user:instruction",
        "user:generated_cot",
        "user:output",
        "user:raw_content",
        "user:golden_answer",
        "user:source",
        "Synth_or_Input",
    ],
    "agentic-rag": [
        "answer_verifiability_feedbacks",
        "downstream_value_feedbacks",
        "downstream_value_grades",
        "sys:raw_data_id",
        "user:answer_alignment_feedbacks",
        "user:answer_alignment_grades",
        "user:answer_verifiability_grades",
        "user:generated_answer",
        "user:generated_prompt",
        "user:generated_question",
        "user:question_quality_feedbacks",
        "user:question_quality_grades",
        "user:text"
    ],
    "knowledge-cleaning": [
        "user:title",
        "user:digest",
        "user:length",
        "user:source_domain",
        "user:raw_content"
    ],
    "text2sql": [
        "user:db_id",
        "user:question",
        "user:SQL",
        "user:prompt",
        "user:cot_reasoning",
        "user:sql_component_difficulty",
        "user:sql_execution_difficulty",
        "user:raw_content",
        "user:golden_sql",
        "user:golden_answer",
    ]
}

# 根据 pipeline 类型，选择要显示的 section 标题
SECTION_TITLE_MAP = {
    "reasoning": "Problem",
    "agentic-rag": "Document",
    "knowledge-cleaning": "Document",
    "text2sql": "Problem",
}

# 根据 pipeline 类型，选择要显示的字段
# def get_display_fields(data: dict, pipeline_type: str):
#     fields = PIPELINE_DISPLAY_FIELDS.get(pipeline_type, list(data.keys()))
#     return {k: data.get(k, "") for k in fields}

def replace_unicode_symbols(text):
    if text is None:
        text = ""
    # 如果 text 不是字符串，则转换为字符串
    if not isinstance(text, str):
        text = str(text)
    replacements = {
        '⇒': r'$\Rightarrow$',
        '≤': r'$\leq$',
        '≥': r'$\geq$',
        '×': r'$\times$',
        '±': r'$\pm$',
        '≠': r'$\neq$',
        '∑': r'$\sum$',
        '∏': r'$\prod$',
        '∈': r'$\in$',
        '∉': r'$\notin$',
        '∪': r'$\cup$',
        '∩': r'$\cap$',
        '∅': r'$\emptyset$',
        '∃': r'$\exists$',
        '∀': r'$\forall$',
        '∞': r'$\infty$',
        '≈': r'$\approx$',
        '≡': r'$\equiv$',
        '→': r'$\rightarrow$',
        '←': r'$\leftarrow$',
        '·': r'$\cdot$',
        '√': r'$\sqrt{}$',
        '⇔': r'$\Leftrightarrow$',
        '✓': r'$\checkmark$',
        '≃': r'$\simeq$',
        '⌊': r'$\lfloor$',
        '⌋': r'$\rfloor$',
        '∠': r'$\angle$',
        '₀': r'$_0$',
        '₁': r'$_1$',
        '₂': r'$_2$',
        '²': r'$^2$',
        '³': r'$^3$',
        '÷': r'$\div$',
        '—': r'--',
        '–': r'-',
        'θ': r'$\theta$',
        'α': r'$\alpha$',
        'β': r'$\beta$',
        'γ': r'$\gamma$',
        'π': r'$\pi$',
        'μ': r'$\mu$',
        'δ': r'$\delta$',
        'λ': r'$\lambda$',
        'Ω': r'$\Omega$',
        'ω': r'$\omega$',
        'Δ': r'$\Delta$',
        '∫': r'$\int$',
        '∂': r'$\partial$',
        '•': '-',
        '’': "'",
        '“': "``",
        '”': "''",
        '…': '...',
        '‐': '-',
        '⁄': '/',
        # 空格类
        '\u2003': ' ',  # EM SPACE
        '\u2002': ' ',  # EN SPACE
        '\u2009': ' ',  # THIN SPACE
        '\u00A0': ' ',  # NO-BREAK SPACE
        '\u202F': ' ',  # NARROW NO-BREAK SPACE
        '\u3000': ' ',  # IDEOGRAPHIC SPACE (全角空格)
        '#': r'\#',  # 兜底
    }

    for k, v in replacements.items():
        text = text.replace(k, v)

    # markdown 粗体
    text = re.sub(r'\*\*([^\*]+)\*\*', r'\\textbf{\1}', text)

    # 金额 $3 -> \$3
    text = re.sub(r'(?<![\\$])\$(\d+(\.\d+)?)', r'\\$\1', text)

    # 去除所有 \textbf{...} 和 \textit{...}
    text = re.sub(r'\\textbf\{([^{}]*)\}', r'\1', text)
    text = re.sub(r'\\textit\{([^{}]*)\}', r'\1', text)
    while re.search(r'\\textbf\{([^{}]*)\}', text):
        text = re.sub(r'\\textbf\{([^{}]*)\}', r'\1', text)
    while re.search(r'\\textit\{([^{}]*)\}', text):
        text = re.sub(r'\\textit\{([^{}]*)\}', r'\1', text)

    # 处理 markdown 标题
    text = replace_markdown_headers(text)

    return text

def add_math_paragraph(doc, text):
    text = replace_unicode_symbols(text)
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        if not line:
            doc.append(NoEscape('\n'))
            continue
        doc.append(NoEscape(line + '\n'))

def add_plain_paragraph(doc, text):
    if text is None:
        text = ""
    lines = str(text).split('\n')
    for line in lines:
        doc.append(line)
        doc.append('\n')

def safe_bold(label, value):
    value = replace_unicode_symbols(str(value))
    return NoEscape(r'\textbf{' + label + '} ' + value + r'\\')

def add_answer_block(doc, answer, source, typ):
    with doc.create(FlushLeft()) as fl:
        with fl.create(Tabular('ll')) as table:
            table.add_row((NoEscape(r'\textbf{Answer:}'), NoEscape(replace_unicode_symbols(str(answer)))))
            table.add_row((NoEscape(r'\textbf{Source:}'), NoEscape(replace_unicode_symbols(str(source)))))
            table.add_row((NoEscape(r'\textbf{Type:}'), NoEscape(r'\textit{' + replace_unicode_symbols(str(typ)) + '}')))

def json2pdf(
    json_data,
    pdf_filename,
    task_name="Math Problems Collection",
    user_prefix="user:",
    sys_prefix="sys:",
    pipeline_type="reasoning_pipeline"
):
    # with open(json_path, 'r', encoding='utf-8') as f:
    #     data = json.load(f)

    geometry_options = {"left": "2cm", "right": "2cm", "top": "2cm", "bottom": "2cm"}
    doc = Document('ctexart', geometry_options=geometry_options)
    doc.packages.append(Command('usepackage', 'amsmath'))
    doc.packages.append(Command('usepackage', 'amssymb'))
    doc.packages.append(Command('usepackage', 'hyperref'))
    doc.packages.append(Command('usepackage', 'xcolor'))
    doc.preamble.append(Command('title', task_name))
    doc.preamble.append(Command('author', 'Auto Generated'))
    doc.preamble.append(Command('date', NoEscape(r'\today')))
    doc.preamble.append(NoEscape(r'''
        \usepackage{xeCJK}
        \setCJKmainfont{SimSun}
        \setCJKsansfont{SimHei}
    '''))
    doc.append(NoEscape(r'\maketitle'))

    display_fields = PIPELINE_DISPLAY_FIELDS.get(pipeline_type, list(json_data[0].keys()) if json_data else [])
    section_title = SECTION_TITLE_MAP.get(pipeline_type, "Problem")
    for idx, item in enumerate(json_data, 1):
        with doc.create(Section(f'{section_title} {idx}', numbering=False)):
            for field in display_fields:
                value = item.get(field, "")
                if not value:
                    continue
                # 字段名美化
                field_label = field.replace("user:", "").replace("sys:", "").replace("_", " ").title()
                with doc.create(Subsection(field_label, numbering=False)):
                    if contains_chinese(value):
                        add_plain_paragraph(doc, value)
                    else:
                        add_math_paragraph(doc, value)
            # 兼容原有答案块
            golden_answer = item.get(f"{user_prefix}golden_answer", '')
            source = item.get(f"{user_prefix}source", '')
            value = item.get(f"Synth_or_Input", '')
            if any([golden_answer, source, value]):
                add_answer_block(doc, golden_answer, source, value)

    # doc.generate_pdf(pdf_filename, clean_tex=False, compiler='xelatex')
    try:
        doc.generate_pdf(pdf_filename, clean_tex=False, compiler='xelatex')
    except Exception as e:
        print(f"[WARN] LaTeX 编译失败: {e}")
        if hasattr(e, 'output'):
            for encoding in ['utf-8', 'latin1', 'gbk']:
                try:
                    print(e.output.decode(encoding))
                    break
                except Exception:
                    continue
        # 不 raise，正常退出

def replace_markdown_headers(text):
    # 5级及以上标题，直接去掉#，加粗
    text = re.sub(r'^\s*#{5,}\s*(.*)', r'\\textbf{\1}', text, flags=re.MULTILINE)
    # 4级标题，转为加粗
    text = re.sub(r'^\s*####\s*(.*)', r'\\textbf{\1}', text, flags=re.MULTILINE)
    # 3级标题
    text = re.sub(r'^\s*###\s*(.*)', r'\\paragraph{\1}', text, flags=re.MULTILINE)
    # 2级标题
    text = re.sub(r'^\s*##\s*(.*)', r'\\subsubsection*{\1}', text, flags=re.MULTILINE)
    # 1级标题
    text = re.sub(r'^\s*#\s*(.*)', r'\\subsection*{\1}', text, flags=re.MULTILINE)
    return text

# 检测文本中是否包含中文内容
def contains_chinese(text):
    if not text:
        return False
    return re.search('[\u4e00-\u9fff]', str(text)) is not None

# if __name__ == '__main__':
#     json2pdf('output_pipeline.json', 'math_problems')