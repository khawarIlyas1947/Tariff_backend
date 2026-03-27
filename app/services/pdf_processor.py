from pdf2image import convert_from_path
import pytesseract
from typing import List, Dict, Any

def extract_text_with_boxes(pdf_path: str) -> List[Dict[str, Any]]:
    """
    Extracts text, confidence, and bounding box information from a PDF file.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        A list of dictionaries, where each dictionary represents a recognized word.
    """
    try:
        images = convert_from_path(pdf_path)
    except Exception as e:
        raise IOError(f"Failed to convert PDF to images: {e}")

    all_data = []
    for i, image in enumerate(images):
        try:
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            n_boxes = len(data['level'])
            for j in range(n_boxes):
                if data['text'][j].strip(): # Only add if text is not empty
                    all_data.append({
                        'text': data['text'][j],
                        'confidence': int(data['conf'][j]),
                        'bbox': {
                            'x': data['left'][j],
                            'y': data['top'][j],
                            'w': data['width'][j],
                            'h': data['height'][j]
                        },
                        'page': i + 1
                    })
        except pytesseract.TesseractError as e:
            # Log error but continue processing other pages
            print(f"Tesseract error on page {i+1}: {e}")
            continue
            
    return all_data

def calculate_avg_confidence(extracted_data: List[Dict[str, Any]]) -> float:
    """
    Calculates the average confidence score from extracted text data.
    """
    if not extracted_data:
        return 0.0
    
    total_confidence = sum(item['confidence'] for item in extracted_data if 'confidence' in item)
    word_count = len(extracted_data)
    
    return total_confidence / word_count if word_count > 0 else 0.0

def store_extraction_metadata(job_id: str, extracted_data: List[Dict[str, Any]], avg_confidence: float):
    """
    This is a placeholder function. In a real implementation, this would
    update the JobStatus model in the database with the extracted metadata.
    For example, using an async session:
    
    async with get_db() as db:
        job = await db.get(JobStatus, job_id)
        if job:
            job.extraction_metadata = {
                "avg_confidence": avg_confidence,
                "data": extracted_data
            }
            job.status = 'pending_review' if avg_confidence < 80 else job.status
            job.requires_user_action = True if avg_confidence < 80 else False
            await db.commit()
    """
    print(f"Storing metadata for job {job_id}: avg_confidence={avg_confidence}")
    # This function will be properly implemented within the Celery task.
    pass
