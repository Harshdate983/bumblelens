import markdown
from xhtml2pdf import pisa
import os

# Read the markdown SRS
md_path = r"C:\Users\dateh\Desktop_Local\emotion app\SRS_Face_Emotion_Detection_System.md"
pdf_path = r"C:\Users\dateh\Desktop_Local\emotion app\SRS_Face_Emotion_Detection_System.pdf"

with open(md_path, "r", encoding="utf-8") as f:
    md_content = f.read()

# Convert markdown to HTML
html_body = markdown.markdown(md_content, extensions=["tables", "fenced_code", "attr_list"])

# Wrap in styled HTML for good PDF rendering
html_doc = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
@page {{
    size: A4;
    margin: 2cm 1.8cm 2cm 1.8cm;
    @bottom-center {{
        content: "Page " counter(page) " of " counter(pages);
        font-size: 8pt;
        color: #666;
    }}
}}
body {{
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    font-size: 9.5pt;
    line-height: 1.45;
    color: #1a1a1a;
}}
h1 {{
    font-size: 20pt;
    color: #1f2937;
    border-bottom: 3px solid #2563eb;
    padding-bottom: 8px;
    margin-bottom: 20px;
}}
h2 {{
    font-size: 15pt;
    color: #2563eb;
    margin-top: 24px;
    margin-bottom: 12px;
    border-bottom: 1.5px solid #d1d5db;
    padding-bottom: 4px;
}}
h3 {{
    font-size: 11.5pt;
    color: #374151;
    margin-top: 18px;
    margin-bottom: 8px;
}}
table {{
    border-collapse: collapse;
    width: 100%;
    margin: 10px 0 18px 0;
    font-size: 8.5pt;
}}
th {{
    background-color: #1f2937;
    color: #ffffff;
    padding: 6px 8px;
    text-align: left;
    border: 1px solid #1f2937;
}}
td {{
    padding: 5px 8px;
    border: 1px solid #d1d5db;
    vertical-align: top;
}}
tr:nth-child(even) {{
    background-color: #f3f4f6;
}}
code {{
    background-color: #f3f4f6;
    padding: 1px 4px;
    border-radius: 3px;
    font-family: Consolas, monospace;
    font-size: 8.5pt;
}}
pre {{
    background-color: #f3f4f6;
    padding: 10px;
    border-radius: 5px;
    overflow-x: auto;
    font-size: 8pt;
}}
.meta {{ font-size: 10pt; color: #4b5563; margin-bottom: 16px; }}
.meta-row {{ margin-bottom: 4px; }}
ul, ol {{ margin-top: 6px; margin-bottom: 14px; }}
li {{ margin-bottom: 3px; }}
.blockquote-ish {{ border-left: 3px solid #2563eb; padding-left: 12px; margin: 12px 0; color: #4b5563; font-style: italic; }}
.page-break {{ page-break-before: always; }}
</style>
</head>
<body>
<div class="meta">
<div class="meta-row"><strong>Project Version:</strong> 1.0</div>
<div class="meta-row"><strong>Date:</strong> December 2026</div>
<div class="meta-row"><strong>Author:</strong> Portfolio Project</div>
<div class="meta-row"><strong>Status:</strong> Draft for Development</div>
</div>
{html_body}
</body>
</html>"""

# Convert HTML to PDF
with open(pdf_path, "wb") as pdf_file:
    pisa_status = pisa.CreatePDF(html_doc.encode("utf-8"), dest=pdf_file)

if pisa_status.err:
    print(f"PDF generated with {pisa_status.err} warnings/errors")
else:
    print("PDF generated successfully")

print("Output:", pdf_path)
print("Exists:", os.path.exists(pdf_path))
print("Size:", os.path.getsize(pdf_path), "bytes")
