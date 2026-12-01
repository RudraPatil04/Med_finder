"""
Everyday phrases people type on the Disease page, mapped to saved MedlinePlus topic
titles (best first). Pain phrases list the serious possibilities too, for example
"heart pain" -> Chest Pain, Heart Attack, Angina, so the urgent-help box is always
in front of the person. This is a search aid only; it never says what a person has.
"""

import re

PHRASES = {
    "heart pain": ["Chest Pain", "Heart Attack", "Angina", "Heart Diseases", "Heartburn"],
    "pain in heart": ["Chest Pain", "Heart Attack", "Angina", "Heart Diseases"],
    "pain in chest": ["Chest Pain", "Heart Attack", "Angina"],
    "chest ache": ["Chest Pain", "Heart Attack", "Angina"],
    "chest tightness": ["Chest Pain", "Angina", "Heart Attack", "Asthma"],
    "chest burning": ["Heartburn", "Chest Pain"],
    "heart burn": ["Heartburn"],
    "palpitation": ["Arrhythmia", "Heart Diseases"],
    "palpitations": ["Arrhythmia", "Heart Diseases"],
    "fast heartbeat": ["Arrhythmia", "Heart Diseases"],
    "heart beating fast": ["Arrhythmia", "Heart Diseases"],
    "stomach pain": ["Abdominal Pain", "Gastritis", "Indigestion", "Heartburn"],
    "stomach ache": ["Abdominal Pain", "Gastritis", "Indigestion"],
    "stomach cramp": ["Abdominal Pain", "Muscle Cramps", "Diarrhea"],
    "stomach cramps": ["Abdominal Pain", "Muscle Cramps", "Diarrhea"],
    "belly pain": ["Abdominal Pain", "Appendicitis"],
    "abdomen pain": ["Abdominal Pain", "Appendicitis"],
    "lower stomach pain": ["Abdominal Pain", "Pelvic Pain", "Appendicitis"],
    "back ache": ["Back Pain"],
    "backache": ["Back Pain"],
    "lower back pain": ["Back Pain"],
    "spine pain": ["Back Pain"],
    "tooth pain": ["Tooth Disorders", "Tooth Decay"],
    "tooth ache": ["Tooth Disorders", "Tooth Decay"],
    "toothache": ["Tooth Disorders", "Tooth Decay"],
    "teeth pain": ["Tooth Disorders", "Tooth Decay"],
    "gum pain": ["Gum Disease", "Tooth Disorders"],
    "body ache": ["Pain", "Fatigue", "Fever"],
    "body aches": ["Pain", "Fatigue", "Fever"],
    "body pain": ["Pain", "Fatigue", "Fever"],
    "muscle pain": ["Muscle Cramps", "Pain", "Fibromyalgia"],
    "muscle ache": ["Muscle Cramps", "Pain", "Fibromyalgia"],
    "head pain": ["Headache", "Migraine"],
    "head ache": ["Headache", "Migraine"],
    "ear pain": ["Ear Infections", "Ear Disorders"],
    "ear ache": ["Ear Infections", "Ear Disorders"],
    "earache": ["Ear Infections", "Ear Disorders"],
    "eye pain": ["Eye Diseases", "Eye Injuries", "Eye Infections"],
    "eye burning": ["Eye Infections", "Pink Eye", "Eye Diseases"],
    "red eye": ["Pink Eye", "Eye Infections"],
    "red eyes": ["Pink Eye", "Eye Infections"],
    "neck pain": ["Neck Injuries and Disorders", "Pain"],
    "shoulder pain": ["Shoulder Injuries and Disorders", "Pain"],
    "arm pain": ["Pain", "Heart Attack"],
    "leg pain": ["Leg Injuries and Disorders", "Muscle Cramps", "Pain"],
    "foot pain": ["Foot Injuries and Disorders", "Foot Health"],
    "heel pain": ["Foot Injuries and Disorders", "Foot Health"],
    "knee pain": ["Knee Injuries and Disorders", "Arthritis"],
    "joint pain": ["Arthritis", "Joint Disorders"],
    "hip pain": ["Hip Injuries and Disorders", "Arthritis"],
    "hand pain": ["Hand Injuries and Disorders", "Arthritis"],
    "wrist pain": ["Wrist Injuries and Disorders", "Carpal Tunnel Syndrome"],
    "throat pain": ["Sore Throat", "Strep Throat"],
    "pain while swallowing": ["Sore Throat", "Swallowing Disorders"],
    "pain in urine": ["Urinary Tract Infections", "Kidney Stones"],
    "burning urine": ["Urinary Tract Infections", "Kidney Stones"],
    "burning urination": ["Urinary Tract Infections", "Kidney Stones"],
    "pain during urination": ["Urinary Tract Infections", "Kidney Stones"],
    "frequent urination": ["Urinary Tract Infections", "Diabetes", "Enlarged Prostate"],
    "stomach upset": ["Indigestion", "Diarrhea", "Nausea and Vomiting"],
    "gas": ["Gas", "Indigestion"],
    "gas trouble": ["Gas", "Indigestion"],
    "hair fall": ["Hair Loss", "Hair Problems"],
    "falling hair": ["Hair Loss", "Hair Problems"],
    "baldness": ["Hair Loss"],
    "skin allergy": ["Allergy", "Eczema"],
    "skin rash": ["Skin Conditions", "Eczema", "Hives"],
    "rash": ["Skin Conditions", "Eczema", "Hives"],
    "itchy skin": ["Itching", "Skin Conditions"],
    "skin infection": ["Skin Infections", "Fungal Infections"],
    "cant sleep": ["Sleep Disorders", "Insomnia"],
    "cannot sleep": ["Sleep Disorders", "Insomnia"],
    "sleeplessness": ["Sleep Disorders", "Insomnia"],
    "sleep problem": ["Sleep Disorders", "Insomnia"],
    "weakness": ["Fatigue", "Anemia"],
    "tiredness": ["Fatigue", "Anemia"],
    "always tired": ["Fatigue", "Anemia"],
    "low energy": ["Fatigue", "Anemia"],
    "giddiness": ["Dizziness and Vertigo"],
    "dizzy": ["Dizziness and Vertigo"],
    "fainting": ["Fainting", "Dizziness and Vertigo"],
    "shortness of breath": ["Breathing Problems", "Asthma", "Heart Diseases"],
    "breathless": ["Breathing Problems", "Asthma", "Heart Diseases"],
    "breathlessness": ["Breathing Problems", "Asthma", "Heart Diseases"],
    "difficulty breathing": ["Breathing Problems", "Asthma"],
    "cant breathe": ["Breathing Problems", "Asthma"],
    "cold and cough": ["Cold and Flu", "Cough"],
    "running nose": ["Allergy", "Sinusitis"],
    "blocked nose": ["Sinusitis", "Allergy"],
    "stuffy nose": ["Sinusitis", "Allergy"],
    "high temperature": ["Fever"],
    "swollen legs": ["Edema", "Heart Failure", "Kidney Diseases"],
    "swollen feet": ["Edema", "Heart Failure", "Kidney Diseases"],
    "swollen face": ["Edema", "Allergy"],
    "blood in stool": ["Gastrointestinal Bleeding", "Hemorrhoids"],
    "blood in urine": ["Urinary Tract Infections", "Kidney Stones"],
    "high sugar": ["Diabetes", "Blood Glucose"],
    "low sugar": ["Hypoglycemia"],
    "weight loss": ["Weight Control", "Diabetes", "Thyroid Diseases"],
    "weight gain": ["Weight Control", "Thyroid Diseases", "Obesity"],
    "mouth ulcer": ["Canker Sores", "Mouth Disorders"],
    "mouth ulcers": ["Canker Sores", "Mouth Disorders"],
    "tension": ["Stress", "Anxiety Disorders", "Headache"],
    "periods pain": ["Period Pain", "Menstruation"],
    "irregular periods": ["Menstruation", "Polycystic Ovary Syndrome"],
    "numbness": ["Peripheral Neuropathy", "Stroke"],
    "tingling": ["Peripheral Neuropathy"],
    "paralysis": ["Stroke"],
    "fits": ["Seizures", "Epilepsy"],
    "seizure": ["Seizures", "Epilepsy"],
    "dog bite": ["Animal Bites", "Rabies"],
    "heatstroke": ["Heat Illness"], "heat stroke": ["Heat Illness"], "sunstroke": ["Heat Illness"],
    "sun stroke": ["Heat Illness"], "heart attack symptoms": ["Heart Attack"],
    "fainted": ["Fainting"], "passed out": ["Fainting"], "unconscious": ["Fainting", "Shock"],
    "cant breathe": ["Breathing Problems", "Asthma"], "brain stroke": ["Stroke"],
    "snake bite": ["Animal Bites"], "snakebite": ["Animal Bites"],
}

# "<body part> pain|ache|problem|trouble" falls back to the matching saved topics.
PART_TOPICS = {
    "heart": ["Chest Pain", "Heart Attack", "Angina", "Heart Diseases"],
    "chest": ["Chest Pain", "Heart Attack", "Angina"],
    "stomach": ["Abdominal Pain", "Gastritis", "Indigestion"],
    "tummy": ["Abdominal Pain"], "belly": ["Abdominal Pain"], "abdomen": ["Abdominal Pain"],
    "back": ["Back Pain"], "tooth": ["Tooth Disorders"], "teeth": ["Tooth Disorders"],
    "gum": ["Gum Disease"], "head": ["Headache"], "ear": ["Ear Disorders"],
    "eye": ["Eye Diseases"], "neck": ["Neck Injuries and Disorders"],
    "shoulder": ["Shoulder Injuries and Disorders"], "leg": ["Leg Injuries and Disorders"],
    "foot": ["Foot Injuries and Disorders"], "knee": ["Knee Injuries and Disorders"],
    "hip": ["Hip Injuries and Disorders"], "hand": ["Hand Injuries and Disorders"],
    "skin": ["Skin Conditions"], "hair": ["Hair Problems"], "nose": ["Nose Disorders"],
    "throat": ["Sore Throat"], "kidney": ["Kidney Diseases"], "liver": ["Liver Diseases"],
    "lung": ["Lung Diseases"], "lungs": ["Lung Diseases"], "bladder": ["Bladder Diseases"],
    "joint": ["Arthritis"], "joints": ["Arthritis"], "bone": ["Bone Diseases"],
    "bones": ["Bone Diseases"], "muscle": ["Muscle Cramps"], "mouth": ["Mouth Disorders"],
}
SYMPTOM_WORDS = {"pain", "ache", "aches", "problem", "problems", "issue", "issues",
                 "trouble", "burning", "discomfort"}
FILLER = re.compile(r"\b(my|i|have|has|am|is|in|the|a|of|me|getting|feeling|feel|there|some|with)\b")


def phrase_titles(query):
    """Saved-topic titles for an everyday phrase, best first, or []."""
    q = " ".join(re.findall(r"[a-z0-9]+", (query or "").lower().replace("'", "")))
    key = " ".join(FILLER.sub(" ", q).split())
    for cand in (q, key):
        if cand in PHRASES:
            return PHRASES[cand]
    words = key.split()
    if len(words) == 2 and words[1] in SYMPTOM_WORDS and words[0] in PART_TOPICS:
        return PART_TOPICS[words[0]]
    if len(words) == 2 and words[0] in SYMPTOM_WORDS and words[1] in PART_TOPICS:
        return PART_TOPICS[words[1]]
    return []
