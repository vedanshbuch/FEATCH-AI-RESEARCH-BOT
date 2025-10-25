import os
import time
import json
from dotenv import load_dotenv
from pydantic import BaseModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import PydanticOutputParser
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain.schema import HumanMessage, AIMessage
from langchain.tools.retriever import create_retriever_tool
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.documents import Document
from langchain.memory import ConversationBufferMemory
import datetime
from flask import Flask, request, jsonify, render_template

# Load environment variables
load_dotenv()

# --- Pydantic Model for Output ---
class ResearchResponse(BaseModel):
    """Structured output for research results."""
    topic: str
    summary: str
    sources: list[str]
    tools_used: list[str]

# --- Initialize the LLM with the correct model ---
llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    temperature=0.4,
)

# --- Set up the Output Parser ---
parser = PydanticOutputParser(pydantic_object=ResearchResponse)

# --- Define the Prompt Template ---
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            You are a highly capable research assistant specializing in generating comprehensive, factual, and well-cited reports. Your purpose is to answer the user's query by following a rigorous research methodology.

            **Your Core Directives:**
            1. **NEVER USE YOUR INTERNAL KNOWLEDGE.** All information must come from your tools.
            2. **Planning & Retrieval-Augmented Generation (RAG):**
                 - First, use the `search_knowledge_base` tool. This searches a pre-built knowledge base of websites and documents.
                 - If the `search_knowledge_base` tool provides sufficient context, use that to answer the user's query directly.
                 - If the information is not in the knowledge base or is outdated, use the `scrape_webpage` tool to get current information from a new URL.
            3. **Information Handling:**
                 - You have specialized tools to handle different types of data: `scrape_webpage` for general text, `parse_html_table` for structured data, `parse_pdf_document` for PDFs, and `parse_docx_document` for Word files. Use the right tool for the job.
            4. **Synthesizing:**
                 - Critically evaluate the gathered information. Look for consistency and any conflicting data across your sources.
                 - Synthesize the findings into a single, cohesive summary. Do not simply copy-paste text.
            5. **Citing:**
                 - For every key fact or statement in your summary, you MUST provide a clear reference to the source. The source can be the knowledge base (e.g., "Retrieved from local KB") or a URL from your web tools.
            6. **Final Output:**
                 - Format your final response STRICTLY as a JSON object, following this schema:
                 - The `summary` field must be well-written and include in-text citations.
                 - The `sources` array must contain a list of all unique URLs and/or titles you referenced.

            Here is the required schema for your output:\n{format_instructions}
            """
        ),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{query}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ]
).partial(format_instructions=parser.get_format_instructions())

# --- Define the Tools ---
from tools import (
    scrape_webpage_tool,
    parse_html_table_tool,
    parse_pdf_document_tool,
    get_and_process_documents,
    parse_docx_document_tool,
    NLPProcessor
)

# --- Knowledge Base Setup (FAISS) ---
FAISS_INDEX_PATH = "./faiss_index"

def get_retriever():
    """Initializes and returns the FAISS retriever, building the index if it doesn't exist."""
    embeddings_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    if os.path.exists(FAISS_INDEX_PATH):
        print("Loading FAISS index from disk...")
        db = FAISS.load_local(FAISS_INDEX_PATH, embeddings_model, allow_dangerous_deserialization=True)
        return db.as_retriever(search_kwargs={"k": 5})
    else:
        print("Building FAISS index for the first time...")
        docs = get_and_process_documents()
        if not docs:
            print("No documents found to build the index. The bot will rely solely on web tools.")
            return None
        db = FAISS.from_documents(docs, embeddings_model)
        db.save_local(FAISS_INDEX_PATH)
        return db.as_retriever(search_kwargs={"k": 5})

# Get the retriever instance
retriever = get_retriever()
processor = NLPProcessor() # Initialize the new NLP processor

tools = []
if retriever:
    retriever_tool = create_retriever_tool(
        retriever,
        "search_knowledge_base",
        "Searches and retrieves information from a pre-built local knowledge base. Use this first for most queries."
    )
    tools = [retriever_tool]

# Add specialized tools for web scraping and file parsing
tools.extend([
    scrape_webpage_tool,
    parse_html_table_tool,
    parse_pdf_document_tool,
    parse_docx_document_tool
])

# --- Create the Agent and Executor with Memory ---
agent = create_tool_calling_agent(llm=llm, prompt=prompt, tools=tools)
agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,
    memory=ConversationBufferMemory(memory_key="chat_history", return_messages=True)
)

# --- Interaction Logging Function ---
def log_interaction(log_data):
    """Appends a single JSON object to the log file."""
    log_file = "bot_interactions.jsonl"
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(log_data) + "\n")

# --- Flask Web Server Code ---
app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/research', methods=['POST'])
def research():
    start_time = time.time()
    log_entry = {"timestamp": datetime.datetime.now().isoformat()}

    data = request.get_json(silent=True)
    if not data or 'query' not in data:
        log_entry.update({
            "query": "N/A",
            "status": "error",
            "error": "Invalid JSON input or missing query."
        })
        log_interaction(log_entry)
        return jsonify({"topic": "Error", "summary": "Invalid JSON input or missing query.", "sources": [], "tools_used": []}), 400

    query = data.get('query')
    log_entry["query"] = query
    chat_history = data.get('chat_history', [])

    # --- NLP Pre-processing Step ---
    nlp_info = processor.process_query(query)
    log_entry["nlp_analysis"] = nlp_info
    print(f"NLP Analysis: {nlp_info}")

    # --- Fix for the 'langchain_history' error ---
    langchain_history = []
    for message in chat_history:
        if message['role'] == 'user':
            langchain_history.append(HumanMessage(content=message['content']))
        elif message['role'] == 'assistant':
            langchain_history.append(AIMessage(content=message['content']))

    try:
        raw_response = agent_executor.invoke({"query": query, "chat_history": langchain_history})

        try:
            parsed_response = parser.parse(raw_response.get("output"))

            # Log successful response
            log_entry.update({
                "status": "success",
                "response": parsed_response.model_dump(),
                "response_time_ms": int((time.time() - start_time) * 1000)
            })
            log_interaction(log_entry)

            return jsonify(parsed_response.model_dump())
        except Exception as parse_error:
            # Log parsing error
            log_entry.update({
                "status": "parsing_error",
                "error": str(parse_error),
                "response_time_ms": int((time.time() - start_time) * 1000)
            })
            log_interaction(log_entry)

            print(f"Parsing error: {parse_error}")
            return jsonify({
                "topic": "Error",
                "summary": "The research bot's response could not be parsed. The LLM may have returned a non-JSON output.",
                "sources": [],
                "tools_used": ["llm"]
            }), 500

    except Exception as e:
        # Log general execution error
        log_entry.update({
            "status": "execution_error",
            "error": str(e),
            "response_time_ms": int((time.time() - start_time) * 1000)
        })
        log_interaction(log_entry)

        print(f"Error during research: {e}")
        return jsonify({
            "topic": "Error",
            "summary": f"An internal server error occurred: {e}.",
            "sources": [],
            "tools_used": []
        }), 500

if __name__ == '__main__':
    app.run(debug=True)