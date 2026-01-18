#!/usr/bin/env python3
"""
Demo script for document processing functionality.
Shows how the enhanced OCR and validation system works.
"""

import asyncio
import sys
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.document_processing_service import DocumentProcessor
from app.services.ocr_service import process_cedula_ocr, validate_extracted_cedula_data
from app.services.file_upload import assess_image_quality, scan_file_for_security


def create_sample_cedula_image() -> bytes:
    """Create a sample Dominican cédula image for testing."""
    
    # Create a realistic-looking cédula image
    width, height = 1200, 800
    image = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(image)
    
    # Try to use a font, fallback to default if not available
    try:
        font_large = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 36)
        font_medium = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 24)
        font_small = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", 18)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    # Draw header
    draw.text((50, 50), "REPUBLICA DOMINICANA", fill='black', font=font_large)
    draw.text((50, 100), "CEDULA DE IDENTIDAD Y ELECTORAL", fill='black', font=font_medium)
    
    # Draw cédula number
    draw.text((50, 200), "001-1234567-8", fill='black', font=font_large)
    
    # Draw personal information
    draw.text((50, 300), "JUAN CARLOS PEREZ MARTINEZ", fill='black', font=font_medium)
    draw.text((50, 350), "FECHA NACIMIENTO: 15/03/1985", fill='black', font=font_small)
    draw.text((50, 380), "SEXO: M", fill='black', font=font_small)
    draw.text((50, 410), "NACIONALIDAD: DOMINICANA", fill='black', font=font_small)
    draw.text((50, 440), "VENCE: 15/03/2030", fill='black', font=font_small)
    
    # Add some visual elements
    draw.rectangle([width-200, 200, width-50, 350], outline='black', width=2)
    draw.text((width-190, 210), "FOTO", fill='gray', font=font_medium)
    
    # Convert to bytes
    buffer = io.BytesIO()
    image.save(buffer, format='JPEG', quality=95)
    return buffer.getvalue()


def create_sample_selfie_image() -> bytes:
    """Create a sample selfie image for testing."""
    
    width, height = 800, 800
    image = Image.new('RGB', (width, height), color='lightblue')
    draw = ImageDraw.Draw(image)
    
    # Draw a simple face representation
    # Head
    draw.ellipse([200, 150, 600, 550], fill='peachpuff', outline='black', width=2)
    
    # Eyes
    draw.ellipse([280, 250, 320, 290], fill='white', outline='black', width=2)
    draw.ellipse([480, 250, 520, 290], fill='white', outline='black', width=2)
    draw.ellipse([290, 260, 310, 280], fill='black')
    draw.ellipse([490, 260, 510, 280], fill='black')
    
    # Nose
    draw.polygon([(400, 320), (390, 360), (410, 360)], fill='peachpuff', outline='black')
    
    # Mouth
    draw.arc([350, 400, 450, 450], 0, 180, fill='black', width=3)
    
    # Convert to bytes
    buffer = io.BytesIO()
    image.save(buffer, format='JPEG', quality=95)
    return buffer.getvalue()


async def demo_image_quality_assessment():
    """Demonstrate image quality assessment."""
    
    print("\n=== Image Quality Assessment Demo ===")
    
    # Test with good quality image
    good_image = create_sample_cedula_image()
    quality_result = await assess_image_quality(good_image)
    
    print(f"Good Quality Image:")
    print(f"  Overall Score: {quality_result['overall_score']:.2f}")
    print(f"  Is Acceptable: {quality_result['is_acceptable']}")
    print(f"  Issues: {quality_result['issues']}")
    print(f"  Dimensions: {quality_result['metrics'].get('dimensions', 'N/A')}")
    
    # Test with low quality image
    low_quality_image = Image.new('RGB', (300, 200), color='gray')
    buffer = io.BytesIO()
    low_quality_image.save(buffer, format='JPEG', quality=30)
    low_quality_bytes = buffer.getvalue()
    
    quality_result_low = await assess_image_quality(low_quality_bytes)
    
    print(f"\nLow Quality Image:")
    print(f"  Overall Score: {quality_result_low['overall_score']:.2f}")
    print(f"  Is Acceptable: {quality_result_low['is_acceptable']}")
    print(f"  Issues: {quality_result_low['issues']}")
    print(f"  Recommendations: {quality_result_low['recommendations']}")


async def demo_security_scanning():
    """Demonstrate security scanning functionality."""
    
    print("\n=== Security Scanning Demo ===")
    
    # Test with safe image
    safe_image = create_sample_cedula_image()
    scan_result = await scan_file_for_security(safe_image, "cedula.jpg")
    
    print(f"Safe Image Scan:")
    print(f"  Is Safe: {scan_result['is_safe']}")
    print(f"  Threats Detected: {scan_result['threats_detected']}")
    print(f"  File Size: {scan_result['scan_details']['file_size']} bytes")
    
    # Test with suspicious filename
    scan_result_suspicious = await scan_file_for_security(safe_image, "cedula.jpg.exe")
    
    print(f"\nSuspicious Filename Scan:")
    print(f"  Is Safe: {scan_result_suspicious['is_safe']}")
    print(f"  Threats Detected: {scan_result_suspicious['threats_detected']}")
    
    # Test with embedded executable signature
    malicious_content = b"MZ" + safe_image
    scan_result_malicious = await scan_file_for_security(malicious_content, "cedula.jpg")
    
    print(f"\nMalicious Content Scan:")
    print(f"  Is Safe: {scan_result_malicious['is_safe']}")
    print(f"  Threats Detected: {scan_result_malicious['threats_detected']}")


async def demo_ocr_processing():
    """Demonstrate OCR processing functionality."""
    
    print("\n=== OCR Processing Demo ===")
    
    # Create sample cédula image
    cedula_image = create_sample_cedula_image()
    
    # Note: This would normally use AWS Textract, but for demo we'll simulate
    print("Processing cédula image with OCR...")
    print("(Note: This demo simulates OCR results - actual implementation uses AWS Textract)")
    
    # Simulate OCR results
    simulated_ocr_result = {
        "success": True,
        "extracted_text": """REPUBLICA DOMINICANA
CEDULA DE IDENTIDAD Y ELECTORAL
001-1234567-8
JUAN CARLOS PEREZ MARTINEZ
FECHA NACIMIENTO: 15/03/1985
SEXO: M
NACIONALIDAD: DOMINICANA
VENCE: 15/03/2030""",
        "cedula_data": {
            "cedula_number": "00112345678",
            "name": "JUAN CARLOS",
            "surnames": "PEREZ MARTINEZ",
            "birth_date": "1985-03-15T00:00:00",
            "sex": "M",
            "nationality": "Dominicana",
            "expiration_date": "2030-03-15T00:00:00",
            "parsing_confidence": 0.92
        },
        "confidence": 0.94,
        "processing_time_ms": 1500,
        "validation_issues": [],
        "extraction_stats": {
            "lines_extracted": 8,
            "form_fields_found": 0,
            "confidence_scores": [98.5, 97.2, 95.8, 92.3, 89.1, 94.7, 91.2, 88.9]
        }
    }
    
    print(f"OCR Results:")
    print(f"  Success: {simulated_ocr_result['success']}")
    print(f"  Confidence: {simulated_ocr_result['confidence']:.2f}")
    print(f"  Processing Time: {simulated_ocr_result['processing_time_ms']}ms")
    print(f"  Lines Extracted: {simulated_ocr_result['extraction_stats']['lines_extracted']}")
    
    print(f"\nExtracted Cédula Data:")
    cedula_data = simulated_ocr_result['cedula_data']
    print(f"  Cédula Number: {cedula_data['cedula_number']}")
    print(f"  Name: {cedula_data['name']} {cedula_data['surnames']}")
    print(f"  Birth Date: {cedula_data['birth_date']}")
    print(f"  Sex: {cedula_data['sex']}")
    print(f"  Nationality: {cedula_data['nationality']}")
    print(f"  Parsing Confidence: {cedula_data['parsing_confidence']:.2f}")
    
    # Validate extracted data
    validation_issues = validate_extracted_cedula_data(cedula_data)
    print(f"\nValidation Issues: {validation_issues}")


async def demo_document_processing_workflow():
    """Demonstrate the complete document processing workflow."""
    
    print("\n=== Complete Document Processing Workflow Demo ===")
    
    # Step 1: Create sample documents
    print("1. Creating sample documents...")
    cedula_front = create_sample_cedula_image()
    selfie = create_sample_selfie_image()
    
    # Step 2: Security scanning
    print("2. Performing security scans...")
    cedula_scan = await scan_file_for_security(cedula_front, "cedula_front.jpg")
    selfie_scan = await scan_file_for_security(selfie, "selfie.jpg")
    
    print(f"   Cédula scan: {'✓ Safe' if cedula_scan['is_safe'] else '✗ Unsafe'}")
    print(f"   Selfie scan: {'✓ Safe' if selfie_scan['is_safe'] else '✗ Unsafe'}")
    
    # Step 3: Quality assessment
    print("3. Assessing image quality...")
    cedula_quality = await assess_image_quality(cedula_front)
    selfie_quality = await assess_image_quality(selfie)
    
    print(f"   Cédula quality: {cedula_quality['overall_score']:.2f} ({'✓ Acceptable' if cedula_quality['is_acceptable'] else '✗ Poor'})")
    print(f"   Selfie quality: {selfie_quality['overall_score']:.2f} ({'✓ Acceptable' if selfie_quality['is_acceptable'] else '✗ Poor'})")
    
    # Step 4: OCR Processing (simulated)
    print("4. Processing OCR...")
    print("   (Simulated - would use AWS Textract in production)")
    
    # Step 5: Validation
    print("5. Validating extracted data...")
    sample_cedula_data = {
        "cedula_number": "00112345678",
        "name": "JUAN CARLOS",
        "birth_date": "1985-03-15T00:00:00",
        "parsing_confidence": 0.92
    }
    
    validation_issues = validate_extracted_cedula_data(sample_cedula_data)
    print(f"   Validation issues: {len(validation_issues)}")
    for issue in validation_issues:
        print(f"     - {issue}")
    
    # Step 6: Generate processing report
    print("6. Generating processing report...")
    
    processing_results = {
        "quality_check": cedula_quality,
        "ocr_result": {"success": True, "confidence": 0.94},
        "validation_result": {"is_valid": len(validation_issues) == 0, "validation_score": 0.88},
        "face_match_result": {"success": True, "is_match": True, "similarity_score": 0.89}
    }
    
    # Simulate report generation
    overall_confidence = (
        cedula_quality['overall_score'] * 0.2 +
        0.94 * 0.4 +
        0.88 * 0.3 +
        0.89 * 0.1
    )
    
    print(f"   Overall confidence: {overall_confidence:.2f}")
    
    if overall_confidence >= 0.8:
        status = "✓ APPROVED"
    elif overall_confidence >= 0.6:
        status = "⚠ UNDER REVIEW"
    else:
        status = "✗ REJECTED"
    
    print(f"   Recommended status: {status}")
    
    print("\n=== Workflow Complete ===")


async def main():
    """Run all demos."""
    
    print("🔍 Document Processing System Demo")
    print("=" * 50)
    
    try:
        await demo_image_quality_assessment()
        await demo_security_scanning()
        await demo_ocr_processing()
        await demo_document_processing_workflow()
        
        print("\n✅ All demos completed successfully!")
        print("\nKey Features Demonstrated:")
        print("  • Enhanced image quality assessment")
        print("  • Comprehensive security scanning")
        print("  • Advanced OCR processing with validation")
        print("  • Complete document processing workflow")
        print("  • Automated decision making based on confidence scores")
        
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())