
"""
VENARIX AI - Resume Processing Service

Responsibilities:
1. Validate uploaded resume files.
2. Extract text from PDF documents.
3. Extract text from DOCX documents.
4. Extract text from DOC documents.
5. Process documents in memory.
6. Avoid permanently saving resume files on the backend.
"""

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from docx import Document
from legacy_doc import extract_text


# ==========================================
# CONFIGURATION
# ==========================================

ALLOWED_RESUME_EXTENSIONS ={".pdf",".docx",".doc"}

# Maximum uploaded resume size: 5 MB
MAX_RESUME_SIZE_BYTES = 5 * 1024 * 1024

# Maximum number of PDF pages to process
MAX_PDF_PAGES = 50

# ==========================================
# STEP 1: VALIDATE RESUME FILE
# ==========================================

def validate_resume_file(
        filename:str | None,
        content:bytes
)->str:
    """
    Validate the uploaded resume filename,
    file extension and file size.

    Returns:
        File extension: .pdf .docx or .doc

    Raises:
        ValueError: If the file is invalid.
    """
    # Check whether filename exists
    if not filename:
        raise ValueError("Resume filename is required.")

    # Extract file extension
    
    extension = Path(filename).suffix.lower()

    # Check supported file formats

    if extension not in ALLOWED_RESUME_EXTENSIONS:
       raise ValueError("Only PDF , DOCX and DOC resume files are supported.")

    # Check whether uploaded file is empty
    if not content:
        raise ValueError("Uploaded resume file is empty.")
    
    # Check maximum file size
    if(len(content)>MAX_RESUME_SIZE_BYTES):
        raise ValueError("Resume file size cannot exceed 5 MB.")

    return extension


# ==========================================
# STEP 2: EXTRACT TEXT FROM PDF
# ==========================================
def extract_pdf_text(content:bytes)-> str:
    """
    Extract readable text from PDF content
    without permanently saving the PDF.
    """
    try:

        # Create an in-memory PDF file
        pdf_stream = BytesIO(content)

        # Read PDF from memory

        pdf_reader = PdfReader(
            pdf_stream,
            strict=False
        )

        # Check for password-protected PDFs
        if pdf_reader.is_encrypted:
            decrypt_result = pdf_reader.decrypt("")
            if decrypt_result == 0:
                raise ValueError("Password-protected PDFs are not supported.")

        # Validate number of pages
        if len(pdf_reader.pages) > MAX_PDF_PAGES:
            raise ValueError(f"PDF cannot contain more than {MAX_PDF_PAGES} pages.")

        extracted_pages =[]

        # Extract text from each PDF page
        for page in pdf_reader.pages:
            page_text = page.extract_text() or ""

            if page_text.strip():
                extracted_pages.append(page_text.strip())

        # Combine all extracted page content
        extracted_text = "\n\n".join(extracted_pages)

         # Check whether readable text was found
        if not extracted_text.strip():
            raise ValueError("No readable text found in PDF. "
                "The document may be scanned or image-based.")

        return extracted_text.strip()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(
            "Unable to read the PDF file. "
            "Please upload a valid PDF document."
        ) from exc

# ==========================================
# STEP 3: EXTRACT TEXT FROM DOCX
# ==========================================

def extract_docx_text(
        content:bytes
)->str:
    """
    Extract text from DOCX paragraphs and tables
    without permanently saving the document.
    """
    try:
        # Create an in-memory DOCX file
        docx_stream = BytesIO(content)

       # Read the Word document from memory
        document = Document(docx_stream)

        extracted_sections =[]

    

        # Extract paragraphs
        for paragraph in document.paragraphs:
            paragraph_text = paragraph.text.strip()

            if paragraph_text:
                extracted_sections.append(paragraph_text)

        # Extract table content
        for table in document.tables:
            for row in table.rows:
                row_values =[]
                for cells in row.cells:
                    cell_text = cells.text.strip()
                    if cell_text:
                        row_values.append(cell_text)
                if row_values:
                    extracted_sections.append("|".join(row_values))

        # Combine extracted content
        extracted_text ="\n".join(extracted_sections)

        # Check whether readable text was found
        if not extracted_text.strip():
            raise ValueError(
                "No readable text found in DOCX document."
            )

        return extracted_text
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(
             "Unable to read the DOCX file. "
            "Please upload a valid DOCX document."
        ) from exc

# ==========================================
# STEP 4: EXTRACT TEXT FROM DOC
# ==========================================
def extract_doc_text(
        content:bytes
)->str:
    """
    Extract readable text from an older
    Microsoft Word .doc file in memory.
    """
    try:
         # Extract text directly from document bytes
         result =extract_text(content)

         extracted_text = result.text.strip()

         if not extracted_text:
             raise ValueError(
                 "No readable text found in DOC file."
             )
         return extracted_text
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Unable to read the DOC document.") from exc
 
    
# ==========================================
# STEP 5: MAIN RESUME PROCESSING FUNCTION
# ==========================================

def process_resume_file(
        filename:str|None,
        content:bytes
)->str:
    """
    Main service function.

    Validates the uploaded resume and extracts
    text based on its file format.

    Returns:
        Extracted resume text.
    """
    # Validate the uploaded document
    extension = validate_resume_file(filename,content)

    if extension == ".pdf":
        return extract_pdf_text(content)
    elif extension == ".docx":
        return extract_docx_text(content)
    elif extension == ".doc":
        return extract_doc_text(content)
    else:
        raise ValueError("Unsupported resume file format.")
    



    
    


        

        

    

        