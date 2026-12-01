"""
Scans and reports guide: plain-language information about MRI, CT, X-ray and ultrasound,
plus an offline helper that points out common words in a written scan report.

Everything here is general information, not a reading of anyone's scan:
- Each scan and body-part entry is a short paraphrase of the MedlinePlus Medical
  Encyclopedia page named in its `source` (U.S. National Library of Medicine / A.D.A.M.),
  read on 2026-11-29. The page's own review date is kept with it.
- Report-word meanings (GLOSSARY) are short plain-English meanings of common radiology
  report words, written for Med Finder. They explain a word; they never say what a
  person's report means.
- Condition names found in a report are linked to the saved MedlinePlus health topics
  (backend/data/medlineplus_conditions.json), which are public domain.

No doses, no medicines, no diagnoses. Nothing here is fetched at run time.
"""

import re

from backend.medlineplus_guides import _load as _load_topics
from backend.medlineplus_guides import _norm, _norm_words

READ_ON = "2026-11-29"
ENCYCLOPEDIA = "MedlinePlus Medical Encyclopedia, U.S. National Library of Medicine"


def _src(article, title, reviewed):
    return {"name": ENCYCLOPEDIA, "title": title,
            "url": f"https://medlineplus.gov/ency/article/{article}.htm",
            "reviewed": reviewed, "read_on": READ_ON}


DISCLAIMER = ("This is general information, not a diagnosis. Only the doctor who ordered your "
              "scan can say what your images and report mean for you. Please discuss your report "
              "with your doctor.")

URGENT_NOTE = ("Get emergency help (call 112 in India) for sudden severe headache, chest pain, "
               "trouble breathing, weakness or numbness on one side, confusion, fainting or "
               "heavy bleeding, whatever a report says.")

NEXT_STEPS = [
    "Collect the written report and the images (film, CD or app link) from the scan centre.",
    "Take both to the doctor who ordered the scan. The radiologist describes what the images "
    "show; your doctor puts that together with your symptoms, examination and other tests.",
    "Ask your doctor what the main finding (often under \"Impression\" or \"Conclusion\") means "
    "for you, and whether any other test, a specialist or a repeat scan is needed.",
    "Ask whether any finding is \"incidental\" (seen by chance and often harmless) or needs follow-up.",
    "Keep old reports and images. Comparing with an earlier scan is often the most useful step.",
    "Do not start, stop or change any medicine because of a report until your doctor advises it.",
]

DOCTOR_QUESTIONS = [
    "What is the main finding, in simple words?",
    "Does it explain my symptoms?",
    "Is anything here urgent, or is it something to watch?",
    "Do I need another test, a specialist or a repeat scan? When?",
    "Is there anything I should avoid or watch for until then?",
]

SCANS = [
    {
        "id": "mri",
        "name": "MRI scan",
        "also_called": ["Magnetic resonance imaging", "NMR imaging"],
        "icon": "icon-activity",
        "what": ("An MRI uses a strong magnet and radio waves, not X-rays, to make detailed pictures "
                 "(called slices) of the inside of the body. It is especially good at showing soft "
                 "tissues such as the brain, nerves, spinal discs, muscles and joints."),
        "how": [
            "You lie on a narrow table that slides into a large tunnel-shaped machine.",
            "The test usually takes about 30 to 60 minutes. Lying still keeps the pictures sharp.",
            "The machine makes loud knocking and humming sounds; ear plugs or headphones are given.",
            "Some scans need a contrast dye (usually gadolinium) given through a vein in the arm.",
            "It does not hurt, and you can talk to the staff through an intercom.",
        ],
        "prepare": [
            "You may be asked not to eat or drink for 4 to 6 hours before some scans.",
            "Remove all metal: jewellery, watches, hairpins, belts, cards, hearing aids and removable dental work.",
            "Tell the staff if you are afraid of closed spaces; they can help, or suggest an open MRI.",
        ],
        "tell_staff": [
            "A pacemaker or defibrillator, heart valve, brain aneurysm clips, cochlear implant or stents",
            "A recently placed artificial joint",
            "Kidney disease or dialysis (contrast dye may not be suitable)",
            "Past work with metal (small metal pieces in the eyes may need checking first)",
        ],
        "safety": ("MRI uses no ionising radiation, and no side effects from the magnet or radio "
                   "waves have been reported. The magnet can affect implants and move metal inside "
                   "the body, which is why the staff ask about them."),
        "source": _src("003335", "MRI", "2024-07-15"),
        "body_parts": [
            {
                "id": "mri-head", "name": "Brain (head) MRI",
                "why": ["Headache with certain other signs", "Weakness, numbness or tingling",
                        "Changes in thinking or behaviour, or memory problems", "Vision, hearing or speech problems",
                        "Checking for or following a stroke, multiple sclerosis, infection, bleeding or a tumour"],
                "findings": ["Stroke or a mini-stroke (TIA)", "Multiple sclerosis", "Bleeding in or around the brain",
                             "Brain tissue swelling", "Brain infection", "Brain tumour (cancerous or not)",
                             "Fluid build-up around the brain (hydrocephalus)", "Abnormal blood vessels or an aneurysm",
                             "Loss of brain tissue", "Damage from a head injury"],
                "topics": ["Stroke", "Multiple Sclerosis", "Brain Tumors", "Hydrocephalus", "Aneurysms", "Headache"],
                "source": _src("003791", "Head MRI", "2024-07-15"),
            },
            {
                "id": "mri-lumbar", "name": "Lower back (lumbar spine) MRI",
                "why": ["Low back pain that does not get better with treatment",
                        "Leg weakness, numbness or other leg symptoms that do not improve or get worse",
                        "Back pain with fever, after an injury, or with a history of cancer",
                        "Problems controlling the bladder"],
                "findings": ["Herniated or slipped disc", "Narrowing of the spinal canal (spinal stenosis)",
                             "Wear of the spine's bones and cartilage (spondylosis)", "Age-related (degenerative) changes",
                             "Fracture from thin bones (osteoporosis)", "Infection or inflammation of a disc or bone",
                             "Spinal cord or nerve injury", "Spinal tumour (less common)"],
                "topics": ["Herniated Disk", "Spinal Stenosis", "Back Pain", "Sciatica", "Osteoporosis"],
                "note": "Most abnormal lumbar MRI results are due to a disc problem, spinal stenosis or wear with age.",
                "source": _src("007352", "Lumbar MRI scan", "2025-06-04"),
            },
            {
                "id": "mri-cervical", "name": "Neck (cervical spine) MRI",
                "why": ["Severe neck, shoulder or arm pain that does not get better with treatment",
                        "Neck pain with weakness or numbness in the arms or legs",
                        "Injury to the neck", "Planning before spine surgery"],
                "findings": ["Herniated or slipped disc", "Narrowing of the spinal canal (spinal stenosis)",
                             "Wear of the neck's bones and cartilage (cervical spondylosis)", "Age-related changes",
                             "Pressure on the spinal cord or nerves", "Infection, fracture or a tumour (less common)"],
                "topics": ["Herniated Disk", "Spinal Stenosis", "Neck Injuries and Disorders", "Spine Injuries and Disorders"],
                "source": _src("007354", "Cervical MRI scan", "2025-06-04"),
            },
            {
                "id": "mri-abdomen", "name": "Abdomen (belly) MRI",
                "why": ["Pain or swelling in the belly", "Abnormal liver or kidney blood tests",
                        "Looking more closely at something seen on an ultrasound or CT",
                        "Checking a lump in the liver, kidneys, pancreas, adrenal glands or spleen"],
                "findings": ["Enlarged liver or spleen", "Gallbladder or bile duct problems", "Kidney stones or kidney swelling",
                             "Kidney infection or disease", "Scarring of the liver (cirrhosis)", "An abscess",
                             "Enlarged lymph nodes", "A harmless blood-vessel lump (haemangioma)", "A tumour or cancer"],
                "topics": ["Liver Diseases", "Gallbladder Diseases", "Kidney Stones", "Kidney Diseases", "Cirrhosis"],
                "source": _src("003796", "Abdominal MRI scan", "2024-07-15"),
            },
        ],
    },
    {
        "id": "ct",
        "name": "CT scan",
        "also_called": ["CAT scan", "Computed tomography"],
        "icon": "icon-scan",
        "what": ("A CT scan uses X-rays and a computer to make detailed cross-section pictures of the "
                 "body. It is fast, so it is often used in emergencies, and it shows bone, bleeding, "
                 "the lungs and the belly well."),
        "how": [
            "You lie on a narrow table that moves through a ring-shaped scanner.",
            "The scan itself takes only a few minutes; you are asked to hold still and sometimes hold your breath.",
            "Some scans need contrast dye, given through a vein or as a drink. It can feel warm or leave a metallic taste.",
        ],
        "prepare": [
            "If contrast is used, you may be asked not to eat or drink for 4 to 6 hours.",
            "Remove jewellery and other metal.",
        ],
        "tell_staff": [
            "If you are or may be pregnant",
            "Any past reaction to contrast dye, or an iodine allergy",
            "Diabetes or kidney disease (contrast is cleared by the kidneys)",
        ],
        "safety": ("A CT scan uses more radiation than a plain X-ray. The risk from any one scan is "
                   "small, and many scans over time add up, so doctors weigh it against the value "
                   "of the information. Contrast dye can rarely cause an allergic reaction or affect "
                   "the kidneys."),
        "source": _src("003330", "CT scan", "2024-07-15"),
        "body_parts": [
            {
                "id": "ct-head", "name": "Head CT",
                "why": ["A head or face injury", "Suspected stroke or bleeding in the brain",
                        "Headache with certain other signs", "Fainting, or sudden changes in thinking or behaviour",
                        "Weakness, numbness, or problems with speech, vision or swallowing"],
                "findings": ["Bleeding in or around the brain", "Stroke or a mini-stroke (TIA)", "Brain swelling or injury",
                             "A bulging blood vessel (aneurysm)", "Brain tumour or other growth", "Brain abscess or infection",
                             "Fluid build-up (hydrocephalus)", "Loss of brain tissue (atrophy)"],
                "topics": ["Stroke", "Head Injuries", "Brain Tumors", "Hydrocephalus", "Aneurysms"],
                "source": _src("003786", "Head CT scan", "2024-07-15"),
            },
            {
                "id": "ct-chest", "name": "Chest CT",
                "why": ["After a chest injury", "To look more closely at a spot (nodule) seen on a chest X-ray",
                        "Looking for infection, fluid, bleeding or scarring in the lungs",
                        "Looking for a blood clot in the lungs", "Checking for emphysema"],
                "findings": ["Pneumonia", "Fluid around the lungs (pleural effusion)", "A blood clot in the lungs (pulmonary embolism)",
                             "Widened, damaged airways (bronchiectasis)", "Inflamed or scarred lung tissue (interstitial lung disease)",
                             "Enlarged lymph nodes", "Nodules, cysts or tumours, including lung cancer",
                             "Widening or a tear of the aorta", "Fluid around the heart"],
                "topics": ["Pneumonia", "Pleural Disorders", "Pulmonary Embolism", "Bronchiectasis", "Lung Cancer"],
                "source": _src("003788", "Chest CT", "2024-08-19"),
            },
            {
                "id": "ct-abdomen", "name": "Abdomen (belly) CT",
                "why": ["Pain or swelling in the belly", "Blood in the urine", "Suspected appendicitis or kidney stones",
                        "A fever without a clear cause", "Abnormal liver or kidney tests", "A hernia, injury or infection"],
                "findings": ["Appendicitis", "Kidney stones or kidney swelling (hydronephrosis)", "Gallstones or an inflamed gallbladder",
                             "Inflamed pancreas (pancreatitis)", "An abscess", "Thickening of the bowel wall or Crohn disease",
                             "A widened aorta (aortic aneurysm)", "Some cancers of the kidney, liver, pancreas, bowel or ovary"],
                "topics": ["Appendicitis", "Kidney Stones", "Gallstones", "Pancreatitis", "Crohn's Disease"],
                "source": _src("003789", "Abdominal CT scan", "2024-07-15"),
            },
        ],
    },
    {
        "id": "xray",
        "name": "X-ray",
        "also_called": ["Radiography", "Plain film"],
        "icon": "icon-zap",
        "what": ("An X-ray uses a small amount of radiation to make a flat picture. Dense parts such as "
                 "bone show up white; air in the lungs shows up dark. It is quick and is often the "
                 "first scan for bones and the chest."),
        "how": [
            "You stand, sit or lie still in a set position for a few seconds while the picture is taken.",
            "It is painless, though some positions can be uncomfortable for a short time.",
        ],
        "prepare": [
            "Remove jewellery and metal; you may be given a gown.",
        ],
        "tell_staff": ["If you are or may be pregnant"],
        "safety": ("The radiation dose is kept to the minimum needed. For most X-rays the risk is very "
                   "low and the benefit is greater. Babies in the womb and young children are more "
                   "sensitive, so tell the staff if you might be pregnant."),
        "source": _src("003337", "X-ray", "2024-07-15"),
        "body_parts": [
            {
                "id": "xray-chest", "name": "Chest X-ray",
                "why": ["A cough that does not go away, or coughing up blood", "Difficulty breathing",
                        "Chest pain after an injury or from a heart problem", "Fever",
                        "Signs of tuberculosis or other lung disease", "Repeat X-ray to follow an earlier finding"],
                "findings": ["Pneumonia", "Tuberculosis", "Fluid around the lung", "A collapsed lung or part of a lung (atelectasis)",
                             "Scarring of the lungs", "A lung tumour (cancerous or not)",
                             "A change in the size or shape of the heart, or signs of heart failure",
                             "Rib or spine fractures, or thin bones"],
                "topics": ["Pneumonia", "Tuberculosis", "Pleural Disorders", "Collapsed Lung", "Heart Failure"],
                "source": _src("003804", "Chest x-ray", "2024-08-19"),
            },
            {
                "id": "xray-lumbar", "name": "Lower back (lumbosacral spine) X-ray",
                "why": ["Low back pain after an injury", "Severe back pain, or pain lasting more than 4 to 8 weeks",
                        "Back pain in an older person or with signs of nerve injury"],
                "findings": ["Abnormal curves of the spine", "Wear of the spine with bone spurs and narrowed joints",
                             "Fractures", "Thin bones (osteoporosis)", "A vertebra slipped forward (spondylolisthesis)"],
                "topics": ["Back Pain", "Osteoporosis", "Osteoarthritis", "Fractures"],
                "note": ("These findings are not always the cause of back pain. A plain X-ray cannot show a slipped disc, "
                         "sciatica or spinal stenosis; an MRI or CT shows soft tissues better."),
                "source": _src("003807", "Lumbosacral spine x-ray", "2025-04-01"),
            },
        ],
    },
    {
        "id": "ultrasound",
        "name": "Ultrasound",
        "also_called": ["Sonography", "Sonogram", "USG"],
        "icon": "icon-heart",
        "what": ("An ultrasound uses high-frequency sound waves, not radiation, to make live pictures. "
                 "It is used for the belly, kidneys, pelvis, pregnancy, thyroid, breast and blood vessels."),
        "how": [
            "Gel is put on the skin and a hand-held probe is moved over the area.",
            "The gel may feel cold and the probe is pressed gently; it is usually not painful.",
            "Some pelvic scans use a thin probe placed inside the vagina for clearer pictures.",
        ],
        "prepare": [
            "Preparation depends on the area. For a belly scan you will often be asked not to eat or drink for a few hours.",
            "For some pelvic scans you may be asked to drink water so the bladder is full.",
        ],
        "tell_staff": ["Follow the instructions the scan centre gives for your type of scan"],
        "safety": "Ultrasound has no known risks and uses no ionising radiation.",
        "source": _src("003336", "Ultrasound", "2024-07-15"),
        "body_parts": [
            {
                "id": "us-abdomen", "name": "Abdomen (belly) ultrasound",
                "why": ["Belly pain or swelling", "Looking for gallstones or kidney stones", "Repeated kidney infections",
                        "Abnormal liver or kidney blood tests", "A fever without a clear cause", "Fluid in the belly (ascites)"],
                "findings": ["Gallstones or an inflamed gallbladder (cholecystitis)", "Kidney stones or kidney swelling (hydronephrosis)",
                             "Appendicitis", "Inflamed pancreas (pancreatitis)", "Enlarged spleen", "Scarring of the liver (cirrhosis)",
                             "Blocked bile ducts", "An abscess", "Liver tumours", "A widened aorta (aortic aneurysm)"],
                "topics": ["Gallstones", "Kidney Stones", "Appendicitis", "Pancreatitis", "Cirrhosis"],
                "source": _src("003777", "Abdominal ultrasound", "2024-07-15"),
            },
            {
                "id": "us-pelvic", "name": "Pelvic (transvaginal) ultrasound",
                "why": ["Pelvic pain", "Abnormal vaginal bleeding or period problems", "Some types of infertility",
                        "A lump, cyst or fibroid felt on examination", "Early pregnancy, including checking for a pregnancy outside the womb"],
                "findings": ["Cysts or fibroids (non-cancerous growths)", "Endometriosis", "Pelvic infection",
                             "A pregnancy outside the womb (ectopic pregnancy)", "A twisted ovary",
                             "An enlarged uterus", "Cancers of the uterus or ovaries (less common)"],
                "topics": ["Uterine Fibroids", "Ovarian Cysts", "Endometriosis", "Pelvic Inflammatory Disease", "Ectopic Pregnancy"],
                "source": _src("003779", "Transvaginal ultrasound", "2026-05-29"),
            },
        ],
    },
]

# Common words in written scan reports. "prompt": the word can describe something that needs
# prompt medical attention, so the page asks the person to contact their doctor soon.
GLOSSARY = [
    ("impression", ["impression", "conclusion", "opinion"], "The radiologist's summary of the main findings, usually at the end. This is the part to discuss first with your doctor."),
    ("findings", ["findings", "observations"], "The detailed description of what was seen, part by part."),
    ("unremarkable", ["unremarkable", "normal study", "no abnormality detected", "nad"], "Looks normal; nothing of concern was seen in that part."),
    ("within normal limits", ["within normal limits", "wnl", "normal in size", "normal size"], "Inside the usual range for size or appearance."),
    ("clinical correlation", ["clinical correlation", "correlate clinically", "clinically correlate"], "The radiologist asks your doctor to match the finding with your symptoms, examination and other tests. It does not by itself mean something is wrong."),
    ("follow-up", ["follow-up", "follow up", "followup", "repeat scan", "interval scan"], "A later scan or test is suggested to see whether something changes over time."),
    ("incidental", ["incidental", "incidentaloma"], "Seen by chance while looking for something else. Many incidental findings are harmless, but ask your doctor whether it needs follow-up."),
    ("lesion", ["lesion", "lesions"], "A general word for any area that looks different from the tissue around it. It does not say what the area is."),
    ("mass", ["mass", "space occupying lesion", "sol"], "A lump or growth. It can be harmless or not; further tests are usually needed to tell."),
    ("nodule", ["nodule", "nodules", "nodular"], "A small, round spot or lump. Most small nodules are harmless, and many are watched with follow-up scans."),
    ("cyst", ["cyst", "cysts", "cystic"], "A pocket filled with fluid. Simple cysts are very often harmless."),
    ("benign", ["benign"], "Not cancer."),
    ("malignant", ["malignant", "malignancy", "neoplastic", "neoplasm", "metastasis", "metastases", "metastatic"], "Words used when cancer is suspected or present. Only further tests, often a biopsy, can confirm this. Talk to your doctor soon."),
    ("calcification", ["calcification", "calcified", "calcific"], "A small deposit of calcium. Often harmless and linked with old injury or age."),
    ("calculus", ["calculus", "calculi", "stone", "stones", "lithiasis"], "A stone, for example in the kidney (renal calculus) or gallbladder (cholelithiasis)."),
    ("edema", ["edema", "oedema", "edematous", "oedematous"], "Swelling caused by extra fluid in a tissue."),
    ("effusion", ["effusion", "effusions"], "Extra fluid collected in a space, such as around a lung or in a joint."),
    ("inflammation", ["inflammation", "inflammatory", "inflamed"], "The body's reaction to injury or infection, with swelling. Words ending in \"-itis\" mean inflammation (for example appendicitis)."),
    ("degenerative", ["degenerative", "degeneration", "spondylosis", "spondylotic", "wear and tear"], "Wear-and-tear changes, common with age. They are often seen in people without symptoms."),
    ("osteophyte", ["osteophyte", "osteophytes", "bone spur", "bone spurs"], "A bony outgrowth (bone spur) at the edge of a joint, usually from wear."),
    ("disc bulge", ["disc bulge", "disk bulge", "bulging disc", "bulging disk", "diffuse bulge"], "The cushion (disc) between two spine bones extends a little beyond its usual edge. Very common with age, and often without symptoms."),
    ("disc herniation", ["herniation", "herniated", "protrusion", "extrusion", "prolapse", "prolapsed", "pivd"], "Part of the soft centre of a disc pushes out through its outer ring. It can press on a nearby nerve."),
    ("stenosis", ["stenosis", "narrowing", "stenotic"], "Narrowing of a canal or passage, for example the spinal canal or a blood vessel."),
    ("nerve root compression", ["nerve root compression", "compressing", "impinging", "impingement", "abutting", "indenting", "thecal sac"], "Something (often a disc or bone spur) touches or presses on a nerve or the sac around the spinal nerves. Your doctor will check if it matches your symptoms."),
    ("hyperintense", ["hyperintense", "hyperintensity", "hyperintensities", "t2 bright"], "MRI word: an area that looks brighter than the tissue around it. It describes appearance, not a cause."),
    ("hypointense", ["hypointense", "hypointensity"], "MRI word: an area that looks darker than the tissue around it."),
    ("hyperdense", ["hyperdense", "hyperdensity", "hypodense", "hypodensity", "isodense", "attenuation"], "CT words: an area that looks brighter (hyperdense) or darker (hypodense) than the tissue around it."),
    ("echogenic", ["echogenic", "hyperechoic", "hypoechoic", "anechoic", "echotexture", "isoechoic"], "Ultrasound words for how bright (hyperechoic) or dark (hypoechoic, anechoic) an area looks. Anechoic usually means fluid."),
    ("enhancement", ["enhancement", "enhancing", "post contrast", "post-contrast"], "How an area lights up after contrast dye. It helps the radiologist describe blood supply."),
    ("opacity", ["opacity", "opacities", "haziness", "shadow", "infiltrate", "infiltrates"], "X-ray or CT word: an area that looks whiter or hazier than expected, for example from fluid or infection."),
    ("consolidation", ["consolidation", "consolidated"], "Part of the lung is filled with fluid or other material instead of air, often seen with pneumonia."),
    ("atelectasis", ["atelectasis", "atelectatic", "collapse"], "Part of a lung is not fully inflated."),
    ("cardiomegaly", ["cardiomegaly", "cardiac enlargement"], "The heart looks larger than usual on the picture."),
    ("fatty liver", ["fatty liver", "hepatic steatosis", "steatosis", "fatty infiltration"], "Extra fat in the liver. Reports often give a grade (I to III); your doctor will explain what the grade means for you."),
    ("hepatomegaly", ["hepatomegaly", "splenomegaly", "hepatosplenomegaly"], "An enlarged liver (hepatomegaly) or spleen (splenomegaly)."),
    ("hydronephrosis", ["hydronephrosis", "hydroureter", "pelvicalyceal dilatation", "pcs dilatation"], "Swelling of a kidney because urine is not draining normally, often from a stone or blockage."),
    ("atrophy", ["atrophy", "atrophic", "volume loss"], "Shrinking of a tissue or organ, for example with age or after an injury."),
    ("ischemic changes", ["ischemic", "ischaemic", "infarct", "infarction", "small vessel disease", "gliosis"], "Signs of reduced blood supply. An \"acute infarct\" can mean a recent stroke and needs urgent care; old or chronic changes are common with age."),
    ("hemorrhage", ["hemorrhage", "haemorrhage", "hematoma", "haematoma", "bleed"], "Bleeding, or a collection of blood. In the head this needs urgent medical care."),
    ("fracture", ["fracture", "fractures", "fractured"], "A break or crack in a bone."),
    ("fibroid", ["fibroid", "fibroids", "leiomyoma", "myoma"], "A common non-cancerous growth of the womb (uterus) muscle."),
    ("lymphadenopathy", ["lymphadenopathy", "lymph nodes", "lymph node", "adenopathy"], "Lymph nodes are small glands of the immune system. \"Enlarged\" nodes can be from infection or other causes."),
    ("bilateral / unilateral", ["bilateral", "unilateral"], "Bilateral means on both sides; unilateral means on one side."),
    ("mild / moderate / severe", ["mild", "moderate", "severe", "minimal", "grade"], "Words for how much change is seen on the picture. They do not always match how bad symptoms feel."),
]

PROMPT_TERMS = {"malignant", "ischemic changes", "hemorrhage"}

# Phrases in a report that call for urgent care whatever else it says.
URGENT_PATTERNS = re.compile(
    r"\b(acute (?:infarct\w*|hemorrhage|haemorrhage|bleed\w*|appendicitis|stroke)|"
    r"pneumothorax|aortic dissection|pulmonary embolism|midline shift|"
    r"subarachnoid|subdural|extradural|epidural ha?ematoma|intracranial ha?emorrhage|"
    r"perforation|free air|ectopic pregnancy|torsion|cord compression|cauda equina)\b", re.I)

NEGATION = re.compile(r"\b(no|not|nor|without|negative for|free of|absence of|absent|neither|ruled out)\b", re.I)


def get_guide():
    """The whole guide for the Scans page."""
    scans = []
    for scan in SCANS:
        parts = []
        for part in scan["body_parts"]:
            part = dict(part)
            part["topic_links"] = _topic_links(part.get("topics") or [])
            parts.append(part)
        from backend.scan_conditions import cards_for

        scans.append(dict(scan, body_parts=parts, conditions=cards_for(scan["id"])))
    return {
        "scans": scans,
        "next_steps": NEXT_STEPS,
        "doctor_questions": DOCTOR_QUESTIONS,
        "disclaimer": DISCLAIMER,
        "urgent_note": URGENT_NOTE,
        "glossary_count": len(GLOSSARY),
        "glossary_note": ("Meanings of report words are plain-English explanations written for Med Finder. "
                          "Condition pages come from MedlinePlus, U.S. National Library of Medicine."),
    }


def _topic_links(names):
    """[{name, url, disease_url}] for the names that are saved MedlinePlus topics."""
    state = _load_topics()
    by_name = {t["name"].lower(): t for t in state["topics"]}
    links = []
    for name in names:
        topic = by_name.get(name.lower())
        if topic:
            links.append({"name": topic["name"], "url": topic.get("url"),
                          "disease_url": "/disease?q=" + topic["name"].replace(" ", "+")})
    return links


def _sentences(text):
    return [s for s in re.split(r"(?<=[.;:\n])\s*|\n", text or "") if s.strip()]


def _negated(sentence, start):
    """True when a negating word comes before position `start` in the same sentence."""
    return bool(NEGATION.search(sentence[max(0, start - 60):start]))


def find_terms(text, limit=25):
    """Glossary words found in a report, in report order:
    [{term, matched, meaning, prompt, not_seen}]. `not_seen` means every mention of the
    word follows a negation such as "no" or "without" in its sentence."""
    if not text:
        return []
    sentences = _sentences(text.lower())
    found = {}
    for term, words, meaning in GLOSSARY:
        mentions = []
        for sentence in sentences:
            for word in words:
                for match in re.finditer(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", sentence):
                    mentions.append((sentence, match.start(), word))
        if not mentions:
            continue
        first = min(text.lower().find(m[0]) for m in mentions)
        found[term] = {
            "term": term,
            "matched": sorted({m[2] for m in mentions})[:4],
            "meaning": meaning,
            "prompt": term in PROMPT_TERMS,
            "not_seen": all(_negated(s, i) for s, i, _ in mentions),
            "_order": first,
        }
    items = sorted(found.values(), key=lambda x: x["_order"])[:limit]
    for item in items:
        item.pop("_order", None)
    return items


_TOPIC_SKIP = {"pain", "cancer", "cancers", "injury", "injuries", "infection", "infections", "disease",
               "fracture", "fractures", "stone", "stones", "cyst", "cysts", "mass", "fever", "edema",
               "bleeding", "swelling", "left", "right", "normal", "grade", "collapse", "lesion"}


def find_topics(text, limit=8):
    """Saved MedlinePlus topics whose title or synonym appears in a report:
    [{name, summary, url, disease_url, not_seen}]."""
    if not text:
        return []
    state = _load_topics()
    # Reports spell it "disc"; MedlinePlus titles say "disk".
    sentences = [(" " + _norm(s) + " ").replace(" disc ", " disk ") for s in _sentences(text)]
    hits = []
    for topic, labels in zip(state["topics"], state["names"]):
        best = None
        for label, words in labels:
            if not label or label in _TOPIC_SKIP or (len(words) == 1 and len(label) < 6):
                continue
            for s in sentences:
                pos = s.find(" " + label + " ")
                if pos >= 0:
                    negated = _negated(s, pos)
                    if best is None or (best[0] and not negated):
                        best = (negated, len(label))
                    break
        if best is not None:
            hits.append((topic, best[0], best[1]))
    seen, out = set(), []
    for topic, negated, _ in sorted(hits, key=lambda h: (h[1], -h[2])):
        if topic["id"] in seen:
            continue
        seen.add(topic["id"])
        out.append({
            "name": topic["name"],
            "summary": topic.get("meta") or "",
            "url": topic.get("url"),
            "disease_url": "/disease?q=" + topic["name"].replace(" ", "+"),
            "not_seen": negated,
        })
        if len(out) >= limit:
            break
    return out


def urgent_phrases(text):
    """Urgent phrases that appear in the report without a negation before them."""
    found = []
    for sentence in _sentences(text or ""):
        for match in URGENT_PATTERNS.finditer(sentence):
            if not _negated(sentence, match.start()):
                phrase = match.group(0).lower()
                if phrase not in found:
                    found.append(phrase)
    return found


def offline_explanation(text):
    """Everything the page can say about a report without any AI call."""
    return {
        "terms": find_terms(text),
        "topics": find_topics(text),
        "urgent": urgent_phrases(text),
    }


__all__ = ["get_guide", "find_terms", "find_topics", "urgent_phrases", "offline_explanation",
           "DISCLAIMER", "URGENT_NOTE", "_norm_words"]
