import os
import sys
import zipfile
import requests
import io
import re
import logging
from typing import List, Dict, Any

# Ensure backend directory is in python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.app.services.vector_service import vector_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("ingest")

REPO_ZIP_URLS = [
    "https://github.com/ChatPRD/lennys-podcast-transcripts/archive/refs/heads/main.zip",
    "https://github.com/ChatPRD/lennys-podcast-transcripts/archive/refs/heads/master.zip"
]

def download_and_extract_transcripts(temp_dir: str) -> List[Dict[str, Any]]:
    """
    Downloads the transcript repository as a ZIP archive and returns a list of file dictionaries with content.
    """
    os.makedirs(temp_dir, exist_ok=True)
    zip_content = None
    
    for url in REPO_ZIP_URLS:
        try:
            logger.info(f"Downloading transcripts from {url}...")
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                zip_content = response.content
                logger.info("Successfully downloaded zip file.")
                break
            else:
                logger.warning(f"Failed to download from {url}. Status code: {response.status_code}")
        except Exception as e:
            logger.warning(f"Error downloading from {url}: {e}")
            
    if not zip_content:
        raise Exception("Could not download transcripts repository from any of the branch locations.")
        
    documents = []
    
    with zipfile.ZipFile(io.BytesIO(zip_content)) as zip_ref:
        all_files = [
            f for f in zip_ref.infolist()
            if (f.filename.endswith(".txt") or f.filename.endswith(".md")) and not f.is_dir()
        ]
        
        # Priority list of keywords in filename to include for testing
        priority_keywords = [
            "andrew-chen", "growth", "product-led", "loops", "acquisition",
            "index", "summary", "lesson", "mentorship", "metrics"
        ]
        
        # Separate files into priority and others
        priority_files = []
        other_files = []
        for file_info in all_files:
            filename = os.path.basename(file_info.filename).lower()
            if filename in ["readme.md", "license", "contributing.md"]:
                continue
            if any(kw in filename for kw in priority_keywords):
                priority_files.append(file_info)
            else:
                other_files.append(file_info)
                
        # Limit total files processed to 25 to optimize local CPU embedding runtimes
        files_to_process = (priority_files + other_files)[:25]
        
        for file_info in files_to_process:
            filename = os.path.basename(file_info.filename)
            try:
                content = zip_ref.read(file_info.filename).decode("utf-8", errors="ignore")
                if len(content.strip()) > 100: # only keep files that have actual content
                    # Get a clean episode name from path
                    parts = file_info.filename.split("/")
                    episode_name = parts[-1] if parts else filename
                    episode_name = re.sub(r"\.txt|\.md$", "", episode_name)
                    # Replace hyphens/underscores with spaces for readability
                    episode_name = episode_name.replace("-", " ").replace("_", " ").title()
                    
                    documents.append({
                        "episode_name": episode_name,
                        "original_path": file_info.filename,
                        "content": content
                    })
            except Exception as e:
                logger.error(f"Error reading file {file_info.filename} from zip: {e}")
                
    logger.info(f"Successfully extracted {len(documents)} transcript files (filtered for local CPU performance).")
    return documents

def clean_text(text: str) -> str:
    """
    Clean transcripts text (removing extra whitespace, system headers, etc.)
    """
    # Remove excessive blank lines
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    # Remove extra spaces
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()

def chunk_document(document: Dict[str, Any], chunk_size: int = 1000, overlap: int = 200) -> List[Dict[str, Any]]:
    """
    Chunks a single transcript into overlapping sections.
    """
    cleaned_content = clean_text(document["content"])
    chunks = []
    
    text_length = len(cleaned_content)
    start = 0
    chunk_index = 0
    
    while start < text_length:
        end = start + chunk_size
        
        # If we are not at the end of the text, try to find a natural boundary (newline or period)
        if end < text_length:
            # Look back up to 'overlap' characters for a sentence boundary or newline
            lookback_range = cleaned_content[end - overlap : end]
            boundary_pos = -1
            
            # Prefer paragraph boundary (double newline)
            boundary_pos = lookback_range.rfind("\n\n")
            if boundary_pos != -1:
                end = (end - overlap) + boundary_pos + 2
            else:
                # Prefer sentence boundary (period followed by space/newline)
                boundary_pos = lookback_range.rfind(". ")
                if boundary_pos != -1:
                    end = (end - overlap) + boundary_pos + 2
                else:
                    # Fallback to single newline or space
                    boundary_pos = lookback_range.rfind("\n")
                    if boundary_pos != -1:
                        end = (end - overlap) + boundary_pos + 1
                    else:
                        boundary_pos = lookback_range.rfind(" ")
                        if boundary_pos != -1:
                            end = (end - overlap) + boundary_pos + 1
                            
        # Ensure we always make progress
        if end <= start:
            end = start + chunk_size
            
        chunk_text = cleaned_content[start:end].strip()
        if len(chunk_text) > 50:  # Skip trivial chunks
            chunks.append({
                "id": f"{document['original_path'].replace('/', '_')}_chunk_{chunk_index}",
                "content": chunk_text,
                "metadata": {
                    "episode_name": document["episode_name"],
                    "chunk_index": chunk_index,
                    "source": document["original_path"]
                }
            })
            chunk_index += 1
            
        start = end - overlap
        # Prevent infinite loop if we are at the end
        if start >= text_length or chunk_size <= overlap:
            break
            
    return chunks

def main():
    logger.info("Starting RAG Ingestion Pipeline...")
    temp_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../temp_transcripts"))
    
    try:
        # Step 1: Download transcripts
        transcripts = download_and_extract_transcripts(temp_dir)
        
        if not transcripts:
            logger.error("No transcripts downloaded. Exiting.")
            return
            
        # Step 2: Reset Collection to avoid duplicate entries
        logger.info("Resetting ChromaDB collection...")
        vector_service.reset_collection()
        
        # Step 3: Chunk documents
        all_chunks = []
        logger.info("Chunking transcripts...")
        for doc in transcripts:
            chunks = chunk_document(doc)
            all_chunks.extend(chunks)
            
        logger.info(f"Generated a total of {len(all_chunks)} chunks.")
        
        # Step 4: Batch embed and insert into ChromaDB
        # We ingest in batches of 2000 (Gemini supports up to 2048 contents per request)
        batch_size = 2000
        total_chunks = len(all_chunks)
        
        import time
        logger.info(f"Ingesting chunks in batches of {batch_size}...")
        for i in range(0, total_chunks, batch_size):
            batch = all_chunks[i : i + batch_size]
            ids = [c["id"] for c in batch]
            documents = [c["content"] for c in batch]
            metadatas = [c["metadata"] for c in batch]
            
            try:
                # This will automatically generate embeddings using active embedding service
                vector_service.add_chunks(
                    ids=ids,
                    documents=documents,
                    metadatas=metadatas
                )
                logger.info(f"Ingested chunks {i} to {min(i + batch_size, total_chunks)} of {total_chunks}")
                
                # Only sleep for cloud embedding providers
                from backend.app.services.embedding_service import embedding_service
                prov, _ = embedding_service.get_provider_and_model()
                if prov in ["gemini", "openai"]:
                    time.sleep(0.65)
            except Exception as e:
                logger.error(f"Error ingesting batch starting at index {i}: {e}")
                
        logger.info("RAG Pipeline Ingestion Complete!")
        
    except Exception as e:
        logger.critical(f"RAG Ingestion pipeline failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()
