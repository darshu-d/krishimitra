"""Language detection and farm-term query expansion for Tamil, Hindi and English.

Farmers write in their own script, so detection by Unicode block is fast and
reliable here: Tamil (U+0B80-U+0BFF), Devanagari (U+0900-U+097F) or Latin.

The knowledge base is mostly English, so before retrieval we append English
equivalents of common crop, pest and input terms found in the query. This keeps
BM25 useful for Tamil and Hindi questions even when no LLM is available to
translate the query. With the Claude agent, the model also rewrites the query
in English before calling the search tool.
"""

from __future__ import annotations

from typing import Literal

Lang = Literal["ta", "hi", "en"]

LANG_NAMES: dict[Lang, str] = {"ta": "Tamil", "hi": "Hindi", "en": "English"}

# Small domain lexicon: native term -> English expansion.
GLOSSARY: dict[str, str] = {
    # Tamil
    "நெல்": "paddy rice",
    "நெற்பயிர்": "paddy rice",
    "தக்காளி": "tomato",
    "வாழை": "banana",
    "பருத்தி": "cotton",
    "கரும்பு": "sugarcane",
    "மக்காச்சோளம்": "maize",
    "சோளம்": "maize sorghum",
    "நிலக்கடலை": "groundnut",
    "கடலை": "groundnut",
    "மிளகாய்": "chilli",
    "வெங்காயம்": "onion",
    "உருளைக்கிழங்கு": "potato",
    "தென்னை": "coconut",
    "மஞ்சள்": "turmeric",
    "உளுந்து": "black gram",
    "இலை": "leaf",
    "இலைகள்": "leaves",
    "புள்ளி": "spot",
    "புள்ளிகள்": "spots",
    "கருகல்": "blight",
    "வாடல்": "wilt",
    "பூச்சி": "pest insect",
    "புழு": "worm borer",
    "நோய்": "disease",
    "உரம்": "fertilizer",
    "யூரியா": "urea nitrogen",
    "நீர்ப்பாசனம்": "irrigation",
    "தண்ணீர்": "water irrigation",
    "மண்": "soil",
    "விதை": "seed",
    "விதைப்பு": "sowing",
    "மழை": "rain",
    "வானிலை": "weather",
    "விலை": "price",
    "சந்தை": "market mandi",
    "குலை நோய்": "blast",
    "மஞ்சள் நிறம்": "yellowing",
    "சொட்டு நீர்": "drip irrigation",
    "இயற்கை": "organic",
    "வேப்ப": "neem",
    "காப்பீடு": "insurance",
    "சுருள்": "curl",
    "சுருண்டு": "curl",
    "கண் வடிவ": "eye-shaped",
    "கோடுகள்": "streaks",
    "மானியம்": "subsidy",
    "மாதிரி": "sample",
    "பாதுகாப்பு": "safety",
    "சுருட்டை": "curl",
    "துரு": "rust",
    "கருப்பு": "black",
    "தத்துப்பூச்சி": "planthopper",
    "தண்டு துளைப்பான்": "stem borer",
    "படைப்புழு": "armyworm",
    "காய்ப்புழு": "fruit borer bollworm",
    "இளஞ்சிவப்பு": "pink",
    "வெள்ளை ஈ": "whitefly",
    "அசுவினி": "aphid",
    "பேன்": "thrips",
    "சிலந்தி": "mites",
    "வெப்பம்": "heat",
    "வறட்சி": "dry spell drought",
    "ஊதா": "purple blotch",
    "மண் பரிசோதனை": "soil testing sample",
    "மண்புழு உரம்": "vermicompost",
    "பயிர் காப்பீடு": "crop insurance PMFBY",
    "கிசான்": "PM-KISAN",
    "துத்தநாக": "zinc",
    "பூஞ்சை": "fungus fungicide",
    "மருந்து": "spray pesticide",
    "தெளிப்பு": "spray",
    # Hindi
    "धान": "paddy rice",
    "चावल": "rice",
    "गेहूं": "wheat",
    "गेहूँ": "wheat",
    "टमाटर": "tomato",
    "आलू": "potato",
    "प्याज": "onion",
    "कपास": "cotton",
    "गन्ना": "sugarcane",
    "मक्का": "maize",
    "मूंगफली": "groundnut",
    "मिर्च": "chilli",
    "केला": "banana",
    "सरसों": "mustard",
    "पत्ती": "leaf",
    "पत्तियों": "leaves",
    "पत्ते": "leaves",
    "धब्बे": "spots",
    "झुलसा": "blight",
    "उकठा": "wilt",
    "कीट": "pest insect",
    "कीड़े": "pest insect",
    "सुंडी": "caterpillar borer",
    "रोग": "disease",
    "बीमारी": "disease",
    "खाद": "fertilizer",
    "उर्वरक": "fertilizer",
    "यूरिया": "urea nitrogen",
    "सिंचाई": "irrigation",
    "पानी": "water irrigation",
    "मिट्टी": "soil",
    "बीज": "seed",
    "बुवाई": "sowing",
    "बारिश": "rain",
    "मौसम": "weather",
    "भाव": "price",
    "दाम": "price",
    "मंडी": "mandi market",
    "ड्रिप": "drip irrigation",
    "जैविक": "organic",
    "नीम": "neem",
    "बीमा": "insurance",
    "पीला": "yellowing",
    "पीली": "yellowing",
    "रतुआ": "rust",
    "आंख": "eye-shaped spots",
    "धारियां": "stripes",
    "धारियाँ": "stripes",
    "मुड़": "curl",
    "बौना": "stunted",
    "किसान": "farmer",
    "प्रीमियम": "premium",
    "कीटनाशक": "pesticide",
    "सावधानी": "safety precautions",
    "मरोड़": "curl",
    "तना छेदक": "stem borer",
    "सैनिक कीट": "armyworm",
    "आर्मीवर्म": "armyworm",
    "फल छेदक": "fruit borer",
    "गुलाबी": "pink bollworm",
    "माहू": "aphid",
    "सफेद मक्खी": "whitefly",
    "थ्रिप्स": "thrips",
    "ब्लास्ट": "blast",
    "झोंका": "blast",
    "फुदका": "planthopper",
    "केंचुआ खाद": "vermicompost",
    "मृदा": "soil",
    "जांच": "testing",
    "सम्मान निधि": "PM-KISAN",
    "फसल बीमा": "crop insurance PMFBY",
    "गर्मी": "heat",
    "सूखा": "dry spell drought",
    "जिंक": "zinc",
    "छिड़काव": "spray",
    "दवा": "spray pesticide",
    "बैंगनी": "purple blotch",
}


_TERMS_BY_LENGTH = sorted(GLOSSARY, key=len, reverse=True)


def detect_language(text: str) -> Lang:
    """Return the dominant script of ``text`` as a language code."""
    tamil = devanagari = latin = 0
    for ch in text:
        cp = ord(ch)
        if 0x0B80 <= cp <= 0x0BFF:
            tamil += 1
        elif 0x0900 <= cp <= 0x097F:
            devanagari += 1
        elif ch.isascii() and ch.isalpha():
            latin += 1
    if tamil == devanagari == latin == 0:
        return "en"
    best = max((tamil, "ta"), (devanagari, "hi"), (latin, "en"))
    return best[1]  # type: ignore[return-value]


def expand_query(text: str) -> str:
    """Append English equivalents of known Tamil/Hindi farm terms to ``text``."""
    # Longest match first, so "மண்புழு உரம்" (vermicompost) is not also read as
    # "மண்" (soil) + "புழு" (worm) + "உரம்" (fertilizer).
    rest, extra = text, []
    for term in _TERMS_BY_LENGTH:
        if term in rest:
            extra.append(GLOSSARY[term])
            rest = rest.replace(term, " ")
    if not extra:
        return text
    return f"{text} {' '.join(dict.fromkeys(extra))}"
