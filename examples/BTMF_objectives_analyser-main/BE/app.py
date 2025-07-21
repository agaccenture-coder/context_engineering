from flask import Flask, request, jsonify
from flask_cors import CORS
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.events import EVENT_JOB_ERROR
from datetime import datetime
import pytz
import os
import logging
from io import BytesIO
import pandas as pd
import json
from typing import Dict, List, Optional
from azure.storage.blob import BlobServiceClient
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings.openai import OpenAIEmbeddings
from langchain.vectorstores.chroma import Chroma
from langchain.chains import ConversationalRetrievalChain
from langchain.chat_models import AzureChatOpenAI
from langchain.prompts import PromptTemplate
import openai
# from dotenv import load_dotenv

# # Load environment variables
# load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Azure Configuration
azure_storage_connection_string = os.environ.get("AZURE_STORAGE_CONNECTION_STRING")
container_name = "btmf-analyser"
embeddings_container_name = "chromadb-embeddings"

# Azure OpenAI Configuration
deployment_name = "hera-gpt-4o"
deployment_embedding = "hera-text-embedding-ada-002"
openai_api_key = os.environ.get("AZURE_OPENAI_KEY")
openai_api_base = os.environ.get("AZURE_OPENAI_ENDPOINT")
openai_api_type = "azure"
openai_api_version = "2023-05-15"

# Initialize Flask app
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})
scheduler = BackgroundScheduler(daemon=True, timezone=pytz.UTC)

# Initialize text splitter
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=100,
    length_function=len
)

class AzureBlobPersistor:
    def __init__(self, connection_string: str, container_name: str):
        self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        self.container_name = container_name
        self.container_client = self.blob_service_client.get_container_client(container_name)
        
        # Create container if it doesn't exist
        if not self.container_client.exists():
            logger.info(f"Creating container: {container_name}")
            self.container_client.create_container()
            logger.info(f"Container created successfully: {container_name}")

    def save(self, collection_name: str, data: Dict):
        blob_name = f"{collection_name}/embeddings.json"
        json_data = json.dumps(data)
        blob_client = self.container_client.get_blob_client(blob_name)
        blob_client.upload_blob(json_data, overwrite=True)
        logger.info(f"Saved data to blob: {blob_name}")

    def load(self, collection_name: str) -> Optional[Dict]:
        blob_name = f"{collection_name}/embeddings.json"
        blob_client = self.container_client.get_blob_client(blob_name)
        try:
            data = blob_client.download_blob().readall()
            logger.info(f"Successfully loaded data from blob: {blob_name}")
            return json.loads(data)
        except Exception as e:
            logger.warning(f"No existing embeddings found for {collection_name}: {str(e)}")
            return None

def get_all_excel_files():
    """Get list of all Excel files in the container."""
    try:
        blob_service_client = BlobServiceClient.from_connection_string(azure_storage_connection_string)
        container_client = blob_service_client.get_container_client(container_name)
        
        excel_files = []
        for blob in container_client.list_blobs():
            if blob.name.endswith(('.xlsx', '.xls')):
                excel_files.append(blob.name)
        
        logger.info(f"Found {len(excel_files)} Excel files: {excel_files}")
        return excel_files
    except Exception as e:
        logger.error(f"Error getting Excel files list: {str(e)}")
        raise

def load_excel_from_blob():
    """Load all Excel files from Azure Blob Storage and convert to structured text."""
    try:
        blob_service_client = BlobServiceClient.from_connection_string(azure_storage_connection_string)
        container_client = blob_service_client.get_container_client(container_name)
        
        excel_files = get_all_excel_files()
        structured_texts = []
        processed_files = []
        failed_files = []
        
        for excel_file in excel_files:
            logger.info(f"Starting to process file: {excel_file}")
            blob_client = container_client.get_blob_client(excel_file)
            blob_data = blob_client.download_blob()
            excel_data = blob_data.readall()
            
            try:
                df = pd.read_excel(BytesIO(excel_data))
                row_count = 0
                
                # Add file source to each row
                for index, row in df.iterrows():
                    row_text = f"Source: {excel_file} | " + " | ".join([f"{col}: {str(val)}" for col, val in row.items()])
                    structured_texts.append(row_text)
                    row_count += 1
                
                processed_files.append({
                    "file": excel_file,
                    "rows_processed": row_count
                })
                logger.info(f"Successfully processed {excel_file} with {row_count} rows")
                    
            except Exception as e:
                failed_files.append({
                    "file": excel_file,
                    "error": str(e)
                })
                logger.error(f"Error processing {excel_file}: {str(e)}")
                continue
        
        logger.info("Processing summary:")
        logger.info(f"Successfully processed files: {json.dumps(processed_files, indent=2)}")
        if failed_files:
            logger.error(f"Failed files: {json.dumps(failed_files, indent=2)}")
            
        return structured_texts
        
    except Exception as e:
        logger.error(f"Error loading Excel from blob storage: {str(e)}")
        raise

def should_update_embeddings():
    """Check if any Excel files have been modified since last update."""
    try:
        azure_persistor = AzureBlobPersistor(
            connection_string=azure_storage_connection_string,
            container_name=embeddings_container_name
        )
        
        # Load last update timestamp
        metadata = azure_persistor.load("metadata")
        if not metadata:
            logger.info("No previous update timestamp found, update required")
            return True
            
        last_updated = datetime.fromisoformat(metadata["last_updated"])
        logger.info(f"Last update timestamp: {last_updated}")
        
        # Check if Excel files were modified
        blob_service_client = BlobServiceClient.from_connection_string(azure_storage_connection_string)
        container_client = blob_service_client.get_container_client(container_name)
        
        excel_files = get_all_excel_files()
        modified_files = []
        
        for excel_file in excel_files:
            blob_client = container_client.get_blob_client(excel_file)
            blob_properties = blob_client.get_blob_properties()
            if blob_properties.last_modified > last_updated:
                modified_files.append({
                    "file": excel_file,
                    "modified": blob_properties.last_modified
                })
        
        if modified_files:
            logger.info(f"Found modified files: {json.dumps(modified_files, indent=2)}")
            return True
                
        logger.info("No files modified since last update")
        return False
        
    except Exception as e:
        logger.error(f"Error checking update status: {str(e)}")
        return True

def initialize_vector_store():
    """Initialize or update the vector store using Azure Blob Storage."""
    collection_name = "btmf_embeddings"
    
    # Initialize Azure Blob Storage persistor
    azure_persistor = AzureBlobPersistor(
        connection_string=azure_storage_connection_string,
        container_name=embeddings_container_name
    )
    
    embeddings = OpenAIEmbeddings(
        deployment=deployment_embedding,
        model="text-embedding-ada-002",
        openai_api_key=openai_api_key,
        openai_api_base=openai_api_base,
        openai_api_type=openai_api_type,
        openai_api_version=openai_api_version
    )

    # Check if embeddings need to be updated
    should_update = should_update_embeddings()

    if should_update:
        logger.info("Starting embeddings update process")
        structured_texts = load_excel_from_blob()
        
        if not structured_texts:
            logger.warning("No data found in Excel files")
            return None
            
        logger.info(f"Creating documents from {len(structured_texts)} text chunks")
        docs = text_splitter.create_documents(texts=structured_texts)
        
        # Create new Chroma collection
        logger.info("Creating new Chroma collection")
        vectorstore = Chroma.from_documents(
            documents=docs,
            embedding=embeddings,
            collection_name=collection_name
        )
        
        # Save to Azure Blob Storage
        logger.info("Saving embeddings to Azure Blob Storage")
        collection_data = {
            "documents": [doc.page_content for doc in docs],
            "embeddings": vectorstore._collection.get()["embeddings"],
            "metadatas": vectorstore._collection.get()["metadatas"]
        }
        azure_persistor.save(collection_name, collection_data)
        
        # Update timestamp
        timestamp_data = {"last_updated": datetime.utcnow().isoformat()}
        azure_persistor.save("metadata", timestamp_data)
        
        logger.info("Embeddings update completed successfully")
        
    else:
        logger.info("Loading existing embeddings from Azure Blob Storage")
        collection_data = azure_persistor.load(collection_name)
        
        if collection_data:
            # Recreate Chroma collection from saved data
            vectorstore = Chroma(
                collection_name=collection_name,
                embedding_function=embeddings
            )
            
            # Add documents and embeddings back to collection
            vectorstore._collection.add(
                documents=collection_data["documents"],
                embeddings=collection_data["embeddings"],
                metadatas=collection_data["metadatas"]
            )
            logger.info("Successfully loaded existing embeddings")
        else:
            logger.warning("No existing embeddings found, creating new collection")
            vectorstore = Chroma(
                collection_name=collection_name,
                embedding_function=embeddings
            )
    
    return vectorstore

# Initialize global variables
vectorstore = None
docsearch = None
qa_chain = None

# Add this after the other configurations
prompt_template = """
You are a polite assistant who answers questions related to excel data.
Use the following pieces of context to answer the question at the end.
Quote the excel data exactly and try to preserve the meaning in your response.
Do not mention the word excel, just say it is your knowledge.
Format the response nicely. Use markdown if required.
If you do not have enough information, say you don't have enough information to answer the question.
{context}
{chat_history}
Question: {question}
Answer:
"""

def initialize_qa_chain():
    """Initialize the QA chain with the current vector store."""
    global vectorstore, docsearch, qa_chain
    
    logger.info("Initializing QA chain")
    llm = AzureChatOpenAI(
        deployment_name=deployment_name,
        model_name="gpt-4",
        openai_api_key=openai_api_key,
        openai_api_base=openai_api_base,
        openai_api_type=openai_api_type,
        openai_api_version=openai_api_version,
        temperature=0
    )
    
    # Create the custom prompt
    PROMPT = PromptTemplate(
        template=prompt_template,
        input_variables=["context", "chat_history", "question"]
    )
    
    docsearch = vectorstore.as_retriever(search_kwargs={"k": 3})
    qa_chain = ConversationalRetrievalChain.from_llm(
        llm=llm,
        retriever=docsearch,
        return_source_documents=True,
        combine_docs_chain_kwargs={"prompt": PROMPT}
    )
    logger.info("QA chain initialized successfully with custom prompt template")

def update_embeddings_job():
    """Background job to update embeddings."""
    try:
        global vectorstore, docsearch, qa_chain
        logger.info("Starting scheduled embedding update")
        vectorstore = initialize_vector_store()
        initialize_qa_chain()
        logger.info("Completed scheduled embedding update")
    except Exception as e:
        logger.error(f"Error in scheduled update: {str(e)}")
        raise

def scheduler_listener(event):
    """Listener for scheduler events."""
    if event.exception:
        logger.error(f'Job {event.job_id} failed: {event.exception}')

# Initialize scheduler
scheduler.add_job(
    update_embeddings_job,
    'cron',
    hour=0,
    minute=0,
    id='update_embeddings_job'
)
scheduler.add_listener(scheduler_listener, EVENT_JOB_ERROR)

# API Routes
@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        query = data.get('message')
        
        if not query:
            logger.warning("No message provided in request")
            return jsonify({'error': 'No message provided'}), 400

        logger.info(f"Received chat request with query: {query}")
        
        result = qa_chain({"question": query, "chat_history": []})
        logger.info("Successfully generated response")
        
        return jsonify({
            'response': result['answer'],
            'sources': [doc.page_content for doc in result['source_documents']]
        })
    
    except openai.error.RateLimitError:
        logger.error("OpenAI rate limit exceeded")
        return jsonify({'error': 'Rate limit exceeded'}), 429
    except Exception as e:
        logger.error(f"Error processing chat request: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/files', methods=['GET'])
def list_files():
    """Endpoint to list all Excel files in the container."""
    try:
        files = get_all_excel_files()
        return jsonify({'files': files})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/update-embeddings', methods=['POST'])
def trigger_update():
    """Endpoint to manually trigger embeddings update."""
    try:
        logger.info("Manual update triggered")
        update_embeddings_job()
        return jsonify({'status': 'success', 'message': 'Embeddings updated successfully'})
    except Exception as e:
        logger.error(f"Manual update failed: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/scheduler-status', methods=['GET'])
def scheduler_status():
    """Endpoint to check scheduler status."""
    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            'id': job.id,
            'next_run': str(job.next_run_time),
            'pending': job.pending
        })
    
    return jsonify({
        'scheduler_running': scheduler.running,
        'jobs': jobs
    })

if __name__ == '__main__':
    try:
        # Initialize Azure Blob Storage container
        logger.info("Initializing Azure Blob Storage containers")
        blob_service_client = BlobServiceClient.from_connection_string(azure_storage_connection_string)
        
        # Ensure embeddings container exists
        container_client = blob_service_client.get_container_client(embeddings_container_name)
        if not container_client.exists():
            container_client.create_container()
            logger.info(f"Created embeddings container: {embeddings_container_name}")
        
        # Initialize vector store
        logger.info("Initializing vector store")
        vectorstore = initialize_vector_store()
        initialize_qa_chain()
        
        scheduler.start()
        logger.info("Started background scheduler")
    except Exception as e:
        logger.error(f"Error during initialization: {str(e)}")
        raise
    
    app.run(debug=True, host='0.0.0.0', port=5000)