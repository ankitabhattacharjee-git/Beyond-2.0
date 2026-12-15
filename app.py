# ============================================================
# BEYOND 2.0 - ALL-IN-ONE CUSTOMIZABLE AI LEARNING ECOSYSTEM
# Full User Customization Across All 7 Modules + Unicode Math PDF
# ============================================================

import os
import json
import re
import time
import base64
import tempfile
import urllib.parse
from html import escape
import gradio as gr
from PIL import Image
from google import genai
from weasyprint import HTML

# ============================================================
# 1. GEMINI CONFIGURATION
# ============================================================

try:
    from google.colab import userdata
    API_KEY = userdata.get("GEMINI_API_KEY")
except Exception:
    API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    API_KEY = "YOUR_API_KEY_HERE"

client = genai.Client(api_key=API_KEY)
MODEL_ID = "gemini-3.5-flash-lite"

LATEX_CONFIG = [
    {"left": "$$", "right": "$$", "display": True},
    {"left": "$", "right": "$", "display": False}
]

LANGUAGES = [
    "English", "বাংলা", "हिन्दी", "اردو",
    "नेपाली", "தமிழ்", "తెలుగు", "मराठी"
]

EXAMS = [
    "JEE Main", "JEE Advanced", "NEET", "CSIR NET", "UPSC",
    "WBJEE", "WBCS", "SSC CGL", "SSC CHSL",
    "Railway RRB NTPC", "Railway Group D", "IBPS Banking",
    "SBI Banking", "NDA", "CUET", "SAT", "IAT (IISER)",
    "Class 10 Board", "Class 12 Board", "Custom Exam"
]

EXAM_PATTERNS = {
    "JEE Main": "JEE Main style Physics, Chemistry and Mathematics with single-correct MCQs and numerical questions.",
    "JEE Advanced": "Challenging JEE Advanced style single-correct, multiple-correct, and numerical questions.",
    "NEET": "NEET style Physics, Chemistry and Biology single-correct MCQs.",
    "CSIR NET": "CSIR NET Part B & Part C analytical and research-level questions.",
    "UPSC": "UPSC Civil Services Prelims General Studies & CSAT objective questions, or Mains descriptive questions.",
    "WBJEE": "WBJEE style Physics, Chemistry and Mathematics MCQs.",
    "WBCS": "WBCS preliminary objective and descriptive practice questions.",
    "SSC CGL": "SSC CGL Quantitative Aptitude, Reasoning, English and General Awareness.",
    "SSC CHSL": "SSC CHSL Quantitative Aptitude, Reasoning, English and General Awareness.",
    "Railway RRB NTPC": "RRB NTPC Mathematics, General Intelligence, Awareness and Reasoning.",
    "Railway Group D": "Railway Group D Mathematics, General Science, Reasoning and Awareness.",
    "IBPS Banking": "IBPS Banking Reasoning, Quantitative Aptitude and English.",
    "SBI Banking": "SBI Banking Reasoning, Quantitative Aptitude and English.",
    "NDA": "NDA Mathematics and General Ability Test questions.",
    "CUET": "CUET subject-based and general test style questions.",
    "SAT": "SAT Digital style Reading/Writing and Math problem-solving questions.",
    "IAT (IISER)": "IISER Aptitude Test (IAT) conceptual Physics, Chemistry, Maths and Biology questions.",
    "Class 10 Board": "School board-style MCQ, short and long-answer questions.",
    "Class 12 Board": "School board-style MCQ, short-answer, long-answer and numerical questions.",
    "Custom Exam": "Follow the user's selected subject, question types, and custom instructions."
}

# ============================================================
# 2. FAST AI & LATEX-SAFE HELPERS
# ============================================================

def fix_latex_escapes(text):
    if not isinstance(text, str):
        return text
    replacements = {
        "\x0crac": "\\frac",
        "\x09heta": "\\theta",
        "\x09imes": "\\times",
        "\x09au": "\\tau",
        "\x09an": "\\tan",
        "\x08eta": "\\beta",
        "\x07lpha": "\\alpha",
        "\x0dho": "\\rho",
        "\x0dightarrow": "\\rightarrow",
        "\x09ext": "\\text"
    }
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    text = text.replace("\\(", "$").replace("\\)", "$")
    text = text.replace("\\[", "$$").replace("\\]", "$$")
    return text

def sanitize_question_obj(q):
    for key in ["question", "solution"]:
        if key in q and isinstance(q[key], str):
            q[key] = fix_latex_escapes(q[key])
    if "options" in q and isinstance(q["options"], list):
        q["options"] = [fix_latex_escapes(opt) for opt in q["options"]]
    if isinstance(q.get("answer"), str):
        q["answer"] = fix_latex_escapes(q["answer"])
    return q


def ask_ai(prompt, image=None, max_tokens=3200, json_mode=False):
    last_error = None
    for attempt in range(3):
        try:
            config = {
                "temperature": 0.28,
                "max_output_tokens": max_tokens
            }
            if json_mode:
                config["response_mime_type"] = "application/json"

            contents = [prompt]
            if image is not None:
                contents.append(image)

            response = client.models.generate_content(
                model=MODEL_ID,
                contents=contents,
                config=config
            )
            return fix_latex_escapes(response.text or "")
        except Exception as error:
            last_error = error
            err_str = str(error)
            if ("503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"Gemini API Error: {type(error).__name__}: {error}")
    raise RuntimeError(f"Gemini API Error: {type(last_error).__name__}: {last_error}")

            
def extract_json(text):
    if not text:
        raise ValueError("The AI returned an empty response.")
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    if start == -1:
        raise ValueError("No JSON object was found in the response.")
    decoder = json.JSONDecoder()
    try:
        data, _ = decoder.raw_decode(cleaned[start:])
        return data
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid or incomplete JSON response: {error}")

def language_rule(language, is_json=False):
    esc = "escape every LaTeX backslash twice (e.g., \\\\frac{a}{b}, \\\\sqrt{x}, \\\\theta)" if is_json else "use standard single backslashes (e.g., \\frac{a}{b}, \\sqrt{x}, \\theta)"
    return (
        f"Write the response in {language}. Keep technical terms accurate. "
        f"Do NOT use \\text{{...}} inside math; write units directly (e.g., 8.31 J/mol K). "
        f"LATEX RULE: Wrap inline math in $...$ and block equations in $$...$$, and {esc}."
    )

def custom_pref_block(extra_pref):
    if extra_pref and str(extra_pref).strip():
        return f"\nUSER'S CUSTOM PREFERENCES & EXTRA REQUESTS (MUST FOLLOW STRICTLY):\n{str(extra_pref).strip()}\n"
    return ""

# ============================================================
# 3. TAB 1: CUSTOMIZABLE TEST SERIES + HTML-TO-PDF SCORECARD
# ============================================================

def generate_exam(
    exam, subject, chapter, mode, count_choice, custom_count,
    question_types, difficulty, language, timer_minutes, negative_marking, extra_pref
):
    try:
        count = int(custom_count or 5) if count_choice == "Custom" else int(count_choice)
        count = max(1, min(count, 25))

        if not question_types:
            raise ValueError("Select at least one question type.")

        pattern = EXAM_PATTERNS.get(exam, EXAM_PATTERNS["Custom Exam"])

        prompt = f"""
You are an expert exam setter. Generate exactly {count} ORIGINAL practice questions (never PYQs).
EXAM: {exam} ({pattern})
SUBJECT: {subject} | CHAPTER: {chapter} | DIFFICULTY: {difficulty}
QUESTION TYPES: {", ".join(question_types)}
{custom_pref_block(extra_pref)}
RULES:
- MCQ: 4 options ("A. ...", "B. ...", "C. ...", "D. ..."), answer is single letter ("A").
- Multiple Select: 4 options, answer is list like ["A", "C"].
- Numerical: answer is a number.
- Short Answer / Long Answer: concise model answer & key marking points.
- Return valid JSON only:
{{"questions": [{{"type": "MCQ", "question": "...", "options": ["A. ...", "B. ...", "C. ...", "D. ..."], "answer": "A", "solution": "...", "marks": 4}}]}}

{language_rule(language, is_json=True)}
"""
        raw = ask_ai(prompt, max_tokens=4500, json_mode=True)
        data = extract_json(raw)
        questions = data.get("questions", [])

        if not isinstance(questions, list) or not questions:
            raise ValueError("The AI did not return a valid question list.")

        questions = [sanitize_question_obj(q) for q in questions[:count]]

        for q in questions:
            for field in ["type", "question", "answer", "solution"]:
                if field not in q:
                    raise ValueError(f"A generated question is missing: {field}")
            q.setdefault("options", [])
            q.setdefault("marks", 4 if exam in ["JEE Main", "JEE Advanced", "NEET"] else 1)

        state = {
            "questions": questions,
            "answers": [""] * len(questions),
            "index": 0,
            "mode": mode,
            "exam": exam,
            "subject": subject,
            "chapter": chapter,
            "language": language,
            "timer_minutes": int(timer_minutes or 0),
            "start_time": time.time(),
            "negative": float(negative_marking or 0)
        }
        q_md, r_upd, m_upd, t_upd, st = render_question(state)
        return q_md, r_upd, m_upd, t_upd, st, "", "", "", gr.update(value=None, visible=False)

    except Exception as error:
        error_message = f"## ⚠️ Test Generation Failed\n\n**Details:** {str(error)}"
        return (
            error_message,
            gr.update(choices=[], value=None, visible=False),
            gr.update(choices=[], value=[], visible=False),
            gr.update(value="", visible=False),
            None, "", "", "", gr.update(value=None, visible=False)
        )

def render_question(state):
    if not state or not state.get("questions"):
        return (
            "No active test.",
            gr.update(choices=[], visible=False),
            gr.update(choices=[], visible=False),
            gr.update(value="", visible=False),
            state
        )

    index = state["index"]
    question = state["questions"][index]
    q_type = question.get("type", "MCQ")
    options = question.get("options", [])

    options_md = ""
    if options:
        options_md = "\n\n**Options:**\n" + "\n".join([f"- {opt}" for opt in options])

    display = (
        f"### 📌 Question {index + 1} of {len(state['questions'])}  |  **[{q_type}]**  |  **+{question.get('marks', 1)} Marks**\n\n"
        f"{question.get('question', '')}"
        f"{options_md}"
    )

    radio_visible = q_type in ["MCQ", "Single Correct"]
    multi_visible = q_type in ["Multiple Select", "Multiple Correct"]
    text_visible = not radio_visible and not multi_visible

    letter_choices = ["A", "B", "C", "D"][:len(options)] if options else ["A", "B", "C", "D"]

    return (
        display,
        gr.update(choices=letter_choices, value=None, visible=radio_visible),
        gr.update(choices=letter_choices, value=[], visible=multi_visible),
        gr.update(value="", visible=text_visible),
        state
    )

def normalize_answer(value):
    val = str(value or "").strip().lower()
    if len(val) > 2 and val[1] == ".":
        val = val[0]
    return val.replace(" ", "")

def compare_answer(user_answer, correct_answer, question_type):
    if isinstance(correct_answer, list):
        user_values = user_answer if isinstance(user_answer, list) else [user_answer]
        return sorted(normalize_answer(v) for v in user_values) == sorted(normalize_answer(v) for v in correct_answer)

    if question_type == "Numerical":
        try:
            u_num = float(str(user_answer).replace(",", ""))
            c_num = float(str(correct_answer).replace(",", ""))
            return abs(u_num - c_num) <= max(0.01, abs(c_num) * 0.005)
        except (ValueError, TypeError):
            return False

    return normalize_answer(user_answer) == normalize_answer(correct_answer)

def save_current_answer(state, radio_answer, multi_answer, text_answer):
    question = state["questions"][state["index"]]
    q_type = question.get("type", "MCQ")
    if q_type in ["MCQ", "Single Correct"]:
        ans = radio_answer or ""
    elif q_type in ["Multiple Select", "Multiple Correct"]:
        ans = multi_answer or []
    else:
        ans = text_answer or ""
    state["answers"][state["index"]] = ans
    return ans

def grade_written(question, student_answer, language):
    prompt = f"""
Evaluate this student's answer concisely.
QUESTION: {question.get("question", "")}
MODEL ANSWER: {question.get("answer", "")}
STUDENT ANSWER: {student_answer}
MAX MARKS: {question.get("marks", 5)}
Return JSON: {{"score": 0, "feedback": "...", "missing_points": "...", "improvement": "..."}}
{language_rule(language, is_json=True)}
"""
    try:
        raw = ask_ai(prompt, max_tokens=700, json_mode=True)
        data = extract_json(raw)
        maximum = float(question.get("marks", 5))
        score = max(0.0, min(float(data.get("score", 0)), maximum))
        return {
            "score": score,
            "maximum": maximum,
            "feedback": fix_latex_escapes(data.get("feedback", "")),
            "missing_points": fix_latex_escapes(data.get("missing_points", "")),
            "improvement": fix_latex_escapes(data.get("improvement", ""))
        }
    except Exception as error:
        return {
            "score": 0,
            "maximum": float(question.get("marks", 5)),
            "feedback": f"Evaluation note: {error}",
            "missing_points": "",
            "improvement": ""
        }

def latex_to_html_math(text):
    s = escape(str(text or ""))
    s = s.replace("$$", "").replace("$", "")
    s = re.sub(r"\\?(?:text|mathrm|mathbf|operatorname)\{([^}]*)\}", r" \1", s)
    for _ in range(3):
        s = re.sub(
            r"\\frac\{([^{}]+)\}\{([^{}]+)\}",
            r'<span class="frac"><span class="num">\1</span><span class="den">\2</span></span>',
            s
        )
    s = re.sub(r"\\sqrt\{([^{}]+)\}", r"√(\1)", s)
    s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"_([a-zA-Z0-9])", r"<sub>\1</sub>", s)
    s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"\^([a-zA-Z0-9\-+])", r"<sup>\1</sup>", s)

    replacements = {
        "\\theta": "θ", "\\alpha": "α", "\\beta": "β",
        "\\gamma": "γ", "\\Delta": "Δ", "\\delta": "δ",
        "\\pi": "π", "\\infty": "∞", "\\eta": "η",
        "\\lambda": "λ", "\\mu": "μ", "\\rho": "ρ",
        "\\omega": "ω", "\\Omega": "Ω", "\\sigma": "σ",
        "\\times": "×", "\\cdot": "·", "\\pm": "±",
        "\\leq": "≤", "\\geq": "≥", "\\neq": "≠",
        "\\approx": "≈", "\\rightarrow": "→", "\\Rightarrow": "⇒",
        "\\ln": "ln", "\\log": "log", "\\sin": "sin",
        "\\cos": "cos", "\\tan": "tan",
        "\\left": "", "\\right": "", "\\": ""
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return s.replace("\n", "<br>")

def build_detailed_pdf(meta, rows):
    safe_exam = re.sub(r"[^a-zA-Z0-9_-]", "_", meta["exam"])
    path = os.path.join(tempfile.gettempdir(), f"Beyond2_Report_{safe_exam}_{int(time.time())}.pdf")

    cards_html = ""
    for item in rows:
        q_html = latex_to_html_math(item["question"])
        opts_html = ""
        if item["options"]:
            opts_list = "".join([f"<li>{latex_to_html_math(o)}</li>" for o in item["options"]])
            opts_html = f'<ul class="opts">{opts_list}</ul>'
        u_html = latex_to_html_math(item["user_ans"])
        c_html = latex_to_html_math(item["correct_ans"])
        sol_html = latex_to_html_math(item["solution"])

        badge_cls = "badge-ok" if "Correct" in item["status"] else ("badge-no" if "Incorrect" in item["status"] else "badge-neu")

        cards_html += f"""
        <div class="q-card">
            <div class="q-head">
                <span>Q{item['num']} &bull; {escape(item['type'])}</span>
                <span class="badge {badge_cls}">{escape(item['status'])} | Marks: {escape(item['marks_awarded'])}</span>
            </div>
            <div class="q-body">{q_html}</div>
            {opts_html}
            <div class="ans-bar">
                <div><strong>Your Answer:</strong> {u_html}</div>
                <div><strong>Correct Answer:</strong> {c_html}</div>
            </div>
            <div class="sol-box">
                <strong>Step-by-Step Solution:</strong><br>{sol_html}
            </div>
        </div>
        """

    full_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        @page {{ size: A4; margin: 14mm; }}
        body {{
            font-family: 'Noto Sans', 'Noto Sans Bengali', 'Lohit Bengali', 'DejaVu Sans', sans-serif;
            color: #0f172a;
            font-size: 10.5pt;
            line-height: 1.55;
        }}
        .header {{
            background: linear-gradient(135deg, #0f172a, #1e3a8a, #065f46);
            color: #ffffff;
            padding: 18px 20px;
            border-radius: 12px;
            margin-bottom: 14px;
        }}
        .header h1 {{ margin: 0 0 4px 0; font-size: 18pt; }}
        .header p {{ margin: 0; font-size: 9.5pt; color: #e2e8f0; }}
        table.summary {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 16px;
            font-size: 9.8pt;
        }}
        table.summary td {{
            border: 1px solid #cbd5e1;
            padding: 7px 10px;
        }}
        table.summary td.lbl {{
            background: #e0e7ff;
            font-weight: bold;
            color: #1e3a8a;
            width: 18%;
        }}
        .sec-title {{
            font-size: 12pt;
            font-weight: bold;
            color: #065f46;
            border-bottom: 2px solid #10b981;
            padding-bottom: 4px;
            margin-bottom: 12px;
        }}
        .q-card {{
            border: 1px solid #cbd5e1;
            border-left: 4px solid #1e3a8a;
            border-radius: 8px;
            padding: 11px 13px;
            margin-bottom: 12px;
            page-break-inside: avoid;
        }}
        .q-head {{
            display: flex;
            justify-content: space-between;
            font-weight: bold;
            color: #1e3a8a;
            margin-bottom: 6px;
            font-size: 10pt;
        }}
        .badge {{
            padding: 2px 8px;
            border-radius: 6px;
            font-size: 9pt;
        }}
        .badge-ok {{ background: #dcfce7; color: #166534; }}
        .badge-no {{ background: #fee2e2; color: #991b1b; }}
        .badge-neu {{ background: #f1f5f9; color: #334155; }}
        .q-body {{ font-weight: 600; margin-bottom: 6px; }}
        ul.opts {{ margin: 4px 0 8px 18px; padding: 0; }}
        ul.opts li {{ margin-bottom: 2px; }}
        .ans-bar {{
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            padding: 6px 10px;
            border-radius: 6px;
            margin-bottom: 6px;
            font-size: 9.8pt;
        }}
        .sol-box {{
            background: #f0fdf4;
            border-left: 3px solid #16a34a;
            padding: 7px 10px;
            border-radius: 6px;
            font-size: 9.8pt;
        }}
        .frac {{
            display: inline-block;
            vertical-align: middle;
            text-align: center;
            font-size: 0.88em;
            margin: 0 2px;
        }}
        .frac > span {{ display: block; padding: 0 3px; }}
        .frac span.num {{ border-bottom: 1px solid #0f172a; }}
    </style>
    </head>
    <body>
        <div class="header">
            <h1>BEYOND 2.0 — Official Examination Report & Scorecard</h1>
            <p>AI-Powered All-India Test Series &bull; Complete Solutions & Performance Analytics</p>
        </div>
        <table class="summary">
            <tr>
                <td class="lbl">Exam</td><td>{escape(meta['exam'])}</td>
                <td class="lbl">Subject</td><td>{escape(meta['subject'])}</td>
            </tr>
            <tr>
                <td class="lbl">Chapter</td><td>{escape(meta['chapter'])}</td>
                <td class="lbl">Mode</td><td>{escape(meta['mode'])}</td>
                        </tr>
            <tr>
                <td class="lbl">Score</td><td><b>{escape(str(meta['score']))} / {escape(str(meta['total']))} ({escape(str(meta['accuracy']))}%)</b></td>
                <td class="lbl">Date</td><td>{escape(meta['date'])}</td>
            </tr>
        </table>
        <div class="sec-title">Detailed Question-by-Question Analysis</div>
        {cards_html}
    </body>
    </html>
    """
    HTML(string=full_html).write_pdf(path)
    return path


# ==========================================
# 4. NAVIGATION, SUBMISSION & AI NOTES
# ==========================================
def move_question(state, radio_ans, multi_ans, text_ans, step):
    if not state or not state.get("questions"):
        return render_question(state)
    save_current_answer(state, radio_ans, multi_ans, text_ans)
    total = len(state["questions"])
    state["index"] = max(0, min(total - 1, state["index"] + step))
    return render_question(state)


def submit_exam(state, radio_ans, multi_ans, text_ans):
    if not state or not state.get("questions"):
        return "⚠️ No active test found. Please generate a test first.", None
    save_current_answer(state, radio_ans, multi_ans, text_ans)

    questions = state["questions"]
    answers = state["answers"]
    neg_mark = float(state.get("negative", 0.25))
    language = state.get("language", "English")

    total_marks = 0.0
    obtained_marks = 0.0
    rows = []

    for idx, q in enumerate(questions):
        u_ans = answers[idx] if idx < len(answers) else ""
        c_ans = q.get("answer", "")
        q_type = q.get("type", "MCQ")
        max_m = float(q.get("marks", 4 if q_type in ["MCQ", "Single Correct", "Multiple Select", "Numerical"] else 5))
        total_marks += max_m

        is_empty = (u_ans == "" or u_ans == [] or u_ans is None)
        if is_empty:
            status = "Unattempted"
            awarded = 0.0
        elif q_type in ["Short Answer", "Long Answer", "Descriptive"]:
            graded = grade_written(q, str(u_ans), language=language)
            awarded = float(graded.get("score", 0))
            status = "Correct" if awarded >= max_m * 0.6 else ("Partial" if awarded > 0 else "Incorrect")
        else:
            if compare_answer(u_ans, c_ans, q_type):
                status = "Correct"
                awarded = max_m
            else:
                status = "Incorrect"
                awarded = -round(max_m * neg_mark, 2)

        obtained_marks += awarded
        rows.append({
            "num": idx + 1,
            "type": q_type,
            "question": q.get("question", ""),
            "options": q.get("options", []),
            "user_ans": ", ".join(u_ans) if isinstance(u_ans, list) else (str(u_ans) if not is_empty else "Not Attempted"),
            "correct_ans": ", ".join(c_ans) if isinstance(c_ans, list) else str(c_ans),
            "solution": q.get("solution", ""),
            "status": status,
            "marks_awarded": f"{awarded:+.2f} / {max_m:.0f}"
        })

    obtained_marks = round(obtained_marks, 2)
    accuracy = round(max(0.0, (obtained_marks / total_marks) * 100), 1) if total_marks > 0 else 0.0

    meta = {
        "exam": state.get("exam", "Exam"),
        "subject": state.get("subject", "Subject"),
        "chapter": state.get("chapter", "Chapter"),
        "mode": state.get("mode", "Practice Mode"),
        "score": obtained_marks,
        "total": round(total_marks, 2),
        "accuracy": accuracy,
        "date": time.strftime("%d %b %Y, %I:%M %p")
    }
    pdf_path = build_detailed_pdf(meta, rows)

    summary_md = (
        f"## 🎯 Exam Scorecard: {obtained_marks} / {round(total_marks, 2)} ({accuracy}%)\n"
        f"- **Exam:** {meta['exam']} | **Subject:** {meta['subject']} | **Chapter:** {meta['chapter']}\n"
        f"- **Questions Attempted:** {sum(1 for a in answers if a not in ['', [], None])} / {len(questions)}\n\n"
        f"📥 **Download your complete solution & analytics PDF report below!**"
    )
    return summary_md, pdf_path


def generate_study_notes(exam, subject, chapter, style, language, extra_pref):
    if not subject or not chapter:
        return "⚠️ Please enter both **Subject** and **Chapter / Topic**."
    prompt = (
        f"Create comprehensive, structured {style} study notes for {exam} preparation.\n"
        f"Subject: {subject}\nChapter: {chapter}\n"
        f"{language_rule(language, is_json=False)}\n"
        f"{custom_pref_block(extra_pref)}"
    )
    return ask_ai(prompt, max_tokens=3200, json_mode=False)


# ==========================================
# 5. GRADIO USER INTERFACE
# ==========================================
with gr.Blocks(title="BEYOND 2.0 — AI Student Support Ecosystem", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🚀 BEYOND 2.0 — AI-Powered Student Support Ecosystem")
    gr.Markdown("Customizable All-India Test Series • Interactive Question Navigator • Detailed PDF Scorecard • AI Study Notes")

    with gr.Tabs():
        with gr.Tab("📝 Customizable Test Series"):
            with gr.Row():
                e_exam = gr.Dropdown(["JEE Mains", "JEE Advanced", "NEET", "WBCHSE Class 11", "Class 12 Board", "Custom Exam"], value="JEE Mains", label="Target Exam")
                e_sub = gr.Textbox(label="Subject", placeholder="e.g., Physics")
                e_chap = gr.Textbox(label="Chapter / Topic", placeholder="e.g., Rotational Motion")
            with gr.Row():
                e_mode = gr.Radio(["Practice Mode", "Strict Exam Mode"], value="Practice Mode", label="Exam Mode")
                e_count = gr.Slider(1, 20, value=5, step=1, label="Number of Questions")
                e_diff = gr.Dropdown(["Easy", "Moderate", "Hard", "Mixed (Exam Level)"], value="Mixed (Exam Level)", label="Difficulty")
            with gr.Row():
                e_types = gr.CheckboxGroup(["MCQ", "Multiple Select", "Numerical", "Short Answer"], value=["MCQ"], label="Question Types")
                e_lang = gr.Dropdown(["English", "Bengali", "Hindi"], value="English", label="Language")
                e_timer = gr.Number(value=15, label="Timer (Minutes)")
                e_neg = gr.Number(value=0.25, label="Negative Marking Fraction")
            e_pref = gr.Textbox(label="Custom Instructions (Optional)", placeholder="e.g., Focus on conceptual traps and PYQ patterns")
            e_btn = gr.Button("🚀 Generate Custom Test", variant="primary")

            quiz_state = gr.State({})
            q_display = gr.Markdown("Configure your test settings above and click **Generate Custom Test**.")
            radio_ans = gr.Radio(choices=[], label="Select Single Option (MCQ)", visible=False)
            multi_ans = gr.CheckboxGroup(choices=[], label="Select Multiple Options", visible=False)
            text_ans = gr.Textbox(label="Enter Numerical / Written Answer", visible=False)

            with gr.Row():
                prev_btn = gr.Button("⬅️ Previous")
                next_btn = gr.Button("Next ➡️")
                sub_btn = gr.Button("✅ Submit Test & Generate PDF", variant="primary")

            res_md = gr.Markdown()
            pdf_file = gr.File(label="📄 Official Examination Report (PDF)")

            e_btn.click(
                generate_exam,
                inputs=[e_exam, e_sub, e_chap, e_mode, e_count, e_types, e_diff, e_lang, e_timer, e_neg, e_pref],
                outputs=[q_display, radio_ans, multi_ans, text_ans, quiz_state]
            )
            prev_btn.click(
                lambda st, r, m, t: move_question(st, r, m, t, -1),
                inputs=[quiz_state, radio_ans, multi_ans, text_ans],
                outputs=[q_display, radio_ans, multi_ans, text_ans, quiz_state]
            )
            next_btn.click(
                lambda st, r, m, t: move_question(st, r, m, t, 1),
                inputs=[quiz_state, radio_ans, multi_ans, text_ans],
                outputs=[q_display, radio_ans, multi_ans, text_ans, quiz_state]
            )
            sub_btn.click(
                submit_exam,
                inputs=[quiz_state, radio_ans, multi_ans, text_ans],
                outputs=[res_md, pdf_file]
            )

        with gr.Tab("📚 AI Study Notes"):
            with gr.Row():
                n_exam = gr.Dropdown(["JEE Mains", "JEE Advanced", "NEET", "WBCHSE Class 11", "Class 12 Board"], value="JEE Mains", label="Target Exam")
                n_sub = gr.Textbox(label="Subject", placeholder="e.g., Chemistry")
                n_chap = gr.Textbox(label="Chapter / Topic", placeholder="e.g., Chemical Equilibrium")
            with gr.Row():
                n_style = gr.Radio(["Concise Revision", "Deep Conceptual", "Formula & Shortcut Sheet"], value="Concise Revision", label="Note Style")
                n_lang = gr.Dropdown(["English", "Bengali", "Hindi"], value="English", label="Language")
            n_pref = gr.Textbox(label="Custom Focus (Optional)", placeholder="e.g., Include exceptions and solved examples")
            n_btn = gr.Button("✨ Generate Study Notes", variant="primary")
            n_out = gr.Markdown()

            n_btn.click(
                generate_study_notes,
                inputs=[n_exam, n_sub, n_chap, n_style, n_lang, n_pref],
                outputs=n_out
            )

if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 7860))
    )
