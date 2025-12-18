## Requirement Description

Currently the documentation-helper project uses the hardcoded https://python.langchain.com/
url to be crawled by tavily and ingested in the ingestion.py file.

The hardcoded url should be replaced with a variable that can be passed as an argument to the script
based on what will be given in the streamlit UI component.

The core.py and the main.py should be enhanced accordingly, so that the url can be passed as an argument
from the streamlit UI component.

The number of resources that will be crawled should be configurable as well from the UI component.

Make the according changes to enhance the UI to give to user the possibility to input the url and the number
of resources to be crawled.

Use the pinecone vector database to store the data. 

Use document splitter to split the documents into smaller chunks.