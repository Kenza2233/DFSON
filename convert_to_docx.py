import sys
from pdf2docx import Converter

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python convert_to_docx.py <input_pdf> <output_docx>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    docx_path = sys.argv[2]

    try:
        cv = Converter(pdf_path)
        cv.convert(docx_path, start=0, end=None)
        cv.close()
        print("Conversion to DOCX successful")
        sys.exit(0)
    except Exception as e:
        print(f"An error occurred: {e}")
        sys.exit(1)
