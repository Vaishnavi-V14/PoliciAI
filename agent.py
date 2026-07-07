import os
import re
import math
from pypdf import PdfReader
from google import genai
from google.genai import types
import config

class PolicyAgent:
    def __init__(self, api_key=None):
        raw_key = api_key or config.GEMINI_API_KEY
        # Sanitize key immediately to resolve 400 Bad Request GFE rejections
        self.api_key = raw_key.strip().strip('"').strip("'") if raw_key else ""
        self.client = None
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        
        self.documents = []       # List of raw sections: {"source": str, "page": int, "content": str}
        self.chunks = []          # List of overlapping chunks
        self.chat_history = []     # List of {"role": "user"|"model", "text": str}
        self.idf_cache = {}

    def load_document(self, file_path):
        """Loads and processes a document (PDF, TXT, or MD)."""
        filename = os.path.basename(file_path)
        ext = os.path.splitext(filename)[1].lower()
        
        if ext == ".pdf":
            self._load_pdf(file_path, filename)
        elif ext in [".txt", ".md"]:
            self._load_text(file_path, filename)
        else:
            raise ValueError(f"Unsupported file format: {ext}")
            
        # Re-build semantic chunks and compute indexing parameters
        self._build_semantic_chunks()
        self._precompute_idf()

    def _load_pdf(self, file_path, filename):
        try:
            reader = PdfReader(file_path)
            for idx, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and text.strip():
                    self.documents.append({
                        "source": filename,
                        "page": idx + 1,
                        "content": text.strip()
                    })
        except Exception as e:
            raise IOError(f"Failed to read PDF file {filename}: {str(e)}")

    def _load_text(self, file_path, filename):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                # Split by markdown headers or paragraphs to maintain document structure
                sections = re.split(r'\n(?=#{1,4}\s)', content)
                for idx, sec in enumerate(sections):
                    if sec.strip():
                        self.documents.append({
                            "source": filename,
                            "page": idx + 1,
                            "content": sec.strip()
                        })
        except Exception as e:
            raise IOError(f"Failed to read text file {filename}: {str(e)}")

    def _build_semantic_chunks(self):
        """Splits document sections semantically using headers and sliding word boundaries."""
        self.chunks = []
        chunk_id = 0
        
        for doc in self.documents:
            text = doc["content"]
            # Split into sentences or lines
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            
            for p in paragraphs:
                words = p.split()
                # If paragraph fits in 150 words, keep it as a clean semantic block
                if len(words) <= 150:
                    self.chunks.append({
                        "id": chunk_id,
                        "source": doc["source"],
                        "page": doc["page"],
                        "content": p
                    })
                    chunk_id += 1
                else:
                    # Slide window for large paragraphs
                    window_size = 120
                    step = 80
                    for i in range(0, len(words), step):
                        window_words = words[i:i + window_size]
                        window_text = " ".join(window_words)
                        self.chunks.append({
                            "id": chunk_id,
                            "source": doc["source"],
                            "page": doc["page"],
                            "content": window_text
                        })
                        chunk_id += 1

    def _precompute_idf(self):
        """Precomputes Inverse Document Frequency (IDF) values for the BM25 Ranker."""
        self.idf_cache = {}
        N = len(self.chunks)
        if N == 0:
            return
            
        # Count document frequency of words
        for chunk in self.chunks:
            words = set(re.findall(r'\w+', chunk["content"].lower()))
            for word in words:
                self.idf_cache[word] = self.idf_cache.get(word, 0) + 1
                
        # Calculate standard BM25 IDF
        for word, df in self.idf_cache.items():
            self.idf_cache[word] = math.log((N - df + 0.5) / (df + 0.5) + 1.0)

    def retrieve_context_bm25(self, query, top_k=5):
        """Retrieves most relevant chunks using Okapi BM25 ranking algorithm."""
        if not self.chunks:
            return []
            
        query_terms = [t.lower() for t in re.findall(r'\w+', query) if len(t) > 2]
        if not query_terms:
            return self.chunks[:top_k]
            
        # BM25 Parameters
        k1 = 1.5
        b = 0.75
        
        # Calculate lengths
        lengths = [len(c["content"].split()) for c in self.chunks]
        avg_len = sum(lengths) / len(lengths) if lengths else 1
        
        scored_chunks = []
        for idx, chunk in enumerate(self.chunks):
            content_words = chunk["content"].lower().split()
            doc_len = len(content_words)
            score = 0.0
            
            for term in query_terms:
                tf = content_words.count(term)
                if tf > 0:
                    idf = self.idf_cache.get(term, math.log(len(self.chunks) + 1.0))
                    # BM25 formula
                    numerator = tf * (k1 + 1.0)
                    denominator = tf + k1 * (1.0 - b + b * (doc_len / avg_len))
                    score += idf * (numerator / denominator)
            
            if score > 0:
                scored_chunks.append((score, chunk))
                
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        
        if not scored_chunks:
            return self.chunks[:top_k]
            
        return [chunk for score, chunk in scored_chunks[:top_k]]

    def get_full_context_text(self):
        """Returns the full combined text of all loaded documents."""
        full_text = ""
        for doc in self.documents:
            full_text += f"--- Document: {doc['source']}, Page/Section: {doc['page']} ---\n"
            full_text += f"{doc['content']}\n\n"
        return full_text

    def audit_policies(self):
        """Audits the loaded policies for standard compliance gaps."""
        if not self.api_key:
            raise ValueError("API Key is missing. Configure it in the configuration first.")
        if not self.client:
            self.client = genai.Client(api_key=self.api_key)
            
        full_context = self.get_full_context_text()
        if not full_context.strip():
            return "❌ No policy files have been loaded. Please upload documents first."
            
        prompt = f"Policy Context to Audit:\n{full_context}\n\nPlease perform a compliance audit."
        
        try:
            response = self.client.models.generate_content(
                model=config.DEFAULT_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=config.AUDIT_SYSTEM_PROMPT,
                    temperature=0.3,
                )
            )
            return response.text
        except Exception as e:
            raise RuntimeError(f"Audit failure: {str(e)}")

    def answer_query(self, query, stream=False):
        """Generates grounded answers using BM25 context and conversational history."""
        if not self.api_key:
            raise ValueError("Gemini API key is not configured.")
        if not self.client:
            self.client = genai.Client(api_key=self.api_key)

        # Retrieve relevant context
        total_word_count = sum(len(doc["content"].split()) for doc in self.documents)
        
        if total_word_count < 15000:
            # Under ~15k words, we pass the entire policy set for perfect context availability
            context_text = self.get_full_context_text()
        else:
            # Over ~15k words, retrieve relevant semantic chunks using Okapi BM25
            retrieved = self.retrieve_context_bm25(query, top_k=6)
            context_text = ""
            for chunk in retrieved:
                context_text += f"--- Source: {chunk['source']}, Section/Page: {chunk['page']} ---\n"
                context_text += f"{chunk['content']}\n\n"

        # Format chat history for context
        history_text = ""
        for chat in self.chat_history[-5:]: # Pass last 5 turns of conversation
            history_text += f"Employee: {chat['user']}\nAgent: {chat['bot']}\n"

        prompt = (
            f"Company Policy Context:\n{context_text}\n\n"
            f"Conversation History:\n{history_text}\n"
            f"Current Employee Question: {query}\n\n"
            f"Answer:"
        )

        try:
            if stream:
                response = self.client.models.generate_content_stream(
                    model=config.DEFAULT_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=config.HR_SYSTEM_PROMPT,
                        temperature=0.1, # Lower temperature ensures stricter grounding constraints
                    )
                )
                return response
            else:
                response = self.client.models.generate_content(
                    model=config.DEFAULT_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=config.HR_SYSTEM_PROMPT,
                        temperature=0.1,
                    )
                )
                
                # Append to agent history
                self.chat_history.append({"user": query, "bot": response.text})
                return response.text
        except Exception as e:
            raise RuntimeError(f"Error calling Gemini API: {str(e)}")
