"""
StoreWise — Onion Spoilage Risk & Sell/Store Decision Tool
Team Neev | CODEAMBLE 2026

Run locally:
    pip install streamlit pillow numpy
    streamlit run storewise_app.py

Prototype notes (also shown in-app under "Technical notes"):
- Risk engine uses a transparent rules-based formula (not a black-box ML
  model) so every recommendation can be explained in plain language.
- Visual spoilage check uses a relative-darkness heuristic: it flags spots
  that are notably darker than THAT photo's own average tone, rather than
  a fixed "brown = bad" rule. This avoids falsely flagging naturally
  dark-skinned onions (e.g. red/purple varieties) as spoiled. It is still
  a heuristic, not a trained model — swap in a Google Teachable Machine
  model (https://teachablemachine.withgoogle.com/) trained on real
  Fresh / Sprouting / Rotting onion photos for production use.
- Government scheme info below is a short, static list of real,
  well-known central schemes relevant to onion farmers. It is NOT
  pulled live from government sources in this prototype — a production
  version would sync with official portals (e-NAM, PMFBY, NAFED) for
  live eligibility and deadlines.
"""

import streamlit as st
import datetime
import json
import streamlit.components.v1 as components

st.set_page_config(page_title="StoreWise", page_icon="🧅", layout="centered")

# ---------- Language toggle ----------
LANG = st.sidebar.selectbox("Language / भाषा / भाषा", ["English", "हिंदी", "मराठी"])

LABELS = {
    "English": {
        "title": "🧅 StoreWise — Onion Sell or Store Advisor",
        "subtitle": "Know when to sell, and when it's safe to wait.",
        "storage_header": "1. Storage Conditions",
        "temp": "Storage Temperature (°C)",
        "humidity": "Storage Humidity (%)",
        "days": "Harvest Date",
        "days_computed": "Days since harvest: {d} days",
        "days_future_warning": "Harvest date is in the future — please pick a past date.",
        "price_header": "2. Market Price",
        "current_price": "Today's Mandi Price (₹/quintal)",
        "expected_price": "Expected Price if You Wait 5 More Days (₹/quintal)",
        "price_note": "Reference: Lasalgaon (Nashik) mandi average, ~₹1,200-1,400/quintal — adjust to your local mandi. Live sync with Agmarknet/data.gov.in is a planned Phase 2 feature.",
        "photo_header": "3. Optional: Upload a Photo of Stored Onions",
        "upload": "Upload photo",
        "uploaded_caption": "Uploaded photo",
        "result_header": "Your Recommendation",
        "risk_label": "Spoilage Risk",
        "reason_label": "Why:",
        "action_label": "Recommended Action:",
        "visual_check": "Visual check:",
        "surface_flagged": "of surface flagged as unusually dark/spotted",
        "sell_now": "If you SELL NOW",
        "wait_days": "If you WAIT 5 days",
        "success_msg": "Waiting looks better even after accounting for {risk} spoilage risk — projected net gain of ₹{gain:.0f}/quintal.",
        "warning_msg": "Selling now is safer — expected spoilage loss from waiting (₹{loss:.0f}/quintal) outweighs the price gain.",
        "schemes_header": "4. Government Schemes & Support for Onion Farmers",
        "schemes_subtitle": "A quick reference — not exhaustive. Check official portals for current eligibility and deadlines.",
        "tech_notes": "Technical notes (prototype limitations)",
        "tech_notes_body": "Thresholds are simplified for demo purposes; a production version would calibrate against real agronomy data per region and onion variety. Government scheme data shown is a static reference list, not a live feed.",
        "ai_loading": "Loading AI model...",
        "ai_analyzing": "Analyzing photo...",
        "ai_result_prefix": "This onion appears to be",
        "ai_confidence_word": "confidence",
        "ai_class_names": {"fresh": "Fresh", "spoiled": "Spoiled", "sprouted": "Sprouted"},
        "risk_reasons": {
            "temp_high": "Temperature ({t}°C) is above the safe storage range (ideally below 25-30°C).",
            "temp_slight": "Temperature ({t}°C) is slightly elevated.",
            "hum_high": "Humidity ({h}%) is high — onions spoil faster in humid conditions.",
            "hum_moderate": "Humidity ({h}%) is moderately high.",
            "days_high": "Stored for {d} days — onions past ~30 days have sharply rising spoilage risk.",
            "days_moderate": "Stored for {d} days — spoilage risk starts increasing after 2 weeks.",
            "all_safe": "Temperature, humidity, and storage duration are all within safe ranges.",
        },
        "visual_results": {
            "spoiled": "Signs of spoilage visible",
            "minor": "Minor blemishes visible",
            "fresh": "Looks fresh",
        },
        "schemes": [
            ("PM-KISAN", "₹6,000/year direct income support for landholding farmer families, paid in 3 installments.", "https://pmkisan.gov.in/"),
            ("PMFBY (Crop Insurance)", "Insurance against yield loss from natural calamities, pests, or disease. Enroll during the notified sowing-season window.", "https://pmfby.gov.in/"),
            ("Price Support Scheme (Onion)", "NAFED procures onions directly from farmers when mandi prices crash below a set threshold, to prevent distress sales.", "https://www.nafed-india.com/"),
            ("e-NAM Registration", "Register to sell produce on the National Agriculture Market for price discovery beyond your local mandi.", "https://enam.gov.in/"),
        ],
    },
    "हिंदी": {
        "title": "🧅 StoreWise — प्याज बेचें या रखें सलाहकार",
        "subtitle": "जानिए कब बेचना है, और कब रुकना सुरक्षित है।",
        "storage_header": "1. भंडारण की स्थिति",
        "temp": "भंडारण तापमान (°C)",
        "humidity": "भंडारण नमी (%)",
        "days": "कटाई की तारीख",
        "days_computed": "कटाई के बाद के दिन: {d} दिन",
        "days_future_warning": "कटाई की तारीख भविष्य में है — कृपया पिछली तारीख चुनें।",
        "price_header": "2. बाजार भाव",
        "current_price": "आज का मंडी भाव (₹/क्विंटल)",
        "expected_price": "5 दिन बाद अनुमानित भाव (₹/क्विंटल)",
        "price_note": "संदर्भ: लासलगांव (नासिक) मंडी औसत, ~₹1,200-1,400/क्विंटल — अपनी स्थानीय मंडी के अनुसार बदलें। Agmarknet/data.gov.in से लाइव सिंक भविष्य की सुविधा है।",
        "photo_header": "3. वैकल्पिक: प्याज की फोटो अपलोड करें",
        "upload": "फोटो अपलोड करें",
        "uploaded_caption": "अपलोड की गई फोटो",
        "result_header": "आपकी सलाह",
        "risk_label": "खराब होने का जोखिम",
        "reason_label": "कारण:",
        "action_label": "सुझाई गई कार्रवाई:",
        "visual_check": "फोटो जांच:",
        "surface_flagged": "सतह असामान्य रूप से गहरी/धब्बेदार पाई गई",
        "sell_now": "अभी बेचें तो",
        "wait_days": "5 दिन रुकें तो",
        "success_msg": "{risk} जोखिम के बावजूद रुकना बेहतर है — अनुमानित लाभ ₹{gain:.0f}/क्विंटल।",
        "warning_msg": "अभी बेचना ज़्यादा सुरक्षित है — रुकने से होने वाला संभावित नुकसान (₹{loss:.0f}/क्विंटल) भाव वृद्धि से ज़्यादा है।",
        "schemes_header": "4. प्याज किसानों के लिए सरकारी योजनाएं",
        "schemes_subtitle": "एक त्वरित संदर्भ — पूर्ण सूची नहीं। मौजूदा पात्रता और तिथियों के लिए आधिकारिक पोर्टल देखें।",
        "tech_notes": "तकनीकी टिप्पणी (प्रोटोटाइप की सीमाएं)",
        "tech_notes_body": "यह प्रदर्शन हेतु सरल किया गया मॉडल है; वास्तविक उत्पाद क्षेत्र और प्याज़ की किस्म के अनुसार डेटा से कैलिब्रेट होगा। योजना जानकारी एक स्थिर संदर्भ सूची है, लाइव फीड नहीं।",
        "ai_loading": "AI मॉडल लोड हो रहा है...",
        "ai_analyzing": "फोटो का विश्लेषण हो रहा है...",
        "ai_result_prefix": "यह प्याज़ लगता है",
        "ai_confidence_word": "विश्वास",
        "ai_class_names": {"fresh": "ताज़ा", "spoiled": "खराब", "sprouted": "अंकुरित"},
        "risk_reasons": {
            "temp_high": "तापमान ({t}°C) सुरक्षित सीमा से अधिक है (आदर्श रूप से 25-30°C से कम)।",
            "temp_slight": "तापमान ({t}°C) थोड़ा अधिक है।",
            "hum_high": "नमी ({h}%) अधिक है — इससे प्याज जल्दी खराब होते हैं।",
            "hum_moderate": "नमी ({h}%) मध्यम रूप से अधिक है।",
            "days_high": "{d} दिनों से भंडारित — 30 दिनों के बाद खराब होने का खतरा तेज़ी से बढ़ता है।",
            "days_moderate": "{d} दिनों से भंडारित — 2 सप्ताह बाद जोखिम बढ़ने लगता है।",
            "all_safe": "तापमान, नमी और भंडारण अवधि — सभी सुरक्षित सीमा में हैं।",
        },
        "visual_results": {
            "spoiled": "खराब होने के संकेत दिखे",
            "minor": "मामूली दाग-धब्बे दिखे",
            "fresh": "ताज़ा दिख रहा है",
        },
        "schemes": [
            ("पीएम-किसान", "भूमिधारक किसान परिवारों के लिए ₹6,000/वर्ष की सीधी आय सहायता, 3 किस्तों में।", "https://pmkisan.gov.in/"),
            ("पीएमएफबीवाई (फसल बीमा)", "प्राकृतिक आपदा, कीट या रोग से उपज हानि पर बीमा। बुवाई सीज़न की अधिसूचित अवधि में पंजीकरण करें।", "https://pmfby.gov.in/"),
            ("मूल्य समर्थन योजना (प्याज)", "जब मंडी भाव तय सीमा से नीचे गिरता है, तो NAFED सीधे किसानों से प्याज खरीदता है।", "https://www.nafed-india.com/"),
            ("ई-नाम पंजीकरण", "स्थानीय मंडी के बाहर बेहतर भाव पाने के लिए राष्ट्रीय कृषि बाज़ार पर पंजीकरण करें।", "https://enam.gov.in/"),
        ],
    },
    "मराठी": {
        "title": "🧅 StoreWise — कांदा विक्री किंवा साठवण सल्लागार",
        "subtitle": "कधी विकायचे आणि कधी थांबणे सुरक्षित आहे ते जाणून घ्या.",
        "storage_header": "1. साठवणुकीची स्थिती",
        "temp": "साठवण तापमान (°C)",
        "humidity": "साठवण आर्द्रता (%)",
        "days": "कापणीची तारीख",
        "days_computed": "कापणीपासूनचे दिवस: {d} दिवस",
        "days_future_warning": "कापणीची तारीख भविष्यातील आहे — कृपया मागील तारीख निवडा.",
        "price_header": "2. बाजारभाव",
        "current_price": "आजचा बाजारभाव (₹/क्विंटल)",
        "expected_price": "5 दिवसांनी अपेक्षित भाव (₹/क्विंटल)",
        "price_note": "संदर्भ: लासलगाव (नाशिक) मंडी सरासरी, ~₹1,200-1,400/क्विंटल — तुमच्या स्थानिक बाजारानुसार बदला. Agmarknet/data.gov.in सह थेट (live) सिंक ही भविष्यातील सुविधा आहे.",
        "photo_header": "3. पर्यायी: कांद्याचा फोटो अपलोड करा",
        "upload": "फोटो अपलोड करा",
        "uploaded_caption": "अपलोड केलेला फोटो",
        "result_header": "तुमची शिफारस",
        "risk_label": "खराब होण्याचा धोका",
        "reason_label": "कारण:",
        "action_label": "शिफारस केलेली कृती:",
        "visual_check": "फोटो तपासणी:",
        "surface_flagged": "पृष्ठभाग असामान्यपणे गडद/डागाळलेला आढळला",
        "sell_now": "आत्ता विकल्यास",
        "wait_days": "5 दिवस थांबल्यास",
        "success_msg": "{risk} धोका असूनही थांबणे फायदेशीर आहे — अंदाजे नफा ₹{gain:.0f}/क्विंटल.",
        "warning_msg": "आत्ता विकणे सुरक्षित आहे — थांबल्याने होणारे संभाव्य नुकसान (₹{loss:.0f}/क्विंटल) भाववाढीपेक्षा जास्त आहे.",
        "schemes_header": "4. कांदा उत्पादक शेतकऱ्यांसाठी सरकारी योजना",
        "schemes_subtitle": "एक द्रुत संदर्भ — संपूर्ण यादी नाही. सद्य पात्रता आणि तारखांसाठी अधिकृत पोर्टल पहा.",
        "tech_notes": "तांत्रिक टिपा (प्रोटोटाइपच्या मर्यादा)",
        "tech_notes_body": "प्रात्यक्षिकासाठी हे मॉडेल सोपे केले आहे; प्रत्यक्ष उत्पादनात प्रदेश आणि कांद्याच्या जातीनुसार खऱ्या कृषी डेटावर आधारित असेल. योजनांची माहिती ही एक स्थिर संदर्भ यादी आहे, थेट (live) फीड नाही.",
        "ai_loading": "AI मॉडेल लोड होत आहे...",
        "ai_analyzing": "फोटोचे विश्लेषण होत आहे...",
        "ai_result_prefix": "हा कांदा दिसतो आहे",
        "ai_confidence_word": "विश्वासार्हता",
        "ai_class_names": {"fresh": "ताजा", "spoiled": "खराब", "sprouted": "अंकुरलेला"},
        "risk_reasons": {
            "temp_high": "तापमान ({t}°C) सुरक्षित मर्यादेपेक्षा जास्त आहे (आदर्शतः 25-30°C पेक्षा कमी).",
            "temp_slight": "तापमान ({t}°C) थोडे जास्त आहे.",
            "hum_high": "आर्द्रता ({h}%) जास्त आहे — त्यामुळे कांदा लवकर खराब होतो.",
            "hum_moderate": "आर्द्रता ({h}%) मध्यम प्रमाणात जास्त आहे.",
            "days_high": "{d} दिवसांपासून साठवलेला — 30 दिवसांनंतर खराब होण्याचा धोका झपाट्याने वाढतो.",
            "days_moderate": "{d} दिवसांपासून साठवलेला — 2 आठवड्यांनंतर धोका वाढू लागतो.",
            "all_safe": "तापमान, आर्द्रता आणि साठवण कालावधी — सर्व सुरक्षित मर्यादेत आहेत.",
        },
        "visual_results": {
            "spoiled": "खराब होण्याची चिन्हे दिसली",
            "minor": "किरकोळ डाग दिसले",
            "fresh": "ताजा दिसत आहे",
        },
        "schemes": [
            ("पीएम-किसान", "जमीनधारक शेतकरी कुटुंबांसाठी ₹6,000/वर्ष थेट उत्पन्न सहाय्य, 3 हप्त्यांमध्ये.", "https://pmkisan.gov.in/"),
            ("पीएमएफबीवाय (पीक विमा)", "नैसर्गिक आपत्ती, कीड किंवा रोगामुळे होणाऱ्या उत्पादन हानीवर विमा. पेरणी हंगामाच्या अधिसूचित कालावधीत नोंदणी करा.", "https://pmfby.gov.in/"),
            ("भाव स्थिरीकरण योजना (कांदा)", "बाजारभाव ठराविक मर्यादेखाली घसरल्यास NAFED शेतकऱ्यांकडून थेट कांदा खरेदी करते.", "https://www.nafed-india.com/"),
            ("ई-नाम नोंदणी", "स्थानिक बाजारपेठेबाहेर चांगला भाव मिळवण्यासाठी राष्ट्रीय कृषी बाजारावर नोंदणी करा.", "https://enam.gov.in/"),
        ],
    },
}
L = LABELS[LANG]

# ---------- Custom styling ----------
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #fdf8f0 0%, #f7f2e8 100%);
    }
    .block-container {
        padding-top: 2rem;
        max-width: 780px;
    }
    #storewise-banner {
        background: linear-gradient(120deg, #8B4513 0%, #C97A2B 55%, #E8A33D 100%);
        border-radius: 16px;
        padding: 28px 32px;
        margin-bottom: 24px;
        box-shadow: 0 6px 18px rgba(139,69,19,0.25);
    }
    #storewise-banner h1 {
        color: #fff !important;
        font-size: 2rem;
        margin: 0 0 6px 0;
        font-weight: 800;
    }
    #storewise-banner p {
        color: #fdf0dc !important;
        font-size: 1rem;
        margin: 0;
    }
    h2 {
        color: #8B4513 !important;
        font-weight: 700 !important;
        border-bottom: 2px solid #E8A33D;
        padding-bottom: 6px;
        margin-top: 1.8rem !important;
    }
    div[data-testid="stMetric"] {
        background: #ffffff;
        border-radius: 12px;
        padding: 14px 16px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        border: 1px solid #f0e4d0;
    }
    .stSlider [role="slider"] {
        background-color: #C97A2B !important;
    }
    .scheme-card {
        background: #ffffff;
        border: 1px solid #f0e4d0;
        border-left: 5px solid #C97A2B;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 10px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.05);
    }
    .scheme-name { font-size: 16px; font-weight: 700; color: #8B4513; }
    .scheme-name a { color: #8B4513; text-decoration: none; }
    .scheme-name a:hover { text-decoration: underline; }
    .scheme-desc { font-size: 14px; color: #555; margin-top: 4px; }
    div[data-testid="stExpander"] {
        border: 1px solid #f0e4d0;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown(
    f"""<div id="storewise-banner"><h1>{L['title']}</h1><p>{L['subtitle']}</p></div>""",
    unsafe_allow_html=True,
)

# ---------- 1. Storage conditions ----------
st.header(L["storage_header"])
col1, col2, col3 = st.columns(3)
with col1:
    temp = st.slider(L["temp"], min_value=5, max_value=45, value=28)
with col2:
    humidity = st.slider(L["humidity"], min_value=20, max_value=100, value=65)
with col3:
    default_harvest_date = datetime.date.today() - datetime.timedelta(days=15)
    harvest_date = st.date_input(L["days"], value=default_harvest_date,
                                  max_value=datetime.date.today())
    days_since_harvest = (datetime.date.today() - harvest_date).days
    if days_since_harvest < 0:
        st.warning(L["days_future_warning"])
        days_since_harvest = 0
    else:
        st.caption(L["days_computed"].format(d=days_since_harvest))

# ---------- 2. Market price ----------
st.header(L["price_header"])
col4, col5 = st.columns(2)
with col4:
    current_price = st.slider(L["current_price"], min_value=500, max_value=4000, value=1300, step=50)
with col5:
    expected_price = st.slider(L["expected_price"], min_value=500, max_value=4000, value=1450, step=50)
st.caption(L["price_note"])

# ---------- 3. Optional photo check (real trained AI model) ----------
st.header(L["photo_header"])
st.caption("Powered by a Teachable Machine model trained on real onion photos.")

TM_MODEL_URL = "https://teachablemachine.withgoogle.com/models/gBzQBkY4o/"
CLASS_NAME_MAP_JSON = json.dumps(L["ai_class_names"])

tm_component_html = f"""
<div style="font-family: 'Source Sans Pro', sans-serif; padding: 4px;">
  <input type="file" id="tm-upload" accept="image/*"
         style="margin-bottom: 12px; font-size: 14px;">
  <div>
    <img id="tm-preview" style="max-width: 220px; border-radius: 10px; display:none; margin-bottom: 14px;
         box-shadow: 0 2px 8px rgba(0,0,0,0.15);">
  </div>
  <div id="tm-status" style="color: #555; font-size: 14px;"></div>
  <div id="tm-results" style="margin-top: 10px;"></div>
</div>

<script src="https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@1.3.1/dist/tf.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@teachablemachine/image@0.8/dist/teachablemachine-image.min.js"></script>
<script>
  const URL = "{TM_MODEL_URL}";
  const CLASS_NAMES = {CLASS_NAME_MAP_JSON};
  const RESULT_PREFIX = "{L['ai_result_prefix']}";
  const CONFIDENCE_WORD = "{L['ai_confidence_word']}";
  let tmModel = null;

  function translateClass(name) {{
    const key = name.trim().toLowerCase();
    return CLASS_NAMES[key] || name;
  }}

  async function ensureModel() {{
    if (tmModel === null) {{
      document.getElementById("tm-status").innerText = "{L['ai_loading']}";
      const modelURL = URL + "model.json";
      const metadataURL = URL + "metadata.json";
      tmModel = await tmImage.load(modelURL, metadataURL);
    }}
    return tmModel;
  }}

  document.getElementById("tm-upload").addEventListener("change", async function(e) {{
    const file = e.target.files[0];
    if (!file) return;

    const preview = document.getElementById("tm-preview");
    const reader = new FileReader();
    reader.onload = async function(evt) {{
      preview.src = evt.target.result;
      preview.style.display = "block";

      preview.onload = async function() {{
        document.getElementById("tm-status").innerText = "{L['ai_analyzing']}";
        document.getElementById("tm-results").innerHTML = "";
        const model = await ensureModel();
        const predictions = await model.predict(preview);
        predictions.sort((a, b) => b.probability - a.probability);

        const top = predictions[0];
        const pct = (top.probability * 100).toFixed(1);
        const label = translateClass(top.className);

        const key = top.className.trim().toLowerCase();
        let color = "#2563eb";
        if (key.includes("fresh")) color = "#16a34a";
        else if (key.includes("spoil") || key.includes("rot")) color = "#dc2626";
        else if (key.includes("sprout")) color = "#d97706";

        document.getElementById("tm-status").innerText = "";
        document.getElementById("tm-results").innerHTML = `
          <div style="background:${{color}}15; border-left: 5px solid ${{color}};
                      border-radius: 8px; padding: 14px 18px;">
            <span style="font-size:16px; color:#222;">${{RESULT_PREFIX}}
              <strong style="color:${{color}};">${{label}}</strong>
              (${{pct}}% ${{CONFIDENCE_WORD}})
            </span>
          </div>`;
      }};
    }};
    reader.readAsDataURL(file);
  }});
</script>
"""

components.html(tm_component_html, height=420, scrolling=True)
st.caption("Note: this AI check runs independently and is not yet wired into the numeric risk "
           "score below — treat it as a second opinion alongside the storage-condition risk engine.")


def spoilage_risk_engine(temp_c, humidity_pct, days, lang_dict):
    """Transparent, rules-based spoilage risk score for onions."""
    score = 0
    reasons = []
    R = lang_dict["risk_reasons"]

    if temp_c > 30:
        score += 35
        reasons.append(R["temp_high"].format(t=temp_c))
    elif temp_c > 25:
        score += 15
        reasons.append(R["temp_slight"].format(t=temp_c))

    if humidity_pct > 75:
        score += 35
        reasons.append(R["hum_high"].format(h=humidity_pct))
    elif humidity_pct > 60:
        score += 15
        reasons.append(R["hum_moderate"].format(h=humidity_pct))

    if days > 30:
        score += 30
        reasons.append(R["days_high"].format(d=days))
    elif days > 15:
        score += 15
        reasons.append(R["days_moderate"].format(d=days))

    score = min(score, 100)

    if score >= 60:
        risk_level = "High"
    elif score >= 30:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    if not reasons:
        reasons.append(R["all_safe"])

    return risk_level, score, reasons


# ---------- Run engine + display recommendation ----------
st.header(L["result_header"])

risk_level, risk_score, reasons = spoilage_risk_engine(temp, humidity, days_since_harvest, L)

risk_color = {"Low": "green", "Medium": "orange", "High": "red"}[risk_level]
st.markdown(f"### {L['risk_label']}: :{risk_color}[{risk_level}]  ({risk_score}/100)")

st.write(f"**{L['reason_label']}**")
for r in reasons:
    st.write(f"- {r}")

# Sell vs store comparison
loss_pct = {"Low": 0.02, "Medium": 0.10, "High": 0.25}[risk_level]
projected_loss = expected_price * loss_pct
net_if_wait = expected_price - projected_loss
net_if_sell_now = current_price

st.write("---")
colA, colB = st.columns(2)
with colA:
    st.metric(L["sell_now"], f"₹{net_if_sell_now}/quintal")
with colB:
    st.metric(L["wait_days"], f"₹{net_if_wait:.0f}/quintal",
              delta=f"{net_if_wait - net_if_sell_now:.0f}")

st.write(f"**{L['action_label']}**")
if net_if_wait > net_if_sell_now:
    st.success(L["success_msg"].format(risk=risk_level.lower(), gain=net_if_wait - net_if_sell_now))
else:
    st.warning(L["warning_msg"].format(loss=projected_loss))

# ---------- 4. Government schemes ----------
st.write("---")
st.header(L["schemes_header"])
st.caption(L["schemes_subtitle"])
for name, desc, url in L["schemes"]:
    st.markdown(
        f"""
        <div class="scheme-card">
            <div class="scheme-name">🔗 <a href="{url}" target="_blank">{name}</a></div>
            <div class="scheme-desc">{desc}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ---------- Technical notes (collapsed, not front-and-center) ----------
with st.expander(L["tech_notes"]):
    st.caption(L["tech_notes_body"])