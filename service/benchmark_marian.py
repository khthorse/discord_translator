"""Measure cold model loading separately from warm translation latency."""
import statistics
import time
from marian_translator import MarianTranslator

CASES = [
    ("en", "es", "Can you hear me now?"),
    ("en", "es", "I'll be back in five minutes."),
    ("en", "es", "Watch out, there's someone behind you!"),
    ("en", "es", "Nice shot! Let's push together."),
    ("en", "es", "I didn't mean it like that, I was just messing around."),
    ("en", "es", "My game is lagging like crazy."),
    ("es", "en", "¿Me escuchas bien ahora?"),
    ("es", "en", "Espera un momento, ya vuelvo."),
    ("es", "en", "¡Cuidado, hay alguien detrás de ti!"),
    ("es", "en", "Qué buena jugada, vamos juntos."),
    ("es", "en", "No lo decía en serio, solo estaba bromeando."),
    ("es", "en", "Tengo un montón de lag, tío."),
]

if __name__ == "__main__":
    start = time.perf_counter()
    translator = MarianTranslator()
    print(f"Model initialization: {time.perf_counter()-start:.3f}s")
    for source, target, sentence in (CASES[0], CASES[6]):
        translator.translate(sentence, source, target)
    times = []
    for source, target, sentence in CASES:
        start = time.perf_counter()
        result = translator.translate(sentence, source, target)
        elapsed = time.perf_counter()-start
        times.append(elapsed)
        print(f"{source}->{target} | {elapsed:.3f}s | {sentence} => {result}")
        if not result:
            raise RuntimeError("Unexpected empty translation")
    print(f"Warm latency: mean={statistics.mean(times):.3f}s median={statistics.median(times):.3f}s max={max(times):.3f}s")
