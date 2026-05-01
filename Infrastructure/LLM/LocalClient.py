import asyncio

from transformers import AutoModel, AutoTokenizer, AutoModelForCausalLM
import torch
import torch.nn.functional as F
from sentence_transformers import SentenceTransformer



class LocalClient:
    def __init__(
        self,
        llm_model,
        llm_tokenizer,
        embed_model,
        embed_tokenizer,
    ):
        self.llm_model = llm_model
        self.llm_tokenizer = llm_tokenizer
        self.embed_model = embed_model
        self.embed_tokenizer = embed_tokenizer

    @classmethod
    async def create(cls) -> "LocalClient":

        llm_name = "Qwen/Qwen2.5-7B-Instruct" 
        embed_name = "BAAI/bge-m3"

        def _load_models():
            llm_tokenizer = AutoTokenizer.from_pretrained(llm_name)
            llm_model = AutoModelForCausalLM.from_pretrained(
                llm_name,
                device_map="auto",
                torch_dtype="auto",
            )
            embed_model = SentenceTransformer(embed_name)
            embed_tokenizer = None
            return llm_model, llm_tokenizer, embed_model, embed_tokenizer

        llm_model, llm_tokenizer, embed_model, embed_tokenizer = (
            await asyncio.to_thread(_load_models)
        )

        return cls(llm_model, llm_tokenizer, embed_model, embed_tokenizer)

    async def generate(self, pergunta: str) -> str:

        messages = [{"role": "user", "content": pergunta}]

        text = self.llm_tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )

        def _run_generate():
            inputs = self.llm_tokenizer(text, return_tensors="pt").to(
                self.llm_model.device
            )

            outputs = self.llm_model.generate( 
                **inputs,
                max_new_tokens=300,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
            )

            input_len = inputs["input_ids"].shape[1]
            generated_tokens = outputs[0][input_len:]

            response = self.llm_tokenizer.decode(
                generated_tokens,
                skip_special_tokens=True
            )

            return response.strip()

        return await asyncio.to_thread(_run_generate)

    async def embed(self, text: str) -> list[float]:
        def _run():
            embedding = self.embed_model.encode(
                f"Represent this sentence for searching: {text}",
                normalize_embeddings=True
            )
            return embedding.tolist()

        return await asyncio.to_thread(_run)