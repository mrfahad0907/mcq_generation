from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain_community.callbacks import get_openai_callback
from langchain.document_loaders import PyPDFLoader
from langchain.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

from django.conf import settings


class SentenceTransformerEmbeddings:
    def __init__(self, model_name):
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts):
        """Embed a list of documents"""
        return self.model.encode(texts).tolist()

    def embed_query(self, text):
        """Embed a single query"""
        return self.model.encode([text])[0].tolist()


# Create the embedding function using your existing model
embedding_function = SentenceTransformerEmbeddings("all-MiniLM-L6-v2")

def process_pdf(file_path:str):
    loader = PyPDFLoader(file_path)
    data = loader.load()

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=100, chunk_overlap=20)
    text_chunks = text_splitter.split_documents(data)

    persist_directory = "mcq_db"

    vector_db = Chroma.from_documents(
        documents=text_chunks,
        embedding=embedding_function,
        persist_directory=persist_directory
    )
    vector_db.persist()

def generate_mcq(chapter_title: str, mcq_count: int = 5):
    API_KEY = settings.OPEN_AI_API_KEY
    llm = ChatOpenAI(openai_api_key=API_KEY, model_name='gpt-3.5-turbo', temperature=0.5)

    vector_db = Chroma(persist_directory="mcq_db", embedding_function=None)

    answer = vector_db.get(where={'title': chapter_title})

    text = " ".join(answer['documents'])
    text = " ".join(text.split())

    template = """
              You are an expert quiz creator.

              I will give you some content, and you will generate a quiz based on it.

              Content:
              {text}

              Instructions:
              - Create exactly {number} questions.
              - The questions should be related to the subject: {subject}.
              - Write the questions in a {tone} tone.
              - Use {language} for Generate question.
              - Ensure the correct answer choices vary position across questions; for example, if the first question’s answer is option 1, the next question’s answer should not be option 1.
              - Follow the JSON format exactly as given below.

              JSON format to follow:
              {response_json}

              Now, generate the quiz.
            """
    response_json = """{
      "questions": [
        {
          "question": "string",
          "options": ["string", "string", "string", "string"],
          "answer": "string"
        }
      ]
    }"""

    quiz_prompt_template = PromptTemplate(
        input_variables=["text", "number", "subject", "tone", "language", "response_json"],
        template=template
    )
    quiz_chain = LLMChain(llm=llm, prompt=quiz_prompt_template, output_key='quiz', verbose=True)

    with get_openai_callback() as cb:
        result = quiz_chain.run(
            text=text,
            number=mcq_count,
            subject="Organic Chemistry",
            tone="complex",
            language="English",
            response_json=response_json
        )

    print(result)
    print(f"Tokens used: {cb.total_tokens}")
    print(f"Cost: ${cb.total_cost}")
    return result

def format_doc(data):
    return "\n".join(data.page_content for data in data)

def generate_helpful_answer_from_documents(question: str):
    API_KEY = settings.OPEN_AI_API_KEY
    llm = ChatOpenAI(openai_api_key=API_KEY, model_name='gpt-3.5-turbo', temperature=0.5)

    vector_db = Chroma(persist_directory="mcq_db", embedding_function=embedding_function)

    retriever = vector_db.as_retriever()

    # Updated prompt with stricter relevance checking
    prompt = PromptTemplate.from_template(
        """
        You are a helpful assistant. Use the following context to answer the question ONLY if it's related to the provided documents.

        Context: {context}
        Question: {question}

        Instructions:
        - Only answer if the question is about  covered in the context
        - If the question is about unrelated topics , respond: "This question is outside the scope I have access to."

        Answer:
        """
    )

    rag_chain = ({"context": retriever | format_doc, "question": RunnablePassthrough()}
                 | prompt | llm | StrOutputParser())

    return rag_chain.invoke(question)
