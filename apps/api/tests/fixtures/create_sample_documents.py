"""
Script to create sample document images for testing verification workflow
"""

import os

from PIL import Image, ImageDraw, ImageFont


def create_sample_cedula_front():
    """Create a sample Dominican cedula front image"""
    # Create a 800x500 image with white background
    img = Image.new("RGB", (800, 500), color="white")
    draw = ImageDraw.Draw(img)

    # Try to use a default font, fallback to basic if not available
    try:
        font_large = ImageFont.truetype("arial.ttf", 24)
        font_medium = ImageFont.truetype("arial.ttf", 18)
        font_small = ImageFont.truetype("arial.ttf", 14)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Draw cedula template
    # Header
    draw.rectangle([0, 0, 800, 80], fill="#1e3a8a")
    draw.text((20, 20), "REPÚBLICA DOMINICANA", fill="white", font=font_large)
    draw.text(
        (20, 45), "CÉDULA DE IDENTIDAD Y ELECTORAL", fill="white", font=font_medium
    )

    # Photo placeholder
    draw.rectangle([50, 120, 200, 300], fill="#e5e7eb", outline="black")
    draw.text((90, 200), "FOTO", fill="black", font=font_medium)

    # Personal information
    draw.text((250, 120), "JUAN CARLOS RODRIGUEZ", fill="black", font=font_large)
    draw.text((250, 160), "Cédula: 001-1234567-8", fill="black", font=font_medium)
    draw.text((250, 190), "Fecha Nac: 15/05/1990", fill="black", font=font_medium)
    draw.text((250, 220), "Lugar Nac: SANTO DOMINGO", fill="black", font=font_medium)
    draw.text((250, 250), "Estado Civil: SOLTERO", fill="black", font=font_medium)
    draw.text((250, 280), "Ocupación: INGENIERO", fill="black", font=font_medium)

    # Signature area
    draw.rectangle([250, 320, 500, 380], fill="#f3f4f6", outline="black")
    draw.text((260, 340), "Firma del Titular", fill="black", font=font_small)

    # Validity
    draw.text((50, 420), "Válida hasta: 15/05/2030", fill="black", font=font_medium)

    return img


def create_sample_cedula_back():
    """Create a sample Dominican cedula back image"""
    img = Image.new("RGB", (800, 500), color="white")
    draw = ImageDraw.Draw(img)

    try:
        font_medium = ImageFont.truetype("arial.ttf", 18)
        font_small = ImageFont.truetype("arial.ttf", 14)
    except:
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Header
    draw.rectangle([0, 0, 800, 60], fill="#1e3a8a")
    draw.text((20, 20), "JUNTA CENTRAL ELECTORAL", fill="white", font=font_medium)

    # Address information
    draw.text((50, 100), "DIRECCIÓN:", fill="black", font=font_medium)
    draw.text((50, 130), "CALLE PRINCIPAL #123", fill="black", font=font_small)
    draw.text((50, 150), "SECTOR PIANTINI", fill="black", font=font_small)
    draw.text((50, 170), "SANTO DOMINGO, D.N.", fill="black", font=font_small)

    # Voting information
    draw.text((50, 220), "COLEGIO ELECTORAL:", fill="black", font=font_medium)
    draw.text(
        (50, 250), "ESCUELA PRIMARIA JUAN PABLO DUARTE", fill="black", font=font_small
    )
    draw.text((50, 270), "MESA: 001", fill="black", font=font_small)

    # Barcode placeholder
    draw.rectangle([50, 350, 400, 400], fill="black")
    for i in range(0, 350, 5):
        if i % 10 == 0:
            draw.rectangle([50 + i, 350, 52 + i, 400], fill="white")

    # Security features text
    draw.text((450, 350), "DOCUMENTO OFICIAL", fill="red", font=font_medium)
    draw.text((450, 380), "NO TRANSFERIBLE", fill="red", font=font_small)

    return img


def create_sample_selfie():
    """Create a sample selfie image"""
    img = Image.new("RGB", (400, 600), color="#f0f0f0")
    draw = ImageDraw.Draw(img)

    try:
        font_medium = ImageFont.truetype("arial.ttf", 18)
    except:
        font_medium = ImageFont.load_default()

    # Draw a simple face representation
    # Head (circle)
    draw.ellipse([100, 150, 300, 350], fill="#fdbcb4", outline="black")

    # Eyes
    draw.ellipse([130, 200, 150, 220], fill="black")
    draw.ellipse([250, 200, 270, 220], fill="black")

    # Nose
    draw.line([200, 230, 200, 260], fill="black", width=2)

    # Mouth
    draw.arc([170, 270, 230, 300], 0, 180, fill="black", width=2)

    # Hair
    draw.ellipse([90, 140, 310, 200], fill="#8b4513", outline="black")

    # Background elements to simulate a real photo
    draw.text((50, 50), "SELFIE PARA VERIFICACIÓN", fill="black", font=font_medium)
    draw.text(
        (50, 500), f"Fecha: {os.path.basename(__file__)}", fill="gray", font=font_medium
    )

    return img


def main():
    """Create all sample documents"""
    # Create fixtures directory if it doesn't exist
    os.makedirs("apps/api/tests/fixtures", exist_ok=True)

    # Create sample documents
    cedula_front = create_sample_cedula_front()
    cedula_front.save("apps/api/tests/fixtures/sample_cedula_front.jpg", "JPEG")

    cedula_back = create_sample_cedula_back()
    cedula_back.save("apps/api/tests/fixtures/sample_cedula_back.jpg", "JPEG")

    selfie = create_sample_selfie()
    selfie.save("apps/api/tests/fixtures/sample_selfie.jpg", "JPEG")

    print("Sample documents created successfully!")
    print("- sample_cedula_front.jpg")
    print("- sample_cedula_back.jpg")
    print("- sample_selfie.jpg")


if __name__ == "__main__":
    main()
