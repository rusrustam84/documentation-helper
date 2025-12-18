
# 🦜 LangChain Documentation Helper

<div align="center">

**An intelligent documentation assistant powered by LangChain and vector search**

<p align="center">
  <img src="static/Trimmed Padded Langchain.png" alt="LangChain Logo" width="180" style="margin: 0 10px;">
  <img src="static/Tavily Logo Trimmed Padded.png" alt="Tavily Logo" width="180" style="margin: 0 10px;">
</p>

<br>

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![LangChain](https://img.shields.io/badge/LangChain-🦜🔗-green.svg)](https://langchain.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![Pinecone](https://img.shields.io/badge/Pinecone-🌲-orange.svg)](https://pinecone.io/)
[![Tavily](https://img.shields.io/badge/Tavily-🔍-purple.svg)](https://app.tavily.com/home?utm_campaign=eden_marco&utm_medium=socials&utm_source=linkedin)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[![udemy](https://img.shields.io/badge/LangChain%20Udemy%20Course-%2412.99-green)](https://www.udemy.com/course/langchain/?couponCode=LANGCHAINCD8C0B4060)

</div>

## 🎯 Overview

The **LangChain Documentation Helper** is a sophisticated AI-powered web application that serves as a slim version of [chat.langchain.com](https://chat.langchain.com/). This intelligent documentation assistant provides accurate answers to questions about LangChain documentation using advanced Retrieval-Augmented Generation (RAG) techniques, enhanced with web crawling capabilities and conversational memory.

### ✨ Key Features

**RAG Pipeline Flow:**

1. 🌐 **Web Crawling**: Real-time web scraping and content extraction using Tavily's advanced crawling capabilities
2. 📚 **Document Processing**: Intelligent chunking and preprocessing of LangChain documentation
3. 🔍 **Vector Storage**: Advanced embedding and indexing using Pinecone for fast similarity search
4. 🎯 **Intelligent Retrieval**: Context-aware document retrieval based on user queries
5. 🧩 **Memory System**: Conversational memory for coreference resolution and context continuity
6. 🧠 **Context-Aware Generation**: Provides accurate, contextual answers with source citations
7. 💬 **Interactive Interface**: User-friendly chat interface powered by Streamlit
8. 🚀 **Real-time Processing**: Fast end-to-end pipeline from query to response

## 🎬 Demo

<div align="center">
  <img src="static/banner.gif" alt="Documentation Helper Demo" width="700">
  <p><em>Interactive demo showing the LangChain Documentation Helper in action</em></p>
</div>

## 🛠️ Tech Stack

<div align="center">

| Component | Technology | Description |
|-----------|------------|-------------|
| 🖥️ **Frontend** | Streamlit | Interactive web interface |
| 🧠 **AI Framework** | LangChain 🦜🔗 | Orchestrates the AI pipeline |
| 🔍 **Vector Database** | Pinecone 🌲 | Stores and retrieves document embeddings |
| 🌐 **Web Crawling** | Tavily | Intelligent web scraping and content extraction |
| 🧩 **Memory** | Conversational Memory | Coreference resolution and context continuity |
| 🤖 **LLM** | OpenAI GPT | Powers the conversational AI |
| 🐍 **Backend** | Python | Core application logic |

</div>

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or higher (see `Pipfile`)
- OpenAI API key
- Pinecone API key
- [Tavily API key](https://app.tavily.com/home?utm_campaign=eden_marco&utm_medium=socials&utm_source=linkedin) (required - for documentation crawling and web search)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/emarco177/documentation-helper.git
   cd documentation-helper
   ```

2. **Set up environment variables**
   
   Create a `.env` file in the root directory:
   ```env
   PINECONE_API_KEY=your_pinecone_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   TAVILY_API_KEY=your_tavily_api_key_here  # Required - for documentation crawling
   ```

3. **Install dependencies**
   ```bash
   # If `pipenv` isn't available on your PATH, use: `python -m pip install --user pipenv`
   pipenv install --dev
   ```

   **Pinecone SDK note**: the official Pinecone package is now `pinecone` (not `pinecone-client`).
   If you see an error telling you to remove `pinecone-client`, clean your environment so only `pinecone` is installed.

   For `pipenv` users:

   ```bash
   pipenv run pip uninstall -y pinecone-client
   pipenv run pip install --force-reinstall pinecone
   ```

   If your environment still looks inconsistent, rebuild it:

   ```bash
   pipenv --rm
   pipenv install --dev
   ```

4. **Ingest LangChain Documentation** (Run the ingestion pipeline)
   ```bash
   # Defaults:
   # - base URL: https://python.langchain.com/
   # - max resources: 100
   pipenv run python ingestion.py  # Uses Tavily to crawl and index documentation

   # Optional overrides:
   pipenv run python ingestion.py --base-url https://python.langchain.com/ --max-resources 25
   ```

5. **Run the application**
   ```bash
   pipenv run streamlit run main.py
   ```

6. **Open your browser** and navigate to `http://localhost:8501`

## 🧪 Testing

Run the test suite to ensure everything is working correctly:

```bash
pipenv run pytest .
```

## 📁 Project Structure

```
documentation-helper/
├── backend/                          # Core backend logic (RAG chain + vectorstore client)
│   ├── __init__.py
│   └── core.py
├── static/                           # Static assets (images, logos)
│   ├── banner.gif
│   ├── LangChain Logo.png
│   ├── Tavily Logo.png
│   ├── Tavily Logo Trimmed Padded.png
│   └── Trimmed Padded Langchain.png
├── chroma_db/                        # (Optional/legacy) local Chroma persistence directory
├── main.py                           # Streamlit application entry point
├── ingestion.py                      # Documentation ingestion pipeline (Tavily crawl → chunks → Pinecone)
├── tavily_demo.py                    # Small Tavily demo script (map + extract)
├── consts.py                         # Configuration constants (e.g., Pinecone index name)
├── logger.py                         # Console logging helpers (used by ingestion)
├── Tavily Demo Tutorial.ipynb        # 📚 Tutorial: Introduction to Tavily API
├── Tavily Crawl Demo Tutorial.ipynb  # 📚 Tutorial: Advanced Tavily crawling techniques
├── Pipfile                           # Dependency manifest (pipenv)
└── Pipfile.lock                      # Locked dependency versions
```

### 📚 Tutorial Notebooks

The project includes comprehensive Jupyter notebooks that serve as hands-on tutorials:

- **`Tavily Demo Tutorial.ipynb`**: Introduction to Tavily API basics and core functionality
- **`Tavily Crawl Demo Tutorial.ipynb`**: Advanced tutorial covering Tavily's crawling capabilities, including TavilyMap and TavilyExtract features

These tutorials provide step-by-step guidance on integrating Tavily's powerful web search and crawling capabilities into your AI applications.

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `PINECONE_API_KEY` | Your Pinecone API key for vector storage | ✅ |
| `OPENAI_API_KEY` | Your OpenAI API key for LLM access | ✅ |
| `TAVILY_API_KEY` | Your Tavily API key for documentation crawling and web search | ✅ |

### Pinecone index name

The Pinecone index name is configured in `consts.py`:

```py
INDEX_NAME = "langchain-rag-index"
```

Make sure this index exists in your Pinecone project (or update `INDEX_NAME` to match your existing index).

### Ingestion vs Chat

- `ingestion.py` crawls docs with Tavily, chunks them, and stores embeddings in Pinecone.
- `main.py` runs the Streamlit chat UI and queries Pinecone to retrieve context.

#### Ingest from the Streamlit UI

The Streamlit sidebar includes an **Ingestion** section:

- `Documentation base URL` (default: `https://python.langchain.com/`)
- `Max resources to crawl` (default: `100`)

Click **Ingest documentation** to run the pipeline and see a small summary (documents, chunks, batches).

If you have not ingested documents yet, run `pipenv run python ingestion.py` before starting the Streamlit app.

## 🩺 Troubleshooting

- **`OpenAIEmbeddings` / `ChatOpenAI` authentication errors**: confirm `OPENAI_API_KEY` is set in `.env` and that Streamlit/Pipenv is loading it.
- **Pinecone errors (index not found / unauthorized)**: confirm `PINECONE_API_KEY` is set and that `INDEX_NAME` matches an existing index.
- **Pinecone SDK rename error (`pinecone-client` vs `pinecone`)**: uninstall `pinecone-client` and reinstall `pinecone`:

  ```bash
  pipenv run pip uninstall -y pinecone-client
  pipenv run pip install --force-reinstall pinecone
  ```

  Then restart your shell/IDE.
- **Tavily errors during ingestion**: confirm `TAVILY_API_KEY` is set; Tavily is only required for the ingestion pipeline.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request. For major changes, please open an issue first to discuss what you would like to change.

## 📚 Learning Resources

This project is designed as a learning tool for understanding:
- 🦜 LangChain framework implementation
- 🔍 Vector search and embeddings
- 💬 Conversational AI development
- 🏗️ RAG (Retrieval-Augmented Generation) architecture

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🌟 Support

If you find this project helpful, please consider:
- ⭐ Starring the repository
- 🐛 Reporting issues
- 💡 Contributing improvements
- 📢 Sharing with others

---

<div align="center">

### 🔗 Connect with Me

[![Portfolio](https://img.shields.io/badge/Portfolio-000?style=for-the-badge&logo=ko-fi&logoColor=white)](https://www.udemy.com/course/langchain/?referralCode=D981B8213164A3EA91AC)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/eden-marco/)
[![Twitter](https://img.shields.io/badge/Twitter-1DA1F2?style=for-the-badge&logo=twitter&logoColor=white)](https://twitter.com/EdenEmarco177)

**Built with ❤️ by Eden Marco**

</div>
