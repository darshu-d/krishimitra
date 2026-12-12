from app.lang import detect_language, expand_query


def test_detects_scripts():
    assert detect_language("My paddy has blast") == "en"
    assert detect_language("நெல் இலையில் புள்ளிகள்") == "ta"
    assert detect_language("धान की पत्तियों पर धब्बे") == "hi"
    assert detect_language("1234 ?") == "en"


def test_mixed_script_uses_majority():
    assert detect_language("tomato இலை சுருண்டு போகிறது ஏன்") == "ta"


def test_expansion_adds_english_terms():
    assert "tomato" in expand_query("தக்காளி விலை")
    assert "wheat" in expand_query("गेहूं में रतुआ")


def test_expansion_prefers_longest_match():
    out = expand_query("மண்புழு உரம் தயாரிப்பது எப்படி?")
    assert "vermicompost" in out
    assert "worm borer" not in out


def test_english_query_unchanged():
    assert expand_query("paddy blast") == "paddy blast"
