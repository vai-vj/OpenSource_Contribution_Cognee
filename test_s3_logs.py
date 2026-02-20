import logging
import asyncio
import sys
from cognee.modules.ingestion.data_types.S3BinaryData import S3BinaryData

# Configure logging to output to console with a specific format
logging.basicConfig(
    level=logging.DEBUG,
    format='%(levelname)s:%(name)s:%(message)s',
    stream=sys.stdout
)

async def test_s3_logging():
    s3_data = S3BinaryData(s3_path="s3://fake_bucket/file.txt")
    print("\n Starting Test \n")
    try:
        await s3_data.ensure_metadata()
    except Exception:
        print("\n Testing Completed! (Expected Error) ")

if __name__ == "__main__":
    asyncio.run(test_s3_logging())