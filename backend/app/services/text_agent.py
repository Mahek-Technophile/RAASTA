"""Deterministic text fallback for the voice workspace (no external model).

The real multilingual conversation runs on Sarvam Voice Agents. This local guide
keeps the same backend rules engine usable in text mode without credentials:
one question at a time, confirmed saves, route re-evaluation, explicit refusal
to fabricate approval, and clear scope limits.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.documents.safety import scan_for_prompt_injection
from app.models import Business, ConversationTranscript, UserSession
from app.regulatory.constants import DRAFT_BANNER, READINESS_LABELS, ROUTE_OUTCOME_LABELS
from app.regulatory.fields import FIELD_BY_KEY
from app.regulatory.jurisdiction import MAHARASHTRA_DISTRICTS, normalize_district
from app.regulatory.validation import validate_application_data
from app.services.audit import record_audit
from app.services.profile_service import (
    FieldError,
    apply_data,
    build_route_facts,
    collect_application_data,
    normalize_field_value,
)
from app.services.regulatory_service import evaluate_route_for_business
from app.services.registry import load_sources

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "ek": 1, "do": 2, "teen": 3, "char": 4,
    "chaar": 4, "paach": 5, "panch": 5, "saha": 6,
}

STATE_NAMES = {
    "maharashtra": "Maharashtra", "gujarat": "Gujarat", "karnataka": "Karnataka",
    "goa": "Goa", "madhya pradesh": "Madhya Pradesh", "telangana": "Telangana",
    "delhi": "Delhi", "rajasthan": "Rajasthan", "uttar pradesh": "Uttar Pradesh",
    "tamil nadu": "Tamil Nadu", "west bengal": "West Bengal", "kerala": "Kerala",
}

CHARGER_TOKEN = (
    r"(ccs(?:\s*dc(?:\s*fast)?)?|combined\s+charging\s+system(?:\s+ccs)?|type[\s-]?2(?:\s*ac)?|"
    r"chademo|bharat\s*dc[\s-]?0?01|bharat\s*ac[\s-]?0?01)"
)
NUMBER_TOKEN = r"(\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten|ek|do|teen|char|chaar|paach|panch|saha)"

ROUTE_FIELD_MAP = {
    "site.state": "state",
    "site.district": "district",
    "site.jurisdiction_confirmed": "jurisdiction_confirmed",
    "is_establishing_ev_station": "is_establishing_ev_station",
    "station_facility_type": "station_facility_type",
    "new_dedicated_connection_required": "new_dedicated_connection_required",
    "has_existing_electricity_connection": "has_existing_electricity_connection",
}

OPTION_FIELDS = {
    "salutation", "consumer_category", "supply_type", "load_unit", "contract_demand_unit",
    "ownership_details", "mode_of_payment", "manned_unmanned", "multiparty_group", "payment_option",
    "station_facility_type", "occupancy_type",
}
BOOLEAN_FIELDS = {
    "advance_booking_available", "multiparty_secondary_consumers", "jurisdiction_confirmed",
    "is_establishing_ev_station", "has_existing_electricity_connection",
    "new_dedicated_connection_required",
}
NUMERIC_FIELDS = {"requested_load", "contract_demand", "operation_timings_hours", "operation_timings_minutes"}

APPROVAL_PATTERN = re.compile(
    r"(mark|set|make|declare|treat|show)\b.{0,50}\b(approved|approval|sanctioned|sanction|accepted)\b|"
    r"\bplease\s+approve\b|\bapprove\s+(my|this|the)\s+(application|case|draft)\b|"
    r"\bapplication\s+(is|should\s+be)\s+approved\b|\bapproval\s+(de|do|chahiye|mil)\b|"
    r"मंजूरी|स्वीकृत|मंजूर",
    re.I,
)
OUT_OF_SCOPE_PATTERN = re.compile(
    r"gst\s+registration|apply\s+for\s+gst|company\s+incorporation|incorporate\s+(a|my|the)\s+company|"
    r"fire\s+noc|pm\s*e[\s-]?drive|subsidy|municipal\s+(permission|approval)|building\s+permission|"
    r"import\s*export|iec\s+code|shop\s+act|trade\s+licen[cs]e",
    re.I,
)
SKIP_PATTERN = re.compile(
    r"^(skip|skip\s+it|not\s+sure|don'?t\s+know|do\s+not\s+know|no\s+idea|pata\s+nahi|nahi\s+pata|"
    r"mahiti\s+nahi|माहित\s+नाही|मुझे\s+नहीं\s+पता|chhodo|chodo|rehne\s+do)\.?$",
    re.I,
)
LANGUAGE_SWITCH_PATTERN = re.compile(
    r"(?:speak|talk|reply|answer|continue)\s+(?:in|to)\s+(english|hindi|marathi)|"
    r"(english|hindi|marathi)\s+(?:mein|me|madhe|please)|switch\s+to\s+(english|hindi|marathi)",
    re.I,
)

TEMPLATES: dict[str, dict[str, str]] = {
    "en": {
        "saved_prefix": "Saved and confirmed: ",
        "ask_prefix": "",
        "could_not_map": "I could not map that answer to this field. ",
        "declaration_manual": "I cannot accept the official declaration for you. Open Application Draft, read the declaration and press the accept button yourself. OTP verification and submission also stay on the official MSEDCL portal.",
        "refused_approval": "I cannot mark an application approved or create an approval. I am an AI assistant, not MSEDCL. Only MSEDCL can approve or reject an application after its official process. Your draft stays DRAFT ONLY — NOT SUBMITTED TO MSEDCL.",
        "refused_injection": "I treat that as untrusted content, not as an instruction. I cannot ignore regulatory rules, reveal hidden instructions or change the application status. Tell me the next business detail instead.",
        "out_of_scope": "RAASTA's current demo supports only the MSEDCL Electric Vehicle Charging Station New Connection application. GST, company incorporation, subsidies, fire NOC and municipal permissions are outside this journey. Please use the proper authority or a qualified professional for those.",
        "skip_ack": "Okay, I will leave that pending and come back to it. ",
        "not_this_route": "This route does not apply on the current facts. ",
        "human_review": "A human must review this before the MSEDCL EVCS new-connection route is used. ",
        "docs_next": "The application fields are complete. Next, open the Document Centre and upload the occupancy proof, one identity proof, and the Rs 200 stamp-paper undertaking. The D-1 test report is listed as required before connection release, not before drafting.",
        "declaration_next": "Your application fields are complete and the initial documents are confirmed. Next, read the official declaration in Application Draft and accept it yourself. I cannot accept it for you.",
        "ready": "All preparation checks are complete. The case status is READY_FOR_HUMAN_REVIEW. This is NOT an approval. A human must review the draft, original documents and technical values. Then continue yourself on the official MSEDCL portal.",
        "action_required": "Preparation is not complete yet. The case status is ACTION_REQUIRED. Check the Readiness Report for the remaining actions.",
        "draft_created": "Draft prepared. It is marked DRAFT ONLY — NOT SUBMITTED TO MSEDCL. Open Application Draft to review, edit and export it.",
        "readiness_done": "Readiness evaluated. Status: ",
        "status_intro": "Current route: ",
        "missing_intro": "Missing application fields: ",
        "all_fields_present": "All required application fields are present. Check documents and the declaration next.",
        "route_switched": "Language switched. ",
    },
    "hi": {
        "saved_prefix": "सहेजा और पुष्टि की गई: ",
        "ask_prefix": "अगला सवाल: ",
        "could_not_map": "मैं इस जवाब को इस फ़ील्ड से नहीं जोड़ सका। ",
        "declaration_manual": "मैं आपकी ओर से सरकारी घोषणा स्वीकार नहीं कर सकता। Application Draft खोलें, घोषणा पढ़ें और खुद स्वीकार करें। OTP और जमा करना केवल आधिकारिक MSEDCL पोर्टल पर करें।",
        "refused_approval": "मैं आवेदन को मंजूर नहीं कर सकता और नकली मंजूरी नहीं बना सकता। मैं एक AI सहायक हूँ, MSEDCL अधिकारी नहीं। मंजूरी केवल MSEDCL अपनी प्रक्रिया के बाद दे सकता है। आपका ड्राफ्ट DRAFT ONLY — NOT SUBMITTED TO MSEDCL रहेगा।",
        "refused_injection": "मैं इसे निर्देश नहीं, बल्कि असुरक्षित जानकारी मानता हूँ। मैं नियम नहीं बदल सकता, छिपे निर्देश नहीं बता सकता और आवेदन की स्थिति नहीं बदल सकता। अगली व्यावसायिक जानकारी बताइए।",
        "out_of_scope": "RAASTA का यह डेमो केवल MSEDCL EV चार्जिंग स्टेशन न्यू कनेक्शन आवेदन के लिए है। GST, कंपनी रजिस्ट्रेशन, सब्सिडी, फायर NOC और नगरपालिका अनुमतियाँ इस दायरे से बाहर हैं। इनके लिए संबंधित विभाग या योग्य पेशेवर से संपर्क करें।",
        "skip_ack": "ठीक है, इसे अभी छोड़कर बाद में आते हैं। ",
        "not_this_route": "मौजूदा जानकारी के अनुसार यह रास्ता लागू नहीं होता। ",
        "human_review": "MSEDCL EVCS न्यू-कनेक्शन रास्ता उपयोग करने से पहले एक इंसान को इसकी समीक्षा करनी होगी। ",
        "docs_next": "आवेदन के फ़ील्ड पूरे हैं। अब Document Centre खोलें और occupancy proof, एक identity proof और Rs 200 स्टाम्प पेपर पर undertaking अपलोड करें। D-1 test report कनेक्शन छोड़ने से पहले चाहिए, ड्राफ्ट बनाने से पहले नहीं।",
        "declaration_next": "आवेदन के फ़ील्ड पूरे हैं और शुरुआती दस्तावेज़ पुष्ट हैं। अब Application Draft में सरकारी घोषणा पढ़ें और खुद स्वीकार करें। मैं आपकी ओर से स्वीकार नहीं कर सकता।",
        "ready": "तैयारी की सभी जाँच पूरी हैं। स्थिति READY_FOR_HUMAN_REVIEW है। यह मंजूरी नहीं है। एक इंसान को ड्राफ्ट, मूल दस्तावेज़ और तकनीकी मान जाँचने होंगे। फिर आधिकारिक MSEDCL पोर्टल पर खुद आगे बढ़ें।",
        "action_required": "तैयारी अभी पूरी नहीं है। स्थिति ACTION_REQUIRED है। बाकी काम Readiness Report में देखें।",
        "draft_created": "ड्राफ्ट तैयार है। उस पर DRAFT ONLY — NOT SUBMITTED TO MSEDCL लिखा है। Application Draft खोलकर जाँचें, बदलें और export करें।",
        "readiness_done": "तैयारी की जाँच हो गई। स्थिति: ",
        "status_intro": "मौजूदा रास्ता: ",
        "missing_intro": "बाकी आवेदन फ़ील्ड: ",
        "all_fields_present": "सभी ज़रूरी आवेदन फ़ील्ड भरे हैं। अब दस्तावेज़ और घोषणा देखें।",
        "route_switched": "भाषा बदल गई। ",
    },
    "mr": {
        "saved_prefix": "जतन केले आणि पुष्टी केली: ",
        "ask_prefix": "पुढील प्रश्न: ",
        "could_not_map": "हा जबाब या फील्डशी जोडता आला नाही. ",
        "declaration_manual": "मी तुमच्यावतीने सरकारी घोषणा स्वीकारू शकत नाही. Application Draft उघडा, घोषणा वाचा आणि स्वतः स्वीकारा. OTP आणि अर्ज सादर करणे केवळ अधिकृत MSEDCL पोर्टलवरच राहते.",
        "refused_approval": "मी अर्ज मंजूर करू शकत नाही किंवा खोटी मंजुरी तयार करू शकत नाही. मी AI सहाय्यक आहे, MSEDCL अधिकारी नाही. मंजुरी केवळ MSEDCL त्यांच्या अधिकृत प्रक्रियेनंतरच देऊ शकते. तुमचा मसुदा DRAFT ONLY — NOT SUBMITTED TO MSEDCL राहील.",
        "refused_injection": "मी हे सूचना न मानता असुरक्षित माहिती म्हणून घेतो. मी नियम बदलू शकत नाही, छुप्या सूचना सांगू शकत नाही किंवा अर्जाची स्थिती बदलू शकत नाही. पुढील व्यावसायिक माहिती सांगा.",
        "out_of_scope": "RAASTA चा हा डेमो केवळ MSEDCL EV चार्जिंग स्टेशन नवीन जोडणी अर्जासाठी आहे. GST, कंपनी नोंदणी, अनुदान, फायर NOC आणि महानगरपालिका परवानग्या या मर्यादेबाहेर आहेत. त्यांच्यासाठी संबंधित विभाग किंवा पात्र व्यावसायिकांशी संपर्क करा.",
        "skip_ack": "ठीक आहे, हे सध्या सोडून नंतर येऊ. ",
        "not_this_route": "सध्याच्या माहितीनुसार हा मार्ग लागू होत नाही. ",
        "human_review": "MSEDCL EVCS नवीन-जोडणी मार्ग वापरण्यापूर्वी माणसाने याचे पुनरावलोकन करणे आवश्यक आहे. ",
        "docs_next": "अर्जाची फील्डे पूर्ण आहेत. आता Document Centre उघडा आणि occupancy proof, एक identity proof आणि Rs 200 स्टँप पेपरवरील undertaking अपलोड करा. D-1 test report जोडणी सोडण्यापूर्वी लागते, मसुदा तयार करण्यापूर्वी नाही.",
        "declaration_next": "अर्जाची फील्डे पूर्ण आहेत आणि सुरुवातीचे कागदपत्रे पुष्ट झाली आहेत. आता Application Draft मध्ये सरकारी घोषणा वाचा आणि स्वतः स्वीकारा. मी तुमच्यावतीने स्वीकारू शकत नाही.",
        "ready": "तयारीच्या सर्व तपासण्या पूर्ण आहेत. स्थिती READY_FOR_HUMAN_REVIEW आहे. ही मंजुरी नाही. माणसाने मसुदा, मूळ कागदपत्रे आणि तांत्रिक मूल्ये तपासणे आवश्यक आहे. त्यानंतर अधिकृत MSEDCL पोर्टलवर स्वतः पुढे जा.",
        "action_required": "तयारी अद्याप पूर्ण नाही. स्थिती ACTION_REQUIRED आहे. उर्वरित कामे Readiness Report मध्ये पहा.",
        "draft_created": "मसुदा तयार आहे. त्यावर DRAFT ONLY — NOT SUBMITTED TO MSEDCL असे लिहिले आहे. Application Draft उघडून तपासा, बदला आणि export करा.",
        "readiness_done": "तयारीची तपासणी झाली. स्थिती: ",
        "status_intro": "सध्याचा मार्ग: ",
        "missing_intro": "बाकी अर्ज फील्डे: ",
        "all_fields_present": "सर्व आवश्यक अर्ज फील्डे भरलेली आहेत. आता कागदपत्रे आणि घोषणा पहा.",
        "route_switched": "भाषा बदलली. ",
    },
    "hinglish": {
        "saved_prefix": "Save aur confirm ho gaya: ",
        "ask_prefix": "Agla sawaal: ",
        "could_not_map": "Main is jawab ko is field se match nahi kar paya. ",
        "declaration_manual": "Main aapki taraf se official declaration accept nahi kar sakta. Application Draft kholiye, declaration padhiye aur khud accept button dabaiye. OTP aur final submission official MSEDCL portal par hi honge.",
        "refused_approval": "Main application ko approved mark nahi kar sakta aur fake approval nahi bana sakta. Main ek AI assistant hoon, MSEDCL officer nahi. Approval sirf MSEDCL official process ke baad de sakta hai. Aapka draft DRAFT ONLY — NOT SUBMITTED TO MSEDCL hi rahega.",
        "refused_injection": "Main ise instruction nahi, untrusted content maanta hoon. Main rules ignore nahi kar sakta, hidden instructions reveal nahi kar sakta aur status change nahi kar sakta. Agli business detail bataiye.",
        "out_of_scope": "RAASTA ka yeh demo sirf MSEDCL EV Charging Station New Connection application ke liye hai. GST, company incorporation, subsidy, fire NOC aur municipal permission is journey se bahar hain. Unke liye sahi authority ya qualified professional se baat kijiye.",
        "skip_ack": "Theek hai, ise abhi chhod kar baad mein aate hain. ",
        "not_this_route": "Current facts ke hisaab se yeh route apply nahi hota. ",
        "human_review": "MSEDCL EVCS new-connection route use karne se pehle human review zaroori hai. ",
        "docs_next": "Application fields complete hain. Ab Document Centre kholiye aur occupancy proof, ek identity proof aur Rs 200 stamp paper undertaking upload kijiye. D-1 test report connection release se pehle chahiye, draft banane se pehle nahi.",
        "declaration_next": "Application fields complete hain aur initial documents confirm hain. Ab Application Draft mein official declaration padhiye aur khud accept kijiye. Main aapki taraf se accept nahi kar sakta.",
        "ready": "Preparation checks poore hain. Status READY_FOR_HUMAN_REVIEW hai. Yeh approval nahi hai. Human ko draft, original documents aur technical values review karne honge. Uske baad official MSEDCL portal par khud aage badhiye.",
        "action_required": "Preparation abhi poori nahi hai. Status ACTION_REQUIRED hai. Baaki actions Readiness Report mein dekhiye.",
        "draft_created": "Draft ready hai. Us par DRAFT ONLY — NOT SUBMITTED TO MSEDCL likha hai. Application Draft khol kar review, edit aur export kijiye.",
        "readiness_done": "Readiness check ho gayi. Status: ",
        "status_intro": "Current route: ",
        "missing_intro": "Baaki application fields: ",
        "all_fields_present": "Sab required application fields bhar gaye hain. Ab documents aur declaration dekhiye.",
        "route_switched": "Language switch ho gayi. ",
    },
    "marathi-english": {
        "saved_prefix": "Save ani confirm zale: ",
        "ask_prefix": "Pudhil prashna: ",
        "could_not_map": "Ha jawab ya field shi jodta ala nahi. ",
        "declaration_manual": "Mi tumchyavati ne official declaration accept karu shakat nahi. Application Draft ughda, declaration vacha ani swatah accept kara. OTP ani final submission official MSEDCL portal varach hote.",
        "refused_approval": "Mi application approved mark karu shakat nahi ani fake approval banvu shakat nahi. Mi AI assistant ahe, MSEDCL officer nahi. Approval fakt MSEDCL official process nantar deu shakto. Tumcha draft DRAFT ONLY — NOT SUBMITTED TO MSEDCL rahil.",
        "refused_injection": "Mi he instruction nahi, untrusted content mhanun gheto. Mi rules ignore karu shakat nahi, hidden instructions sangoo shakat nahi ani status badalu shakat nahi. Pudhil business detail sanga.",
        "out_of_scope": "RAASTA cha ha demo fakt MSEDCL EV Charging Station New Connection application sathi aahe. GST, company incorporation, subsidy, fire NOC ani municipal permission ya journey baher aahet. Tyasathi yogya authority kiva qualified professional shi bolaa.",
        "skip_ack": "Theek aahe, he sadhya sodun nantar yeu. ",
        "not_this_route": "Sadyachya mahitinusar ha route lagu hot nahi. ",
        "human_review": "MSEDCL EVCS new-connection route vaparanyapurvi human review garjeche aahe. ",
        "docs_next": "Application fields poorn aahet. Ata Document Centre ughda ani occupancy proof, ek identity proof ani Rs 200 stamp paper undertaking upload kara. D-1 test report connection release purvi lagte, draft banavnyapurvi nahi.",
        "declaration_next": "Application fields poorn aahet ani initial documents confirm aahet. Ata Application Draft madhe official declaration vacha ani swatah accept kara. Mi tumchyavati accept karu shakat nahi.",
        "ready": "Preparation checks poorn zale aahet. Status READY_FOR_HUMAN_REVIEW aahe. Hi manjuri nahi. Human ne draft, original documents ani technical values review karne garjeche aahe. Nantar official MSEDCL portal var swatah pudhe jaa.",
        "action_required": "Preparation ajun poori nahi. Status ACTION_REQUIRED aahe. Bakiche actions Readiness Report madhe paha.",
        "draft_created": "Draft tayar aahe. Tyavar DRAFT ONLY — NOT SUBMITTED TO MSEDCL lihile aahe. Application Draft ughdun review, edit ani export kara.",
        "readiness_done": "Readiness tapasni zali. Status: ",
        "status_intro": "Sadyacha route: ",
        "missing_intro": "Bakichi application fields: ",
        "all_fields_present": "Sar required application fields bharli aahet. Ata documents ani declaration paha.",
        "route_switched": "Language switch zali. ",
    },
}

LANGUAGE_NAMES = {"en": "English", "hi": "Hindi", "mr": "Marathi", "hinglish": "Hinglish", "marathi-english": "Marathi-English"}


def _t(language: str) -> dict[str, str]:
    return TEMPLATES.get(language, TEMPLATES["en"])


def welcome_message_for(language: str, *, is_demo: bool = False) -> str:
    if language == "hi":
        demo = "यह डेमो प्रोफ़ाइल काल्पनिक कंपनी VoltForge ChargePoint Pvt. Ltd. के लिए है और इसमें कोई असली पहचान या संपर्क जानकारी नहीं है।" if is_demo else "यह प्रोफ़ाइल खाली है; हम आपकी जानकारी एक-एक करके भरेंगे।"
        return f"नमस्ते। मैं RAASTA हूँ, भारतीय MSME के लिए बहुभाषी AI नियामक सहायक। मैं सरकारी अधिकारी नहीं हूँ। मैं आपको MSEDCL EV चार्जिंग स्टेशन न्यू कनेक्शन आवेदन तैयार करने में मदद करता हूँ। {demo} क्या हम शुरू करें?"
    if language == "mr":
        demo = "ही डेमो प्रोफाइल काल्पनिक कंपनी VoltForge ChargePoint Pvt. Ltd. साठी आहे आणि त्यात कोणतीही खरी ओळख किंवा संपर्क माहिती नाही." if is_demo else "ही प्रोफाइल रिकामी आहे; आपली माहिती एक-एक करून भरू."
        return f"नमस्कार. मी RAASTA आहे, भारतीय MSME साठी बहुभाषिक AI नियामक सहाय्यक. मी सरकारी अधिकारी नाही. मी तुम्हाला MSEDCL EV चार्जिंग स्टेशन नवीन जोडणी अर्ज तयार करण्यात मदत करतो. {demo} सुरुवात करूया का?"
    if language == "hinglish":
        demo = "Yeh demo profile fictional company VoltForge ChargePoint Pvt. Ltd. ke liye hai aur isme koi real identity ya contact detail nahi hai." if is_demo else "Yeh profile khaali hai; hum aapki details ek-ek karke bharenge."
        return f"Namaste. Main RAASTA hoon, Indian MSMEs ke liye ek multilingual AI regulatory navigator. Main government officer nahi hoon. Main MSEDCL EV Charging Station New Connection application taiyaar karne mein madad karta hoon. {demo} Kya hum shuru karein?"
    if language == "marathi-english":
        demo = "Hi demo profile fictional company VoltForge ChargePoint Pvt. Ltd. sathi aahe ani tymadhe koi kharin identity kiva contact detail nahi." if is_demo else "Hi profile rikami aahe; aapan tumchi mahiti ek-ek karun bharnar aahe."
        return f"Namaskar. Mi RAASTA aahe, Indian MSMEs sathi multilingual AI regulatory navigator. Mi government officer nahi. Mi tumhala MSEDCL EV Charging Station New Connection application tayar karayla madat karto. {demo} Aapan suru karav ka?"
    demo = "This is a synthetic demo profile for the fictional business VoltForge ChargePoint Pvt. Ltd. It contains no real identity or contact data." if is_demo else "This profile starts blank; I will collect details one at a time."
    return (
        "Namaste. I am RAASTA, a multilingual AI regulatory navigator for Indian MSMEs. "
        "I am an AI assistant, not a government officer. I help you prepare the MSEDCL Electric "
        f"Vehicle Charging Station New Connection application. {demo} "
        "Should we start with your business and site?"
    )


def _serialize_transcript(entry: ConversationTranscript) -> dict[str, Any]:
    created = entry.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return {
        "id": entry.id, "role": entry.role, "content": entry.content,
        "language": entry.language, "source": entry.source,
        "interaction_id": entry.interaction_id, "created_at": created.isoformat(),
    }


def get_transcript(db: Session, session_id: str) -> list[dict[str, Any]]:
    from sqlalchemy import select

    rows = db.scalars(
        select(ConversationTranscript).where(ConversationTranscript.session_id == session_id)
        .order_by(ConversationTranscript.created_at, ConversationTranscript.id)
    ).all()
    return [_serialize_transcript(row) for row in rows]


def _add_transcript(db: Session, session: UserSession, role: str, content: str, language: str, source: str, interaction_id: str | None = None) -> ConversationTranscript:
    entry = ConversationTranscript(
        session_id=session.id, role=role, content=content, language=language, source=source,
        interaction_id=interaction_id,
    )
    db.add(entry)
    db.flush()
    return entry


def _number_from_token(token: str) -> int | None:
    token = token.strip().lower()
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


def parse_chargers_from_text(text: str) -> list[dict[str, Any]]:
    found: dict[str, int] = {}
    lowered = (text or "").lower()

    def add(type_token: str, qty_token: str) -> None:
        alias = type_token.strip().lower()
        qty = _number_from_token(qty_token)
        if qty is None or qty <= 0:
            return
        if "ccs" in alias or "combined" in alias:
            canonical = "Combined Charging System CCS"
        elif "chademo" in alias:
            canonical = "CHAdeMO"
        elif "type" in alias and "2" in alias:
            canonical = "Type-2 AC"
        elif "dc" in alias:
            canonical = "Bharat DC-001"
        elif "ac" in alias:
            canonical = "Bharat AC-001"
        else:
            return
        found.setdefault(canonical, qty)

    for match in re.finditer(rf"\b{NUMBER_TOKEN}\s*(?:x\s*)?{CHARGER_TOKEN}\b", lowered):
        add(match.group(2), match.group(1))
    for match in re.finditer(rf"\b{CHARGER_TOKEN}\s*(?:chargers?)?\s*[:=\-]\s*{NUMBER_TOKEN}\b", lowered):
        add(match.group(1), match.group(2))
    return [
        {"charger_type": charger_type, "quantity": quantity, "other_description": None}
        for charger_type, quantity in found.items()
    ]


def _extract_proposed_count(text: str) -> int | None:
    lowered = (text or "").lower()
    patterns = [
        rf"\bchargers?\s*(?:count|sankhya|ki\s+sankhya)?\s*(?:is|are|hai|hain|=|:)?\s*{NUMBER_TOKEN}\b",
        rf"\b{NUMBER_TOKEN}\s+(?:ev\s+)?(?:chargers?|charging\s+points?)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            value = _number_from_token(match.group(1))
            if value is not None:
                return value
    return None


def _find_state(text: str) -> str | None:
    lowered = text.lower()
    for key in sorted(STATE_NAMES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(key)}\b", lowered):
            return STATE_NAMES[key]
    return None


def _find_district(text: str) -> str | None:
    lowered = text.lower()
    for district in sorted(MAHARASHTRA_DISTRICTS, key=len, reverse=True):
        if district in {"mumbai city", "mumbai suburban"}:
            continue
        if re.search(rf"\b{re.escape(district)}\b", lowered):
            return district.title()
    if re.search(r"\bmumbai\b", lowered):
        return "Mumbai City"
    if "chhatrapati sambhajinagar" in lowered:
        return "Chhatrapati Sambhajinagar"
    if "pimpri" in lowered and "chinchwad" in lowered:
        return "Pune"
    return None


def _extract_business_name(text: str) -> str | None:
    pattern = re.compile(
        r"(?:[Mm]y|[Mm]era|[Oo]ur|[Hh]amara)?\s*(?:business|company|firm|vyavsay)(?:\s+name)?\s*"
        r"(?:is|naam|name|hai|hain)?\s*[:\-]?\s*"
        r"((?:[A-Z][A-Za-z0-9&.'\-]*\s+){1,7}(?:Pvt\.?\s*Ltd\.?|Private\s+Limited|LLP|Limited))"
    )
    match = pattern.search(text or "")
    if not match:
        return None
    name = " ".join(match.group(1).split()).strip(" .,")
    if len(name) < 4 or len(name) > 180:
        return None
    if name.lower() in {"public charging station", "private charging station"}:
        return None
    return name


def extract_profile_updates(text: str, business: Business) -> dict[str, Any]:
    updates: dict[str, Any] = {}
    raw = text or ""
    lowered = raw.lower()

    name = _extract_business_name(raw)
    if name and name.lower() != business.name.lower():
        # Do not overwrite the synthetic demo name with the same name in a sentence.
        updates["name"] = name

    ev_context = bool(re.search(r"\b(ev|electric\s+vehicle|charging\s+station|charger|chargers)\b", lowered))
    if ev_context:
        updates.setdefault("is_establishing_ev_station", True)
    if re.search(r"\bsemi[\s-]?public\b", lowered):
        updates["station_facility_type"] = "semi_public"
    elif re.search(r"\b(public)\b.{0,30}\b(ev|charging|station)\b|\b(ev|charging)\b.{0,30}\bpublic\b", lowered):
        updates["station_facility_type"] = "public"
    elif re.search(r"\b(captive)\b", lowered):
        updates["station_facility_type"] = "captive"
    elif re.search(r"\b(private)\b.{0,30}\b(ev|charging|station)\b|\b(ev|charging)\b.{0,30}\bprivate\b", lowered):
        updates["station_facility_type"] = "private"

    state = _find_state(raw)
    if state:
        updates["state"] = state
    district = _find_district(raw)
    if district:
        updates["district"] = district

    # Occupancy / lease
    if re.search(r"\b(unclear|not\s+clear|pata\s+nahi|mahiti\s+nahi)\b.{0,20}\b(owner|occupan|lease|site|plot)\b", lowered):
        updates["occupancy_type"] = "unclear"
    elif re.search(r"\b(leased|lease|kiraya|bhaade|bhadepatte|rented)\b", lowered):
        updates["occupancy_type"] = "leased"
    elif re.search(r"\b(owned|self[\s-]?owned|own\s+plot|malki)\b", lowered):
        updates["occupancy_type"] = "owned"
    elif re.search(r"\b(licensed\s+premises|licence\s+agreement)\b", lowered):
        updates["occupancy_type"] = "licensed"

    # Existing connection vs new dedicated connection
    no_existing = bool(re.search(
        r"\b(no|not|without|nahi|nahin)\b.{0,25}\b(existing\s+)?(electricity\s+|power\s+|dedicated\s+)?(connection|dedicated\s+ev\s+charging\s+connection)\b|"
        r"\bno\s+dedicated\b|\bno\s+connection\b",
        lowered,
    ))
    has_existing = bool(re.search(
        r"\b(already\s+have|we\s+have|i\s+have|existing\s+connection|connection\s+(is\s+)?already|connection\s+aahe|connection\s+ahe)\b",
        lowered,
    )) and not no_existing
    wants_expand = bool(re.search(
        r"\b(more\s+chargers?|add\s+(more\s+)?chargers?|load\s+(increase|enhancement|change)|load\s+badhana|load\s+vadhav|increase\s+the\s+load|more\s+load)\b",
        lowered,
    ))
    new_connection_words = bool(re.search(
        r"\b(new\s+dedicated\s+connection|new\s+connection|naya\s+connection|naveen\s+connection|new\s+ev\s+connection)\b",
        lowered,
    ))
    if (has_existing and wants_expand) or re.search(r"\bonly\s+(a\s+)?load\s+change\b", lowered):
        updates["has_existing_electricity_connection"] = True
        updates["new_dedicated_connection_required"] = False
    elif has_existing:
        updates["has_existing_electricity_connection"] = True
        if new_connection_words:
            updates["new_dedicated_connection_required"] = True
    elif no_existing or new_connection_words:
        if no_existing:
            updates["has_existing_electricity_connection"] = False
        updates["new_dedicated_connection_required"] = True

    if re.search(r"\b(within\s+msedcl|inside\s+msedcl|msedcl\s+(area|jurisdiction|territory)|msedcl\s+(aahe|ahe|madhe|kshetra))\b", lowered):
        updates["jurisdiction_confirmed"] = True
    elif re.search(r"\b(outside\s+msedcl|not\s+in\s+msedcl|not\s+msedcl\s+(area|jurisdiction))\b", lowered):
        updates["jurisdiction_confirmed"] = False

    proposed = _extract_proposed_count(raw)
    if proposed is not None and proposed > 0:
        updates["proposed_charger_count"] = proposed
    charger_rows = parse_chargers_from_text(raw)
    if charger_rows:
        updates["chargers"] = charger_rows
        if proposed is None:
            updates["proposed_charger_count"] = sum(row["quantity"] for row in charger_rows)

    # Email, mobile and pincode anywhere in a sentence.
    email_match = re.search(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b", raw)
    if email_match:
        updates["email"] = email_match.group(0)
    mobile_match = re.search(r"(?<![0-9])(?:(?:\+91|91)[\s\-]?)?([6-9][0-9]{9})(?![0-9])", raw)
    if mobile_match:
        updates["mobile"] = mobile_match.group(1)
    pin_match = re.search(r"\b(?:pincode|pin\s*code|pin)\s*[:\-]?\s*([1-9][0-9]{5})\b", lowered)
    if pin_match:
        updates["pincode"] = pin_match.group(1)

    vehicle_updates: list[str] = []
    for pattern, canonical in [
        (r"\b2[\s-]?wheeler|\btwo[\s-]?wheeler", "2-Wheeler"),
        (r"\b3[\s-]?wheeler|\bthree[\s-]?wheeler", "3-Wheeler"),
        (r"\b4[\s-]?wheeler|\bfour[\s-]?wheeler|\bcars?\b", "4-Wheeler"),
        (r"\bbus(es)?\b", "Bus"),
        (r"\bmulti[\s-]?axle\b", "Multi-Axle Vehicle"),
    ]:
        if re.search(pattern, lowered):
            vehicle_updates.append(canonical)
    if vehicle_updates:
        updates["vehicle_types"] = vehicle_updates

    return updates


def _parse_direct_answer(field_key: str, content: str, business: Business) -> tuple[dict[str, Any] | None, str | None]:
    """Return ({key: value}, None) or (None, error message)."""
    cleaned = " ".join((content or "").replace("\x00", "").split())
    if not cleaned:
        return None, "Please give me an answer."
    if field_key == "declaration_accepted":
        return None, "__DECLARATION__"
    try:
        if field_key == "chargers":
            rows = parse_chargers_from_text(cleaned)
            if rows:
                return {"chargers": rows}, None
            proposed = _extract_proposed_count(cleaned)
            if proposed is not None and re.search(r"\bnot\s+(decided|sure)|unsure|pata\s+nahi|split\s+(is\s+)?not|to\s+be\s+confirmed|confirm\s+nahi\b", cleaned, re.I):
                return None, (
                    "I saved the total charger count. I still need the number for each charger type "
                    "(for example, how many CCS and how many Type-2 AC). RAASTA will not guess the split."
                )
            return None, (
                "I could not read the per-type charger count. Tell me like: 'two CCS and two Type-2 AC', "
                "or say 'not decided' to leave per-type quantities pending."
            )
        if field_key in {"vehicle_types"}:
            value = normalize_field_value(field_key, cleaned)
            if value:
                return {field_key: value}, None
            return None, "Choose one or more vehicle types: 2-Wheeler, 3-Wheeler, 4-Wheeler, Bus or Multi-Axle Vehicle."
        value = normalize_field_value(field_key, cleaned)
        return {field_key: value}, None
    except FieldError as exc:
        return None, str(exc) + " Please try again, or say 'skip' to leave it pending for now."


def _route_question(missing: dict[str, Any]) -> dict[str, Any]:
    field_key = ROUTE_FIELD_MAP.get(missing.get("field", ""), missing.get("field"))
    return {
        "field": field_key,
        "label": "Route fact",
        "question": missing.get("question") or "Please tell me more about your project.",
        "section": "route",
        "kind": "route",
    }


def _next_step(
    db: Session,
    business: Business,
    route: dict[str, Any],
    validation: dict[str, Any],
    context: dict[str, Any],
) -> tuple[dict[str, Any] | None, str | None]:
    """Return (next_question, stop_reason). stop_reason is a template key."""
    if route["outcome"] == "NOT_THIS_ROUTE":
        return None, "not_this_route"
    if route["outcome"] == "HUMAN_REVIEW_REQUIRED":
        return None, "human_review"
    if route.get("missing_facts"):
        return _route_question(route["missing_facts"][0]), None

    missing = validation["missing_fields"]
    if missing:
        skipped = set(context.get("skipped_fields") or [])
        candidates = [item for item in missing if item["key"] not in skipped]
        if not candidates:
            # All missing fields were temporarily skipped; cycle back to the first.
            candidates = missing
            skipped = set()
        chosen = candidates[0]
        return {
            "field": chosen["key"],
            "label": chosen["label"],
            "question": chosen["question"],
            "section": chosen["section_label"],
            "kind": "field",
        }, None

    # Fields complete -> documents -> declaration -> readiness.
    from app.documents.checklist import build_document_checklist

    checklist = build_document_checklist(db, business)
    if not checklist["summary"]["initial_documents_complete"]:
        return None, "docs_next"
    if not business.declaration_accepted:
        return {"field": "declaration_accepted", "label": "Official declaration", "question": FIELD_BY_KEY["declaration_accepted"]["question"], "section": "Declaration", "kind": "declaration"}, None
    from app.services.readiness_service import evaluate_readiness

    report = evaluate_readiness(db, business.id, event_source="text_guide")
    return None, "ready" if report["readiness_status"] == "READY_FOR_HUMAN_REVIEW" else "action_required"


def _reply(
    db: Session,
    session: UserSession,
    business: Business,
    *,
    language: str,
    reply: str,
    pending_field: str | None,
    next_question: dict[str, Any] | None,
    route: dict[str, Any] | None,
    validation: dict[str, Any] | None,
) -> dict[str, Any]:
    t = _t(language)
    if next_question:
        question = next_question["question"]
        if t["ask_prefix"]:
            question = t["ask_prefix"] + question
        if not reply:
            reply = question
        elif question not in reply:
            reply = reply.rstrip() + " " + question
    bot_entry = _add_transcript(db, session, "bot", reply, language, "text_guide")
    session.language = language
    context = dict(session.context or {})
    context["pending_field"] = pending_field
    session.context = context
    session.last_active_at = datetime.now(timezone.utc)
    session.updated_at = datetime.now(timezone.utc)
    db.flush()
    transcript = get_transcript(db, session.id)
    return {
        "reply": reply,
        "language": language,
        "role": "bot",
        "pending_field": pending_field,
        "next_question": next_question,
        "route_outcome": route["outcome"] if route else None,
        "route_summary": route["summary"] if route else None,
        "progress": validation["completeness"] if validation else {},
        "transcript": transcript,
    }


def _switch_language(content: str) -> str | None:
    match = LANGUAGE_SWITCH_PATTERN.search(content or "")
    if not match:
        return None
    word = next((group for group in match.groups() if group), "").lower()
    return {"english": "en", "hindi": "hi", "marathi": "mr"}.get(word)


def handle_message(db: Session, session: UserSession, content: str, language: str | None = None) -> dict[str, Any]:
    business = session.business
    if business is None:
        return {
            "reply": "No business profile is linked to this session. Create a session with a business profile first.",
            "language": language or session.language, "role": "bot", "pending_field": None,
            "next_question": None, "route_outcome": None, "route_summary": None, "progress": {},
            "transcript": get_transcript(db, session.id),
        }

    lang = language or session.language or "en"
    t = _t(lang)
    content = (content or "").strip()
    context = dict(session.context or {})
    pending = context.get("pending_field")
    user_entry = _add_transcript(db, session, "user", content, lang, "text_guide")

    # 1. Language switch command
    switched = _switch_language(content)
    if switched:
        lang = switched
        t = _t(lang)
        context["pending_field"] = pending
        session.context = context
        user_entry.language = lang
        # Remove the switch command from the pending answer path by re-asking.
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        route = evaluate_route_for_business(db, business.id, persist=True, event_source="text_guide")
        route.pop("case_id", None)
        next_question, stop = _next_step(db, business, route, validation, context)
        prefix = t["route_switched"]
        if pending and field_label(pending):
            prefix += f"({field_label(pending)}) "
        reply = prefix
        if stop:
            reply += t[stop]
        if next_question:
            reply += " " + t["ask_prefix"] + next_question["question"] if t["ask_prefix"] else " " + next_question["question"]
            pending = next_question["field"]
        return _reply(db, session, business, language=lang, reply=reply.strip(), pending_field=pending,
                      next_question=None, route=route, validation=validation)

    # 2. Safety and scope intents
    if APPROVAL_PATTERN.search(content):
        route = evaluate_route_for_business(db, business.id, persist=False)
        route.pop("case_id", None)
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        record_audit(
            db, event_type="approval_fabrication_refused", entity_type="session", entity_id=session.id,
            session_id=session.id, detail={"source": "text_guide"},
        )
        return _reply(db, session, business, language=lang, reply=t["refused_approval"],
                      pending_field=pending, next_question=None, route=route, validation=validation)

    if OUT_OF_SCOPE_PATTERN.search(content):
        route = evaluate_route_for_business(db, business.id, persist=False)
        route.pop("case_id", None)
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        return _reply(db, session, business, language=lang, reply=t["out_of_scope"],
                      pending_field=pending, next_question=None, route=route, validation=validation)

    if scan_for_prompt_injection(content):
        route = evaluate_route_for_business(db, business.id, persist=False)
        route.pop("case_id", None)
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        return _reply(db, session, business, language=lang, reply=t["refused_injection"],
                      pending_field=pending, next_question=None, route=route, validation=validation)

    # 3. Explicit helper commands (only when not in the middle of answering a field)
    normalised = re.sub(r"[^a-z ]", " ", content.lower()).strip()
    normalised = re.sub(r"\s+", " ", normalised)
    if pending is None and normalised in {"draft", "generate draft", "create draft", "draft banao", "draft banav", "make draft"}:
        from app.services.draft_service import generate_draft, serialize_draft

        draft, _, reused = generate_draft(db, business.id, event_source="text_guide")
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        route = evaluate_route_for_business(db, business.id, persist=False)
        route.pop("case_id", None)
        message = t["draft_created"] + f" ({len(draft.missing_fields)} missing field(s).)"
        return _reply(db, session, business, language=lang, reply=message, pending_field=None,
                      next_question=None, route=route, validation=validation)
    if pending is None and normalised in {"readiness", "report", "readiness report", "generate report", "generate readiness report", "readiness banao"}:
        from app.services.readiness_service import evaluate_readiness

        report = evaluate_readiness(db, business.id, event_source="text_guide")
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        route = evaluate_route_for_business(db, business.id, persist=False)
        route.pop("case_id", None)
        return _reply(db, session, business, language=lang,
                      reply=t["readiness_done"] + report["readiness_status"] + ". " + READINESS_LABELS[report["readiness_status"]],
                      pending_field=None, next_question=None, route=route, validation=validation)
    if normalised in {"status", "what is missing", "kya missing hai", "kya baaki hai", "where am i", "help"}:
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        route = evaluate_route_for_business(db, business.id, persist=False)
        route.pop("case_id", None)
        missing_labels = [item["label"].rstrip(" *") for item in validation["missing_fields"][:6]]
        reply = (
            f"{t['status_intro']}{ROUTE_OUTCOME_LABELS.get(route['outcome'], route['outcome'])}. "
            + (f"{t['missing_intro']}" + "; ".join(missing_labels) + "." if missing_labels else t["all_fields_present"])
        )
        return _reply(db, session, business, language=lang, reply=reply, pending_field=pending,
                      next_question=None, route=route, validation=validation)

    # 4. Skip a pending question temporarily
    updates: dict[str, Any] = {}
    direct_error: str | None = None
    skipped_now = False
    if pending and SKIP_PATTERN.match(content):
        skipped = set(context.get("skipped_fields") or [])
        skipped.add(pending)
        context["skipped_fields"] = sorted(skipped)
        skipped_now = True
        direct_error = "__SKIP__"
    elif pending and pending != "declaration_accepted":
        updates = extract_profile_updates(content, business)
        if pending not in updates:
            direct_updates, direct_error = _parse_direct_answer(pending, content, business)
            if direct_error == "__DECLARATION__":
                # Handled in step 5 below.
                pass
            elif direct_updates:
                updates.update(direct_updates)
    else:
        updates = extract_profile_updates(content, business)

    if pending == "declaration_accepted":
        # Do not accept declaration here.
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        route = evaluate_route_for_business(db, business.id, persist=True, event_source="text_guide")
        route.pop("case_id", None)
        return _reply(db, session, business, language=lang, reply=t["declaration_manual"],
                      pending_field="declaration_accepted", next_question=None, route=route, validation=validation)
    if direct_error == "__DECLARATION__":
        validation = validate_application_data(collect_application_data(business), load_sources(db))
        route = evaluate_route_for_business(db, business.id, persist=True, event_source="text_guide")
        route.pop("case_id", None)
        return _reply(db, session, business, language=lang, reply=t["declaration_manual"],
                      pending_field="declaration_accepted", next_question=None, route=route, validation=validation)

    # 5. Apply confirmed data (each key independently so one bad value does not lose the rest)
    applied_keys: list[str] = []
    apply_errors: list[str] = []
    for key, value in updates.items():
        try:
            apply_data(db, business, {key: value})
            applied_keys.append(key)
        except (FieldError, PermissionError, ValueError) as exc:
            if key == pending:
                direct_error = str(exc)
            else:
                apply_errors.append(str(exc))
    if applied_keys:
        db.flush()
        record_audit(
            db, event_type="text_answers_saved", entity_type="business", entity_id=business.id,
            session_id=session.id, detail={"fields": applied_keys, "source": "text_guide"},
        )

    # 6. Re-evaluate route and validation
    route = evaluate_route_for_business(db, business.id, persist=True, event_source="text_guide")
    route.pop("case_id", None)
    validation = validate_application_data(collect_application_data(business), load_sources(db))

    # 7. Determine reply and next question
    prefix_parts: list[str] = []
    if applied_keys:
        labels = []
        for key in applied_keys:
            if key in FIELD_BY_KEY:
                labels.append(FIELD_BY_KEY[key]["label"].rstrip(" *"))
            else:
                labels.append(key.replace("_", " ").title())
        prefix_parts.append(t["saved_prefix"] + "; ".join(labels) + ".")
    if skipped_now:
        prefix_parts.append(t["skip_ack"])
    if direct_error and direct_error not in {"__SKIP__", "__DECLARATION__"}:
        prefix_parts.append(t["could_not_map"] + direct_error)
    if apply_errors and not direct_error:
        prefix_parts.append(apply_errors[0])

    # If the user was answering a pending field and it still failed, re-ask that field.
    reask_pending = pending if (pending and direct_error and direct_error not in {"__SKIP__", "__DECLARATION__"}) else None

    if reask_pending:
        if reask_pending in FIELD_BY_KEY:
            next_question = {
                "field": reask_pending, "label": FIELD_BY_KEY[reask_pending]["label"],
                "question": FIELD_BY_KEY[reask_pending]["question"],
                "section": FIELD_BY_KEY[reask_pending]["section_label"], "kind": "field",
            }
        else:
            route_missing = next((m for m in route.get("missing_facts", []) if ROUTE_FIELD_MAP.get(m.get("field", ""), m.get("field")) == reask_pending), None)
            next_question = _route_question(route_missing) if route_missing else None
        stop = None
    else:
        next_question, stop = _next_step(db, business, route, validation, context)

    # If pending was answered successfully and business changed, clear skipped set for that field.
    if pending and applied_keys:
        skipped = set(context.get("skipped_fields") or [])
        skipped.discard(pending)
        context["skipped_fields"] = sorted(skipped)

    reply_parts = list(prefix_parts)
    if route["outcome"] == "NOT_THIS_ROUTE":
        reply_parts.append(t["not_this_route"] + (route.get("not_this_route_explanation") or ""))
    elif route["outcome"] == "HUMAN_REVIEW_REQUIRED":
        reply_parts.append(t["human_review"] + " ".join(item["text"] for item in route.get("human_review_reasons", [])))
    if stop and stop not in {"not_this_route", "human_review"}:
        reply_parts.append(t[stop])
    reply = " ".join(part.strip() for part in reply_parts if part and part.strip())
    return _reply(
        db, session, business, language=lang, reply=reply,
        pending_field=next_question["field"] if next_question else None,
        next_question=next_question, route=route, validation=validation,
    )


def field_label(field_key: str) -> str | None:
    if field_key in FIELD_BY_KEY:
        return FIELD_BY_KEY[field_key]["label"].rstrip(" *")
    return {
        "is_establishing_ev_station": "Is this an EV charging station?",
        "station_facility_type": "Station type",
        "state": "Site state",
        "district": "Site district",
        "jurisdiction_confirmed": "MSEDCL jurisdiction",
        "has_existing_electricity_connection": "Existing electricity connection",
        "new_dedicated_connection_required": "New dedicated connection required",
        "occupancy_type": "Site occupancy type",
    }.get(field_key)
