# Projenin kodu not defterinde (ai_agent.ipynb, 3. hücre); ayarlar ve sıra oradan aynen alındı.
from functools import cache

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


@cache
def belgeler():
    from langchain_community.document_loaders import PyPDFLoader
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    bolucu = RecursiveCharacterTextSplitter(
        chunk_size=500, chunk_overlap=50, separators=["\n\n", "\n", ". ", " ", ""]
    )
    parcalar = bolucu.split_documents(PyPDFLoader("kasko_kitapcigi_01_2024.pdf").load())
    for sira, p in enumerate(parcalar, 1):
        p.metadata["parca"] = f"s{p.metadata['page'] + 1}-{sira}"
    return {p.metadata["parca"]: p for p in parcalar}


@cache
def arama():
    from langchain_community.embeddings import HuggingFaceEmbeddings
    from langchain_community.vectorstores import Chroma

    # Projede de vektörler uzunluğa göre ayarlanmıyor; dizin yalnızca bellekte kurulur.
    return Chroma.from_documents(list(belgeler().values()), HuggingFaceEmbeddings(model_name=MODEL))


def parcalar():
    return {ad: p.page_content for ad, p in belgeler().items()}


def ara(soru, limit):
    return [
        (p.metadata["parca"], -u) for p, u in arama().similarity_search_with_score(soru, k=limit)
    ]
