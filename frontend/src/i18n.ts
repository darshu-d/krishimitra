import type { Lang } from "./api";

export const UI: Record<Lang, Record<string, string>> = {
  en: {
    title: "KrishiMitra",
    subtitle: "Ask about your crop in Tamil, Hindi or English",
    placeholder: "Type your question…",
    send: "Send",
    photo: "Photo",
    record: "Speak",
    stop: "Stop",
    thinking: "Looking it up…",
    sources: "Sources",
    heard: "Heard",
    unsure: "No advisory supports this answer. Please check with your local KVK.",
  },
  ta: {
    title: "கிருஷிமித்ரா",
    subtitle: "உங்கள் பயிர் பற்றி தமிழ், இந்தி அல்லது ஆங்கிலத்தில் கேளுங்கள்",
    placeholder: "உங்கள் கேள்வியை எழுதுங்கள்…",
    send: "அனுப்பு",
    photo: "புகைப்படம்",
    record: "பேசுங்கள்",
    stop: "நிறுத்து",
    thinking: "தேடுகிறேன்…",
    sources: "ஆதாரங்கள்",
    heard: "கேட்டது",
    unsure: "இந்த பதிலுக்கு ஆலோசனை ஆதாரம் இல்லை. உங்கள் அருகிலுள்ள KVK-யை அணுகவும்.",
  },
  hi: {
    title: "कृषिमित्र",
    subtitle: "अपनी फसल के बारे में हिंदी, तमिल या अंग्रेज़ी में पूछें",
    placeholder: "अपना सवाल लिखें…",
    send: "भेजें",
    photo: "फोटो",
    record: "बोलें",
    stop: "रोकें",
    thinking: "खोज रहा हूँ…",
    sources: "स्रोत",
    heard: "सुना",
    unsure: "इस जवाब के लिए कोई सलाह स्रोत नहीं मिला। कृपया अपने नज़दीकी KVK से पूछें।",
  },
};

export const EXAMPLES: Record<Lang, string[]> = {
  en: [
    "My paddy leaves have eye-shaped spots. What should I spray?",
    "Will it rain in Madurai in the next three days?",
    "What is today's tomato price in Madurai mandi?",
  ],
  ta: ["நெல் இலையில் கண் வடிவ புள்ளிகள் உள்ளன. என்ன மருந்து?", "மதுரையில் நாளை மழை வருமா?"],
  hi: ["गेहूं की पत्तियों पर पीली धारियां हैं, क्या करें?", "आज प्याज का मंडी भाव क्या है?"],
};

export const TOOL_LABELS: Record<string, string> = {
  search_advisories: "📚 Advisories",
  get_weather: "🌦 Weather",
  get_mandi_price: "₹ Mandi price",
  diagnose_leaf: "🍃 Leaf diagnosis",
  irrigation_advice: "💧 Irrigation",
};
