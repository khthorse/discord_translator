"""CPU-only OPUS-MT inference using CTranslate2 and SentencePiece."""
import os
import time
import threading
import unicodedata

class MarianTranslator:
    MODELS = {
        ("en", "es"): ("michaelfeil/ct2fast-opus-mt-en-es", "76ec296"),
        ("es", "en"): ("michaelfeil/ct2fast-opus-mt-es-en", "437f5ff"),
    }

    def __init__(self):
        import ctranslate2
        import sentencepiece as spm
        from huggingface_hub import snapshot_download
        self.models = {}
        self.lock = threading.Lock()
        self.beam = max(1, int(os.getenv("TRANSLATOR_BEAM_SIZE", "1")))
        threads = max(1, int(os.getenv("TRANSLATOR_CPU_THREADS", "2")))
        compute = os.getenv("TRANSLATOR_COMPUTE", "int8")
        for pair, (repo, revision) in self.MODELS.items():
            started = time.perf_counter()
            path = snapshot_download(repo_id=repo, revision=revision,
                allow_patterns=["model.bin", "config.json", "*vocabulary*", "source.spm", "target.spm"])
            engine = ctranslate2.Translator(path, device="cpu",
                compute_type=compute, inter_threads=1, intra_threads=threads)
            source_sp = spm.SentencePieceProcessor(model_file=f"{path}/source.spm")
            target_sp = spm.SentencePieceProcessor(model_file=f"{path}/target.spm")
            self.models[pair] = (engine, source_sp, target_sp)
            print(f"[MARIAN] Loaded {pair[0]}->{pair[1]} in {time.perf_counter()-started:.2f}s")

    def translate(self, text, source, target):
        text = text.strip()
        if not text:
            return None
        if source == target:
            return text
        model = self.models.get((source, target))
        if model is None:
            return None
        engine, source_sp, target_sp = model
        with self.lock:
            tokens = source_sp.encode(unicodedata.normalize("NFKC", text), out_type=str) + ["</s>"]
            result = engine.translate_batch([tokens], beam_size=self.beam,
                max_input_length=512, max_decoding_length=512)[0]
            return target_sp.decode(result.hypotheses[0]).strip()
