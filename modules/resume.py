from pypdf import PdfReader


def extract_resume_text(uploaded_file):
    """Reads all pages of a PDF and returns the text."""
    reader = PdfReader(uploaded_file)
    text = ""
    for page in reader.pages:
        text += (page.extract_text() or "") + "\n"
    return text[:6000]  # limit the size to keep prompts small