import os
from typing import Optional
from contextlib import asynccontextmanager
from cognee.infrastructure.files import get_file_metadata, FileMetadata
from cognee.infrastructure.utils import run_sync
from .IngestionData import IngestionData
# Added logging & time
import logging 
import time 

# Module Logger
logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())  # Avoid "No handler found" warnings if not configured by the user

def create_s3_binary_data(s3_path: str, name: Optional[str] = None) -> "S3BinaryData":
    return S3BinaryData(s3_path, name=name)


class S3BinaryData(IngestionData):
    name: Optional[str] = None
    s3_path: str = None
    metadata: Optional[FileMetadata] = None

    def __init__(self, s3_path: str, name: Optional[str] = None):
        self.s3_path = s3_path
        self.name = name

    def get_identifier(self):
        metadata = self.get_metadata()
        return metadata.get("content_hash")

    def get_metadata(self):
        run_sync(self.ensure_metadata())
        return self.metadata

    async def ensure_metadata(self):
        #Ensures metadata is loaded from S3
        #Logs: DEBUG when connecting, INFO when successful, ERROR if retrieval fails
        
        if self.metadata is None:
            from cognee.infrastructure.files.storage.S3FileStorage import S3FileStorage

            file_dir_path = os.path.dirname(self.s3_path)
            file_path = os.path.basename(self.s3_path)
            # file_storage = S3FileStorage(file_dir_path)

            # async with file_storage.open(file_path, "rb") as file:
            #     self.metadata = await get_file_metadata(file)
            
            
            # Debug: Connection for metadata retrieval
            logger.debug("Establishing S3 connection for metadata: path=%s", self.s3_path)
            try:
                start_time = time.perf_counter()
                file_storage = S3FileStorage(file_dir_path)

                async with file_storage.open(file_path, "rb") as file:
                    self.metadata = await get_file_metadata(file)
                
                duration = time.perf_counter() - start_time
                # Info: Successful operation
                logger.info("Successfully fetched metadata for %s (took %.2fs)", file_path, duration)

            except Exception as e:
                # Error: Connection or permission failure
                logger.exception("Failed to fetch S3 metadata for %s: %s", self.s3_path, str(e))
                raise

            if self.metadata.get("name") is None:
                self.metadata["name"] = self.name or file_path

    @asynccontextmanager
    async def get_data(self):
        #Stream file contents from S3
        #Logs: DEBUG when opening stream, WARNING if slow, ERROR if fails
        
        from cognee.infrastructure.files.storage.S3FileStorage import S3FileStorage

        file_dir_path = os.path.dirname(self.s3_path)
        file_path = os.path.basename(self.s3_path)
        # file_storage = S3FileStorage(file_dir_path)

        # async with file_storage.open(file_path, "rb") as file:
        #     yield file

        # Debug: Connection for data retrieval
        logger.debug("Opening S3 stream for file: %s", file_path)
        try:
            start_time = time.perf_counter()
            file_storage = S3FileStorage(file_dir_path)

            async with file_storage.open(file_path, "rb") as file:
                yield file
                
            duration = time.perf_counter() - start_time
            # Warning: Log if the download/stream setup is very slow
            if duration > 2.0: #for threshold of 2 sec
                logger.warning("Slow S3 data access: %s took %.2fs", file_path, duration)
                
        except Exception as e:
            logger.error("Error accessing S3 data at %s: %s", self.s3_path, str(e))
            raise