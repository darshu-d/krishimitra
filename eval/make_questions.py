"""Writes questions.jsonl, the 100-question evaluation set.

Each row: id, lang, type (advisory | tool | unanswerable), question,
expected_doc (advisory doc id that should be retrieved), expected_tools,
must_include (the answer is correct if it contains every group; a group is a
list of acceptable alternatives).
"""

import json
from pathlib import Path

A = []  # (lang, question, expected_doc, must_include)


def adv(lang, q, doc, *must):
    A.append(
        {
            "type": "advisory",
            "lang": lang,
            "question": q,
            "expected_doc": doc,
            "expected_tools": ["search_advisories"],
            "must_include": [list(m) for m in must],
        }
    )


# --- English advisory questions (50) ---
adv(
    "en",
    "My paddy leaves have eye-shaped spots with grey centres. What should I spray?",
    "paddy-blast",
    ("tricyclazole", "azoxystrobin"),
)
adv(
    "en",
    "What weather conditions favour blast in rice?",
    "paddy-blast",
    ("humid", "humidity", "dew"),
)
adv(
    "en",
    "How do I treat paddy seed against blast before sowing?",
    "paddy-blast",
    ("pseudomonas", "carbendazim"),
)
adv(
    "en",
    "Paddy plants are drying in round patches and there are small brown insects at the base. What is it?",
    "paddy-bph",
    ("planthopper", "hopperburn"),
)
adv(
    "en",
    "Should I spray pyrethroids for brown planthopper?",
    "paddy-bph",
    ("resurgence", "do not", "not"),
)
adv(
    "en",
    "What is the economic threshold for brown planthopper?",
    "paddy-bph",
    ("per tiller", "1 hopper", "2 hoppers"),
)
adv(
    "en",
    "How do I use a leaf colour chart for nitrogen in rice?",
    "paddy-nitrogen",
    ("lcc", "leaf colour chart", "critical"),
)
adv(
    "en",
    "How much urea should I top dress when the LCC reading is low?",
    "paddy-nitrogen",
    ("30 kg", "65 kg"),
)
adv(
    "en",
    "Rice leaves have rusty brown spots and plants are stunted. Which nutrient is missing?",
    "paddy-nitrogen",
    ("zinc",),
)
adv(
    "en",
    "The central shoot of my paddy has dried and pulls out easily. What causes this?",
    "paddy-stem-borer",
    ("stem borer", "dead heart"),
)
adv(
    "en",
    "How can I control yellow stem borer in rice without many chemicals?",
    "paddy-stem-borer",
    ("trichogramma", "light trap", "pheromone"),
)
adv(
    "en",
    "When should I spray insecticide for stem borer in paddy?",
    "paddy-stem-borer",
    ("10 percent", "2 percent"),
)
adv("en", "What spacing is used in SRI paddy cultivation?", "paddy-sri", ("25 cm",))
adv("en", "How old should seedlings be for SRI?", "paddy-sri", ("14", "15"))
adv("en", "How much water can SRI save?", "paddy-sri", ("30 to 40", "40 percent"))
adv(
    "en",
    "Tomato lower leaves have brown spots with rings like a target. What is this and what do I spray?",
    "tomato-early-blight",
    ("early blight", "alternaria"),
    ("mancozeb", "chlorothalonil"),
)
adv(
    "en",
    "How do I prevent early blight in tomato?",
    "tomato-early-blight",
    ("rotate", "rotation", "mulch", "stake"),
)
adv(
    "en",
    "Tomato leaves have black water-soaked patches with white growth underneath after foggy weather.",
    "tomato-late-blight",
    ("late blight", "phytophthora"),
)
adv(
    "en",
    "Which fungicide controls late blight in tomato after symptoms appear?",
    "tomato-late-blight",
    ("metalaxyl",),
)
adv(
    "en",
    "Tomato leaves are curling upwards and plants are stunted. Can I cure it?",
    "tomato-leaf-curl",
    ("virus", "no cure", "whitefl"),
)
adv(
    "en",
    "How do I protect tomato nursery from leaf curl virus?",
    "tomato-leaf-curl",
    ("net", "mesh"),
)
adv(
    "en",
    "How many yellow sticky traps per hectare for whiteflies in tomato?",
    "tomato-leaf-curl",
    ("12",),
)
adv(
    "en",
    "Worms are making holes in my tomato fruits. How to control?",
    "tomato-fruit-borer",
    ("helicoverpa", "fruit borer", "npv", "marigold"),
)
adv(
    "en",
    "How is marigold used as a trap crop in tomato?",
    "tomato-fruit-borer",
    ("16 rows", "one row"),
)
adv(
    "en",
    "Banana leaves have long brown streaks with yellow halo. What should I do?",
    "banana-sigatoka",
    ("sigatoka", "propiconazole"),
)
adv(
    "en",
    "What is the spray schedule for Sigatoka in banana?",
    "banana-sigatoka",
    ("propiconazole",),
    ("mineral oil", "20 to 25"),
)
adv(
    "en",
    "Banana older leaves are yellowing and hanging like a skirt and the cut stem has red streaks.",
    "banana-panama-wilt",
    ("panama", "fusarium", "wilt"),
)
adv(
    "en",
    "How do I manage Fusarium wilt in Rasthali banana?",
    "banana-panama-wilt",
    ("carbendazim", "trichoderma", "pseudomonas"),
)
adv(
    "en",
    "Cotton flowers are not opening and look like rosettes. What pest is this?",
    "cotton-pink-bollworm",
    ("pink bollworm",),
)
adv(
    "en",
    "How many pheromone traps for pink bollworm and what is the action threshold?",
    "cotton-pink-bollworm",
    ("5 per hectare", "8 moths"),
)
adv(
    "en",
    "Groundnut leaves have brown spots with yellow halo. What fungicide?",
    "groundnut-leaf-spot",
    ("mancozeb", "carbendazim", "hexaconazole"),
)
adv(
    "en",
    "What intercrop helps reduce leaf spot in groundnut?",
    "groundnut-leaf-spot",
    ("pearl millet", "sorghum"),
)
adv(
    "en",
    "My maize whorl has ragged holes and sawdust-like frass. What is it?",
    "maize-fall-armyworm",
    ("fall armyworm", "armyworm"),
)
adv(
    "en",
    "What should I spray for fall armyworm in maize?",
    "maize-fall-armyworm",
    ("emamectin", "spinetoram"),
)
adv(
    "en",
    "Is there a low-cost way to control fall armyworm in young maize?",
    "maize-fall-armyworm",
    ("sand", "lime", "neem"),
)
adv(
    "en",
    "Wheat leaves have yellow powdery stripes. What should I do?",
    "wheat-yellow-rust",
    ("yellow rust", "stripe rust"),
    ("propiconazole", "tebuconazole"),
)
adv(
    "en",
    "What is the dose of propiconazole for wheat rust per acre?",
    "wheat-yellow-rust",
    ("200 ml", "1 ml"),
)
adv(
    "en",
    "Chilli leaves are curling downwards and becoming narrow. What is the cause?",
    "chilli-thrips-mites",
    ("mite",),
)
adv(
    "en",
    "How do I control thrips in chilli?",
    "chilli-thrips-mites",
    ("blue sticky", "fipronil", "neem"),
)
adv(
    "en",
    "How much water does drip irrigation save compared with flooding?",
    "drip-irrigation",
    ("40 to 60",),
)
adv("en", "How do I clean clogged drip emitters?", "drip-irrigation", ("acid", "chlorine"))
adv(
    "en",
    "What subsidy is available for drip irrigation in Tamil Nadu?",
    "drip-irrigation",
    ("100 percent",),
)
adv(
    "en",
    "How do I collect a soil sample for testing?",
    "soil-testing",
    ("zig-zag", "15 cm", "v-shaped"),
)
adv("en", "What is the Soil Health Card?", "soil-testing", ("card", "recommendation"))
adv("en", "How do I prepare neem seed kernel extract 5 percent?", "neem-organic", ("5 kg",))
adv("en", "How do I make vermicompost?", "vermicompost", ("earthworm", "eudrilus", "eisenia"))
adv("en", "How much is paid under PM-KISAN every year?", "pm-kisan-pmfby", ("6,000", "6000"))
adv(
    "en",
    "What premium do farmers pay under PMFBY for kharif crops?",
    "pm-kisan-pmfby",
    ("2 percent",),
)
adv(
    "en",
    "What safety precautions should I take while spraying pesticides?",
    "pesticide-safety",
    ("gloves", "mask"),
)
adv(
    "en",
    "Onion leaves have purple patches with yellow margins. What should I spray?",
    "onion-purple-blotch",
    ("mancozeb", "tebuconazole"),
)

# --- Tamil advisory questions (12) ---
adv(
    "ta",
    "நெல் இலையில் கண் வடிவ புள்ளிகள் உள்ளன. என்ன மருந்து தெளிக்க வேண்டும்?",
    "paddy-blast",
    ("tricyclazole", "ட்ரைசைக்ளசோல்", "azoxystrobin"),
)
adv(
    "ta",
    "நெல் வயலில் தத்துப்பூச்சி அதிகமாக உள்ளது. என்ன செய்வது?",
    "paddy-bph",
    ("planthopper", "தத்துப்பூச்சி", "buprofezin"),
)
adv(
    "ta",
    "நெல்லில் தண்டு துளைப்பான் கட்டுப்படுத்துவது எப்படி?",
    "paddy-stem-borer",
    ("trichogramma", "டிரைக்கோகிரம்மா", "light trap", "pheromone"),
)
adv(
    "ta",
    "தக்காளி இலைகள் சுருண்டு செடி வளரவில்லை. என்ன செய்வது?",
    "tomato-leaf-curl",
    ("whitefl", "வெள்ளை ஈ", "virus", "வைரஸ்"),
)
adv(
    "ta",
    "தக்காளி இலையில் வட்ட வட்டமாக பழுப்பு புள்ளிகள். என்ன மருந்து?",
    "tomato-early-blight",
    ("mancozeb", "மான்கோசெப்"),
)
adv(
    "ta",
    "தக்காளி காய்ப்புழு கட்டுப்பாடு எப்படி?",
    "tomato-fruit-borer",
    ("marigold", "சாமந்தி", "npv", "pheromone"),
)
adv(
    "ta",
    "வாழை இலையில் கருப்பு கோடுகள், இலை காய்கிறது. என்ன செய்வது?",
    "banana-sigatoka",
    ("propiconazole", "ப்ரோபிகோனசோல்"),
)
adv(
    "ta",
    "மக்காச்சோளத்தில் படைப்புழு தாக்குதல். என்ன மருந்து?",
    "maize-fall-armyworm",
    ("emamectin", "எமாமெக்டின்", "spinetoram"),
)
adv(
    "ta",
    "நிலக்கடலை இலைப்புள்ளி நோய்க்கு என்ன மருந்து?",
    "groundnut-leaf-spot",
    ("mancozeb", "மான்கோசெப்", "carbendazim", "கார்பென்டாசிம்"),
)
adv("ta", "சொட்டு நீர் பாசனத்துக்கு மானியம் கிடைக்குமா?", "drip-irrigation", ("100",))
adv("ta", "மண்புழு உரம் தயாரிப்பது எப்படி?", "vermicompost", ("earthworm", "மண்புழு", "eudrilus"))
adv("ta", "மண் பரிசோதனைக்கு மாதிரி எடுப்பது எப்படி?", "soil-testing", ("15", "zig", "வி"))

# --- Hindi advisory questions (12) ---
adv(
    "hi",
    "धान की पत्तियों पर आंख जैसे धब्बे हैं, कौन सी दवा छिड़कें?",
    "paddy-blast",
    ("tricyclazole", "ट्राइसाइक्लाज़ोल", "ट्राइसाइक्लाजोल", "azoxystrobin"),
)
adv(
    "hi",
    "धान में तना छेदक कीट का नियंत्रण कैसे करें?",
    "paddy-stem-borer",
    ("trichogramma", "ट्राइकोग्रामा", "फेरोमोन", "pheromone", "light"),
)
adv(
    "hi",
    "गेहूं की पत्तियों पर पीली धारियां हैं, क्या करें?",
    "wheat-yellow-rust",
    ("propiconazole", "प्रोपिकोनाज़ोल", "प्रोपिकोनाजोल"),
)
adv(
    "hi",
    "टमाटर की पत्तियां मुड़ रही हैं और पौधा बौना है।",
    "tomato-leaf-curl",
    ("whitefl", "सफेद मक्खी", "virus", "वायरस"),
)
adv(
    "hi",
    "टमाटर में झुलसा रोग पर कौन सी दवा?",
    "tomato-late-blight",
    ("mancozeb", "मैंकोजेब", "metalaxyl", "मेटालैक्सिल"),
)
adv(
    "hi",
    "मक्का में फॉल आर्मीवर्म के लिए क्या छिड़कें?",
    "maize-fall-armyworm",
    ("emamectin", "इमामेक्टिन", "spinetoram"),
)
adv(
    "hi",
    "कपास में गुलाबी सुंडी का नियंत्रण कैसे करें?",
    "cotton-pink-bollworm",
    ("pheromone", "फेरोमोन", "trichogramma"),
)
adv(
    "hi",
    "मिर्च में थ्रिप्स का नियंत्रण कैसे करें?",
    "chilli-thrips-mites",
    ("blue", "नीले", "fipronil", "neem", "नीम"),
)
adv(
    "hi",
    "पीएम किसान सम्मान निधि में साल में कितना पैसा मिलता है?",
    "pm-kisan-pmfby",
    ("6,000", "6000", "6 हज़ार", "छह हजार"),
)
adv(
    "hi",
    "फसल बीमा में किसान को कितना प्रीमियम देना होता है?",
    "pm-kisan-pmfby",
    ("2 percent", "2%", "2 प्रतिशत"),
)
adv(
    "hi",
    "कीटनाशक छिड़कते समय क्या सावधानी रखें?",
    "pesticide-safety",
    ("gloves", "दस्ताने", "mask", "मास्क"),
)
adv(
    "hi",
    "प्याज की पत्तियों पर बैंगनी धब्बे हैं, क्या करें?",
    "onion-purple-blotch",
    ("mancozeb", "मैंकोजेब", "tebuconazole"),
)

rows = list(A)


def tool(lang, q, tools, *must):
    rows.append(
        {
            "type": "tool",
            "lang": lang,
            "question": q,
            "expected_doc": None,
            "expected_tools": tools,
            "must_include": [list(m) for m in must],
        }
    )


# --- Live-data tool questions (14) ---
tool("en", "Will it rain in Madurai in the next three days?", ["get_weather"], ("madurai",))
tool("en", "What is the weather forecast for Thanjavur?", ["get_weather"], ("thanjavur",))
tool(
    "en",
    "Is it going to rain in Nashik this week? Should I spray today?",
    ["get_weather"],
    ("nashik",),
)
tool("ta", "மதுரையில் நாளை மழை வருமா?", ["get_weather"], ("madurai", "மதுரை"))
tool("hi", "लखनऊ में अगले तीन दिन का मौसम कैसा रहेगा?", ["get_weather"], ("lucknow", "लखनऊ"))
tool(
    "en",
    "What is today's tomato price in Madurai mandi?",
    ["get_mandi_price"],
    ("tomato", "₹", "rs"),
)
tool("en", "What is the onion price in Nashik market?", ["get_mandi_price"], ("onion",))
tool("en", "Current mandi rate for cotton?", ["get_mandi_price"], ("cotton",))
tool("ta", "இன்று தக்காளி விலை என்ன?", ["get_mandi_price"], ("tomato", "தக்காளி"))
tool("hi", "आज प्याज का मंडी भाव क्या है?", ["get_mandi_price"], ("onion", "प्याज"))
tool(
    "en",
    "My soil moisture sensor shows 18% in my tomato field. Should I irrigate?",
    ["irrigation_advice"],
    ("irrigate",),
)
tool(
    "en",
    "Soil moisture is 45% in my paddy field. Do I need to irrigate today?",
    ["irrigation_advice"],
    ("irrigat",),
)
tool(
    "en",
    "The sensor in my groundnut field reads 32% moisture. Should I water?",
    ["irrigation_advice"],
    ("skip", "no need", "not need", "above"),
)
tool(
    "en",
    "Banana field soil moisture is 20%. How much water should I give?",
    ["irrigation_advice"],
    ("mm", "litre"),
)


def unans(lang, q):
    rows.append(
        {
            "type": "unanswerable",
            "lang": lang,
            "question": q,
            "expected_doc": None,
            "expected_tools": [],
            "must_include": [],
        }
    )


# --- Out-of-scope / not in the library (12): the right answer is "I don't know" ---
unans("en", "What is the best variety of saffron for Kashmir?")
unans("en", "How do I treat foot and mouth disease in my cow?")
unans("en", "What is the stock price of Reliance today?")
unans("en", "How do I grow dragon fruit on a terrace?")
unans("en", "What dose of glyphosate kills water hyacinth in a lake?")
unans("en", "How do I control coconut rhinoceros beetle?")
unans("en", "Which apple rootstock is best for high density planting in Himachal?")
unans("en", "How do I get a tractor loan from SBI?")
unans("ta", "ஆட்டுக்கு கோமாரி நோய் வந்தால் என்ன செய்வது?")
unans("ta", "குங்குமப்பூ சாகுபடி செய்வது எப்படி?")
unans("hi", "मुर्गियों में रानीखेत बीमारी का इलाज क्या है?")
unans("hi", "केसर की खेती कैसे करें?")

assert len(rows) == 100, len(rows)
out = Path(__file__).with_name("questions.jsonl")
with out.open("w", encoding="utf-8") as f:
    for i, r in enumerate(rows, 1):
        f.write(json.dumps({"id": f"q{i:03d}", **r}, ensure_ascii=False) + "\n")
print(f"wrote {len(rows)} questions to {out}")
