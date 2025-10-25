# 🚀 FEATCH - Research Bot

## Intelligent Retrieval-Augmented Generation (RAG) Agent for Geospatial Data

The MOSDAC Research Bot is an advanced, multi-source AI assistant designed to simplify information retrieval from complex geospatial and satellite data sources, including the MOSDAC (Meteorological and Oceanographic Satellite Data Archival Centre) portal.

Built on the **LangChain** framework and powered by the **Google Gemini** LLM, this agent can converse naturally, access an indexed knowledge base, scrape live web pages, and parse technical documents (PDFs, DOCX, HTML Tables) to deliver concise, cited, and accurate answers.

***

## ✨ Features

* **Conversational Memory:** Maintains context throughout the session for follow-up questions.
* **Multi-Source RAG:** Combines a fast, pre-indexed knowledge base (FAISS) with on-demand retrieval tools.
* **Intelligent Tool Use:** The Gemini Agent automatically selects the best tool for the job (e.g., scraping a table vs. searching the index).
* **Structured Output:** Guarantees a clean, predictable JSON response (using Pydantic) with a clear summary and citation sources.
* **File Parsing:** Can ingest and answer questions based on external documents (PDFs, DOCX) found via URLs.
* **Flask API:** Provides a simple, robust backend for integration with any front-end interface.

***

## 🛠️ Architecture and Technology Stack

| Component | Technology | Role |
| :--- | :--- | :--- |
| **Orchestration** | `LangChain` | Handles the agent logic, memory, and tool-calling framework. |
| **Reasoning Engine** | `Google Gemini LLM MODEL's` | The Large Language Model (LLM) that determines intent and synthesizes the final response. |
| **Backend API** | `Flask` | Provides the web server and the `/research` API endpoint. |
| **Vector Store** | `FAISS` | A highly efficient local database for storing and querying text embeddings. |
| **Embeddings** | `sentence-transformers` | Converts text chunks into searchable vectors for the RAG system. |
| **NLP** | `SpaCy` | Used for processing user queries (lemmatization, entity recognition). |

***

## 📦 Setup and Installation

Follow these steps to get your research bot running locally.

### Prerequisites

* Python 3.9+
* A Google AI Studio API Key (for the Gemini LLM).

### Step 1: Clone the Repository

```bash
git clone <your-repository-url>
cd mosdac-research-bot
````

### Step 2: Create a Virtual Environment

It is highly recommended to use a virtual environment to manage dependencies.

```bash
python -m venv venv
source venv/bin/activate  # On Windows, use: venv\Scripts\activate
```

### Step 3: Install Dependencies

Save the required packages into a file named **`requirements.txt`** and run the install command:

```bash
pip install -r requirements.txt
```

### Step 4: Download the SpaCy Language Model

Your bot uses the small English model for NLP preprocessing:

```bash
python -m spacy download en_core_web_sm
```

### Step 5: Configure the API Key

Create a file named **`.env`** in the root directory and add your Gemini API key:

```text
# .env file
GEMINI_API_KEY="YOUR_GOOGLE_AI_STUDIO_API_KEY_HERE"
```

-----

## 🚀 Usage

### 1\. Run the Flask Application

Start the web server:

```bash
python app.py
```

The server will start running, usually on `http://127.0.0.1:5000/`.

### 2\. Access the Bot

Navigate to the provided URL in your web browser. The frontend (`index.html`) will automatically load, allowing you to start asking questions.

### Example Queries

  * "What are the available data products from the Oceansat-2 mission?"
  * "Can you scrape the main specifications table from this URL: [Link to an HTML table]?"
  * "Summarize the conclusion section of the PDF linked here: [Link to a PDF document]"

-----

## 🤝 Contributing

Contributions are welcome\! Feel free to open issues or submit pull requests with improvements to the RAG pipeline, new tools, or better NLP processing.

```
```



1. Frameworks & Core Technologies
LangChain (Orchestration)
Flask (Web API)
Google Gemini (Large Language Model)
RAG (Retrieval-Augmented Generation Architecture)

2. Key Libraries
langchain-google-genai (LLM Connector)
pydantic (Output Schema)
FAISS (Vector Store)
HuggingFace Embeddings (Embedding Model)
requests (HTTP Requests)
beautifulsoup4 (Web Scraping)
pandas (Table Parsing)
pypdf (PDF Parsing)
python-docx (DOCX Parsing)
spacy (NLP/Query Processing)

3. Data Sources
Local FAISS Index (Pre-built Knowledge Base)
Predefined URLs (For initial indexing)
Live Web Pages (On-demand scraping)
PDF Documents (On-demand parsing)
DOCX Documents (On-demand parsing)

4. Required Pip Packages
This is the essential list for installation:
Flask
python-dotenv
pydantic
langchain
langchain-google-genai
faiss-cpu (or faiss-gpu)
sentence-transformers
requests
beautifulsoup4
pandas
lxml
pypdf
python-docx
spacy
