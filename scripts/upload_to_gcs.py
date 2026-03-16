"""
Upload crop knowledge base and disease docs to GCS.

Usage:
    python scripts/upload_to_gcs.py --bucket farm-kb --knowledge-dir ./knowledge_base
"""

import argparse
import os
from google.cloud import storage


def upload_directory(bucket, local_dir, gcs_prefix):
    """Recursively upload a local directory to GCS."""
    count = 0
    for root, dirs, files in os.walk(local_dir):
        for filename in files:
            local_path = os.path.join(root, filename)
            relative_path = os.path.relpath(local_path, local_dir)
            gcs_path = f"{gcs_prefix}/{relative_path}"

            blob = bucket.blob(gcs_path)
            blob.upload_from_filename(local_path)
            count += 1
            print(f"  Uploaded: gs://{bucket.name}/{gcs_path}")

    return count


def main():
    parser = argparse.ArgumentParser(description="Upload knowledge base to GCS")
    parser.add_argument("--bucket", required=True, help="GCS bucket name")
    parser.add_argument("--knowledge-dir", default="./knowledge_base",
                        help="Local knowledge base directory")
    parser.add_argument("--project", default=None, help="GCP project ID")
    args = parser.parse_args()

    client = storage.Client(project=args.project)

    try:
        bucket = client.get_bucket(args.bucket)
        print(f"Using existing bucket: {args.bucket}")
    except Exception:
        bucket = client.create_bucket(args.bucket, location="us-central1")
        print(f"Created bucket: {args.bucket}")

    crop_dir = os.path.join(args.knowledge_dir, "crop")
    if os.path.exists(crop_dir):
        print(f"\nUploading crop knowledge from {crop_dir}...")
        n = upload_directory(bucket, crop_dir, "crop")
        print(f"  -> {n} files uploaded\n")
    else:
        print(f"WARNING: {crop_dir} not found. Skipping crop docs.")

    disease_dir = os.path.join(args.knowledge_dir, "disease")
    if not os.path.exists(disease_dir):
        disease_dir = os.path.join(os.path.dirname(args.knowledge_dir), "disease")

    if os.path.exists(disease_dir):
        print(f"Uploading disease knowledge from {disease_dir}...")
        n = upload_directory(bucket, disease_dir, "disease")
        print(f"  -> {n} files uploaded\n")
    else:
        print(f"WARNING: {disease_dir} not found. Skipping disease docs.")

    print("Done!")


if __name__ == "__main__":
    main()
