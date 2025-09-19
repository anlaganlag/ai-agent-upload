"""
PDF to Image converter utility
"""
import io
from typing import Optional
import logging

logger = logging.getLogger(__name__)


def pdf_to_image_bytes(pdf_content: bytes, page_num: int = 0) -> Optional[bytes]:
    """
    Convert PDF to image bytes using different methods

    Args:
        pdf_content: PDF file content in bytes
        page_num: Page number to convert (0-indexed)

    Returns:
        Image bytes in PNG format or None if conversion fails
    """

    # Method 1: Try using pdf2image (requires poppler)
    try:
        from pdf2image import convert_from_bytes
        from PIL import Image

        # Convert PDF to PIL Image
        images = convert_from_bytes(
            pdf_content,
            dpi=150,
            first_page=page_num + 1,
            last_page=page_num + 1
        )

        if images:
            # Convert PIL Image to bytes
            img_byte_arr = io.BytesIO()
            images[0].save(img_byte_arr, format='PNG')
            img_byte_arr.seek(0)
            logger.info("PDF converted to image using pdf2image")
            return img_byte_arr.read()

    except ImportError:
        logger.warning("pdf2image not available, trying alternative method")
    except Exception as e:
        logger.warning(f"pdf2image conversion failed: {str(e)}")

    # Method 2: Try using PyMuPDF (fitz)
    try:
        import fitz  # PyMuPDF

        # Open PDF from bytes
        pdf_document = fitz.open(stream=pdf_content, filetype="pdf")

        # Get the first page
        page = pdf_document.load_page(page_num)

        # Convert to image
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better quality
        img_data = pix.tobytes("png")

        pdf_document.close()
        logger.info("PDF converted to image using PyMuPDF")
        return img_data

    except ImportError:
        logger.warning("PyMuPDF not available, trying alternative method")
    except Exception as e:
        logger.warning(f"PyMuPDF conversion failed: {str(e)}")

    # Method 3: Simple rendering with PIL (fallback - lower quality)
    try:
        from PIL import Image
        import pdfplumber

        # This is a simplified approach - extract text and create an image
        # This won't preserve exact layout but ensures we have something
        logger.warning("Using fallback method - creating simple text image")

        with pdfplumber.open(io.BytesIO(pdf_content)) as pdf:
            if len(pdf.pages) > page_num:
                page = pdf.pages[page_num]
                text = page.extract_text()

                if text:
                    # Create a simple white image with text
                    img = Image.new('RGB', (800, 1000), color='white')
                    from PIL import ImageDraw

                    draw = ImageDraw.Draw(img)
                    # Note: This requires a font file, using default
                    draw.text((50, 50), text[:3000], fill='black')  # Limit text length

                    # Convert to bytes
                    img_byte_arr = io.BytesIO()
                    img.save(img_byte_arr, format='PNG')
                    img_byte_arr.seek(0)
                    return img_byte_arr.read()

    except Exception as e:
        logger.error(f"Fallback conversion also failed: {str(e)}")

    return None