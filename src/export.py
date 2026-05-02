"""S3 export — STRETCH GOAL.

Exports the drafted letter as Markdown to S3 with a 24-hour presigned URL.
Strengthens "AWS used meaningfully" beyond Bedrock.

Only ship if H+3:30 has slack.
"""

from __future__ import annotations

import boto3

from src.config import Config


def export_letter_to_s3(case_id: str, letter: str) -> str:
    """Upload the letter to S3 and return a 24-hour presigned URL."""
    cfg = Config.load()
    if not cfg.s3_bucket:
        raise RuntimeError("S3_BUCKET must be set in .env to use export.")

    s3 = boto3.client("s3", region_name=cfg.s3_region)
    key = f"letters/{case_id}.md"

    s3.put_object(
        Bucket=cfg.s3_bucket,
        Key=key,
        Body=letter.encode("utf-8"),
        ContentType="text/markdown; charset=utf-8",
    )

    url = s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": cfg.s3_bucket, "Key": key},
        ExpiresIn=86_400,  # 24 hours
    )
    return url
