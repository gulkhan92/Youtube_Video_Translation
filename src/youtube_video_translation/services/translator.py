from __future__ import annotations

from dataclasses import dataclass

from transformers import AutoModelForSeq2SeqLM, AutoTokenizer, pipeline

from youtube_video_translation.config import settings
from youtube_video_translation.schemas import Segment


NLLB_LANGUAGE_MAP = {
    "ar": "arb_Arab",
    "de": "deu_Latn",
    "en": "eng_Latn",
    "es": "spa_Latn",
    "fr": "fra_Latn",
    "hi": "hin_Deva",
    "it": "ita_Latn",
    "ja": "jpn_Jpan",
    "pt": "por_Latn",
    "tr": "tur_Latn",
}


@dataclass
class TranslatorBackend:
    translate_batch: callable


class TextTranslator:
    def __init__(self) -> None:
        self._backends: dict[tuple[str, str], TranslatorBackend] = {}

    def translate_segments(self, segments: list[Segment], source_language_code: str, target_language_code: str) -> list[Segment]:
        backend = self._get_backend(source_language_code, target_language_code)
        translated_texts = backend.translate_batch([segment.text for segment in segments])
        return [
            Segment(start=segment.start, end=segment.end, text=text.strip())
            for segment, text in zip(segments, translated_texts, strict=True)
        ]

    def _get_backend(self, source_language_code: str, target_language_code: str) -> TranslatorBackend:
        key = (source_language_code, target_language_code)
        if key not in self._backends:
            self._backends[key] = self._build_backend(source_language_code, target_language_code)
        return self._backends[key]

    def _build_backend(self, source_language_code: str, target_language_code: str) -> TranslatorBackend:
        model_name = f"Helsinki-NLP/opus-mt-{source_language_code}-{target_language_code}"
        try:
            tokenizer = AutoTokenizer.from_pretrained(model_name, token=settings.hf_token)
            model = AutoModelForSeq2SeqLM.from_pretrained(model_name, token=settings.hf_token)
            translator = pipeline("translation", model=model, tokenizer=tokenizer)

            def _translate_batch(texts: list[str]) -> list[str]:
                outputs = translator(texts, max_length=512, batch_size=4)
                return [item["translation_text"] for item in outputs]

            return TranslatorBackend(translate_batch=_translate_batch)
        except Exception:
            nllb_model = "facebook/nllb-200-distilled-600M"
            tokenizer = AutoTokenizer.from_pretrained(nllb_model, token=settings.hf_token)
            model = AutoModelForSeq2SeqLM.from_pretrained(nllb_model, token=settings.hf_token)

            source_code = NLLB_LANGUAGE_MAP[source_language_code]
            target_code = NLLB_LANGUAGE_MAP[target_language_code]

            def _translate_batch(texts: list[str]) -> list[str]:
                tokenizer.src_lang = source_code
                inputs = tokenizer(texts, return_tensors="pt", padding=True, truncation=True)
                generated = model.generate(
                    **inputs,
                    forced_bos_token_id=tokenizer.convert_tokens_to_ids(target_code),
                    max_length=512,
                )
                return tokenizer.batch_decode(generated, skip_special_tokens=True)

            return TranslatorBackend(translate_batch=_translate_batch)

