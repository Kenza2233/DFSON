from flask import Flask, render_template, request, send_file, abort
import os
import pdfplumber
import json
import tabula
import xml.etree.ElementTree as ET
import subprocess
import sys

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'

def convert_pdf_to_txt(pdf_path, output_path):
    with pdfplumber.open(pdf_path) as pdf:
        with open(output_path, 'w', encoding='utf-8') as f:
            for page in pdf.pages:
                f.write(page.extract_text() or '')

def convert_pdf_to_json(pdf_path, output_path):
    data = {'pages': []}
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            tables = page.extract_tables()
            page_data = {
                'page_number': i + 1,
                'text': text,
                'tables': tables
            }
            data['pages'].append(page_data)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def convert_pdf_to_docx_subprocess(pdf_path, output_path):
    script_path = 'convert_to_docx.py'
    python_executable = sys.executable
    result = subprocess.run([python_executable, script_path, pdf_path, output_path], capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"Failed to convert to DOCX: {result.stderr}")

def convert_pdf_to_xml(pdf_path, output_path):
    root = ET.Element("Document")
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            page_element = ET.SubElement(root, "Page", number=str(i+1))
            text = page.extract_text()
            text_element = ET.SubElement(page_element, "Text")
            text_element.text = text
    tree = ET.ElementTree(root)
    tree.write(output_path, encoding='utf-8', xml_declaration=True)


def convert_pdf_to_csv(pdf_path, output_path):
    try:
        tabula.convert_into(pdf_path, output_path, output_format="csv", pages='all', stream=True)
    except Exception as e:
        # If tabula fails, create an empty csv or with an error
        with open(output_path, 'w') as f:
            f.write(f"Could not extract tables from PDF: {e}")


def convert_pdf_to_html(pdf_path, output_path):
    with pdfplumber.open(pdf_path) as pdf:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("<!DOCTYPE html><html><head><title>Converted PDF</title></head><body>")
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    f.write(f"<div><pre>{text}</pre></div><hr>")
            f.write("</body></html>")


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/convert', methods=['POST'])
def convert():
    if 'pdf_file' not in request.files:
        return "No file part", 400
    file = request.files['pdf_file']
    if file.filename == '':
        return 'No selected file', 400
    if file and file.filename.endswith('.pdf'):
        filename = file.filename
        pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(pdf_path)

        output_format = request.form.get('output_format')
        base_filename = os.path.splitext(filename)[0]
        output_filename = f"{base_filename}.{output_format}"
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)

        try:
            if output_format == 'txt':
                convert_pdf_to_txt(pdf_path, output_path)
            elif output_format == 'json':
                convert_pdf_to_json(pdf_path, output_path)
            elif output_format == 'docx':
                convert_pdf_to_docx_subprocess(pdf_path, output_path)
            elif output_format == 'xml':
                convert_pdf_to_xml(pdf_path, output_path)
            elif output_format == 'csv':
                convert_pdf_to_csv(pdf_path, output_path)
            elif output_format == 'html':
                convert_pdf_to_html(pdf_path, output_path)
            else:
                return "Invalid format", 400
        except Exception as e:
            return str(e), 500

        if os.path.exists(output_path):
             return send_file(output_path, as_attachment=True)
        else:
            abort(404, description="File not found after conversion.")

    return 'Invalid file format', 400

if __name__ == '__main__':
    for folder in [app.config['UPLOAD_FOLDER'], app.config['OUTPUT_FOLDER']]:
        if not os.path.exists(folder):
            os.makedirs(folder)
    app.run(debug=True)
