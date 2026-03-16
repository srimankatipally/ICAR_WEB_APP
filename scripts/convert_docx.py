"""
Convert .docx disease documents into .txt + extracted images.

Usage:
    python scripts/convert_docx.py --batch-dir /path/to/docx/ --output ./knowledge_base/disease
"""

import argparse
import os
import re
from pathlib import Path
from docx import Document
from PIL import Image
import io


def convert_docx_to_text_and_images(docx_path, output_dir):
    """Convert a single .docx file to .txt and extract embedded images."""
    doc = Document(docx_path)
    crop_name = Path(docx_path).stem.replace(" ", "-")

    crop_dir = os.path.join(output_dir, crop_name)
    os.makedirs(crop_dir, exist_ok=True)
    images_dir = os.path.join(crop_dir, "images")
    os.makedirs(images_dir, exist_ok=True)

    text_content = []
    for para in doc.paragraphs:
        text_content.append(para.text)

    txt_path = os.path.join(crop_dir, "diseases.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(text_content))
    print(f"  Text: {txt_path}")

    img_count = 0
    for rel in doc.part.rels.values():
        if "image" in rel.reltype:
            img_data = rel.target_part.blob
            ext = rel.target_part.content_type.split("/")[-1]
            if ext == "jpeg":
                ext = "jpg"
            img_count += 1
            img_filename = f"{crop_name}_disease_{img_count:03d}.{ext}"
            img_path = os.path.join(images_dir, img_filename)
            with open(img_path, "wb") as f:
                f.write(img_data)
            print(f"  Image: {img_path}")

    return len(text_content), img_count


def main():
    parser = argparse.ArgumentParser(description="Convert disease .docx to text + images")
    parser.add_argument("--batch-dir", required=True, help="Directory containing .docx files")
    parser.add_argument("--output", default="./knowledge_base/disease",
                        help="Output directory")
    args = parser.parse_args()

    docx_files = list(Path(args.batch_dir).glob("*.docx"))
    print(f"Found {len(docx_files)} .docx files\n")

    for docx_path in sorted(docx_files):
        print(f"Processing: {docx_path.name}")
        paras, imgs = convert_docx_to_text_and_images(str(docx_path), args.output)
        print(f"  -> {paras} paragraphs, {imgs} images\n")

    print("Done!")


if __name__ == "__main__":
    main()
