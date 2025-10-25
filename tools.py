import os
import requests
import json
import pandas as pd
from bs4 import BeautifulSoup
from langchain_core.documents import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.tools import Tool
import pypdf
import docx
import spacy
from typing import Dict

# This is a placeholder for your actual data source URLs.
DATA_SOURCES = [
    "https://mosdac.gov.in/",
    "https://en.wikipedia.org/wiki/Satellite",
    # Add your specific URLs here, including PDFs or DOCX files
]

# --- NLP Engine Dependencies and Models ---
try:
    nlp = spacy.load("en_core_web_sm")
    print("SpaCy model loaded successfully.")
except Exception as e:
    print(f"Error loading SpaCy model: {e}. Please run 'python -m spacy download en_core_web_sm'")
    nlp = None

class NLPProcessor:
    def __init__(self):
        self.nlp = nlp
        # A simple keyword-based intent mapping.
        self.intent_rules = {
            "download": "download_data",
            "access": "download_data",
            "sentinel": "get_satellite_info",
            "satellite": "get_satellite_info",
            "product": "get_product_details",
            "pricing": "get_product_details",
            "faqs": "find_faq"
        }

    def process_query(self, query: str) -> Dict:
        """
        Processes a user query to extract lemmas, entities, and intent.
        """
        if not self.nlp:
            return {"lemmas": [], "entities": {}, "intent": "unknown"}

        doc = self.nlp(query)

        # 1. Tokenization and Lemmatization
        lemmas = [token.lemma_.lower() for token in doc if not token.is_punct]

        # 2. Named Entity Recognition
        entities = {ent.label_: ent.text for ent in doc.ents}

        # 3. Simple Intent Recognition (Rule-based)
        intent = "unknown"
        for lemma in lemmas:
            if lemma in self.intent_rules:
                intent = self.intent_rules[lemma]
                break

        return {
            "lemmas": lemmas,
            "entities": entities,
            "intent": intent
        }

# --- Web Scraping Tools ---
def scrape_webpage(url: str) -> str:
    """Scrapes all text content from a given URL."""
    try:
        html = requests.get(url).text
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(separator=' ', strip=True)
        return text
    except Exception as e:
        return f"Error scraping {url}: {e}"

def parse_html_table(url: str) -> str:
    """Scrapes a URL and extracts all tables, returning them as a JSON string."""
    try:
        html = requests.get(url).text
        dfs = pd.read_html(html)
        # Convert each table to JSON and return a list
        return json.dumps([df.to_dict('records') for df in dfs])
    except Exception as e:
        return f"Error parsing tables from {url}: {e}"

def parse_pdf_document(url: str) -> str:
    """Downloads a PDF from a URL and extracts all text."""
    try:
        response = requests.get(url, stream=True)
        pdf_reader = pypdf.PdfReader(response.raw)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        return f"Error processing PDF from {url}: {e}"

def parse_docx_document(url: str) -> str:
    """Downloads a DOCX file and extracts its text content."""
    try:
        response = requests.get(url)
        with open("temp.docx", "wb") as f:
            f.write(response.content)

        doc = docx.Document("temp.docx")
        text = "\n".join([para.text for para in doc.paragraphs])
        os.remove("temp.docx") # Clean up the temporary file
        return text
    except Exception as e:
        return f"Error processing DOCX from {url}: {e}"

# --- Document Processing for Vector Store ---
def get_and_process_documents() -> list[Document]:
    """
    Crawls and processes predefined data sources into a list of Documents.
    This function acts as a simple crawler for building the initial knowledge base.
    """
    documents = []
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

    for url in DATA_SOURCES:
        try:
            content = ""
            if url.endswith(".pdf"):
                content = parse_pdf_document(url)
            elif url.endswith(".docx"):
                content = parse_docx_document(url)
            else:
                content = scrape_webpage(url)

            # Create a LangChain Document from the processed content
            if content:
                chunks = text_splitter.split_text(content)
                for chunk in chunks:
                    documents.append(Document(page_content=chunk, metadata={"source": url}))
        except Exception as e:
            print(f"Could not process {url}: {e}")
            continue

    return documents

# --- Define LangChain Tools ---
# These functions will be called by the LangChain agent.
scrape_webpage_tool = Tool(
    name="scrape_webpage",
    func=scrape_webpage,
    description="Useful for getting all the text content from a web page when you have a URL. Use this for general-purpose text extraction."
)

parse_html_table_tool = Tool(
    name="parse_html_table",
    func=parse_html_table,
    description="Extracts structured data from all HTML tables on a given URL. Returns a JSON string of the tables."
)

parse_pdf_document_tool = Tool(
    name="parse_pdf_document",
    func=parse_pdf_document,
    description="Extracts all text content from a PDF document at a given URL."
)

parse_docx_document_tool = Tool(
    name="parse_docx_document",
    func=parse_docx_document,
    description="Extracts all text content from a DOCX document at a given URL."
)