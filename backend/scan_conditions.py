"""
Common problems each kind of scan finds, as cards for the Scans page and for scan-image results.

Text is a short plain-English summary of the MedlinePlus health topic named in `topic`
(public domain, U.S. National Library of Medicine; saved offline in
backend/data/medlineplus_conditions.json) and, for first aid after a suspected broken bone,
the MedlinePlus Medical Encyclopedia "Broken bone" page (read 2026-12-01, paraphrased).
Treatments are named in general terms only: no medicine names, no doses.
"""

MEDLINEPLUS = "MedlinePlus, U.S. National Library of Medicine"

CONDITIONS = {
    "fracture": {
        "name": "Fracture (broken or cracked bone)",
        "scans": ["xray", "ct", "mri"],
        "icon": "icon-zap",
        "summary": "A break of any size in a bone, from a thin crack to a complete break. A stress (hairline) "
                   "fracture is a small crack, often from overuse.",
        "on_scan": "An X-ray is usually the first test. A break shows as a dark line or gap in the white bone, or "
                   "bone ends out of line. A thin crack can be hard to see, so a CT or MRI is sometimes added.",
        "symptoms": ["Pain, often severe", "Swelling, bruising or tenderness", "A limb that looks out of place",
                     "Trouble moving the part or putting weight on it"],
        "treatment": ["A cast or splint to keep the bone still while it heals, often for several weeks",
                      "Sometimes surgery with plates, pins or screws to hold the bone in place"],
        "precautions": ["Keep the injured part still; support it with a splint or sling if needed",
                        "Do not try to straighten the bone or test whether it moves",
                        "Use an ice pack wrapped in cloth and raise the limb to reduce swelling",
                        "Do not move someone who may have a neck, back, hip or thigh injury"],
        "urgent": ["Bone through the skin, or heavy bleeding", "Suspected break in the head, neck, back, hip, pelvis or thigh",
                   "Skin below the injury pale, cold or blue, or numb", "The person is not responding"],
        "topic": "Fractures", "url": "https://medlineplus.gov/fractures.html",
        "extra_source": {"title": "Broken bone (first aid)", "url": "https://medlineplus.gov/ency/article/000001.htm"},
    },
    "pneumonia": {
        "name": "Pneumonia",
        "scans": ["xray", "ct"],
        "icon": "icon-wind",
        "summary": "An infection of one or both lungs that fills the air sacs with fluid or pus. It can be mild or severe.",
        "on_scan": "A chest X-ray may show a white, cloudy patch (consolidation) where air should look dark. A chest CT "
                   "can show how much lung is affected.",
        "symptoms": ["Fever and chills", "Cough, often with phlegm", "Shortness of breath", "Chest pain when breathing or coughing"],
        "treatment": ["Depends on the germ: a doctor may prescribe antibiotics (for bacteria), antivirals or antifungals",
                      "Hospital care, sometimes with oxygen, if it is severe",
                      "Recovery can take a week to a month or more"],
        "precautions": ["Rest and drink fluids, and finish any treatment the doctor prescribes",
                        "Do not smoke; keep good hand hygiene",
                        "Vaccines can prevent some types (ask your doctor)"],
        "urgent": ["Trouble breathing or lips turning blue", "Confusion, especially in older adults", "High fever in a baby or an older person"],
        "topic": "Pneumonia", "url": "https://medlineplus.gov/pneumonia.html",
    },
    "tuberculosis": {
        "name": "Tuberculosis (TB)",
        "scans": ["xray"],
        "icon": "icon-wind",
        "summary": "A bacterial infection that usually attacks the lungs and spreads through the air. It can almost always "
                   "be cured if treated properly.",
        "on_scan": "A chest X-ray may show patches, scarring or cavities, often in the upper lungs. Sputum tests confirm it.",
        "symptoms": ["A cough lasting more than 3 weeks", "Coughing up blood or sputum", "Fever and night sweats",
                     "Weight loss and tiredness"],
        "treatment": ["A full course of TB medicines prescribed by a doctor, taken exactly as directed",
                      "Stopping early can make the germs resistant and hard to cure"],
        "precautions": ["Cover the nose and mouth when coughing", "Open windows; avoid close contact until the doctor says it is safe",
                        "Family members may need a TB test"],
        "urgent": ["Coughing up blood", "Severe breathlessness or chest pain"],
        "topic": "Tuberculosis", "url": "https://medlineplus.gov/tuberculosis.html",
    },
    "osteoarthritis": {
        "name": "Osteoarthritis (joint wear)",
        "scans": ["xray", "mri"],
        "icon": "icon-activity",
        "summary": "The cushioning cartilage in a joint wears down, most often in the knees, hips, hands, neck and lower back. "
                   "It is the most common type of arthritis.",
        "on_scan": "An X-ray may show the joint space narrowing and bony bumps (bone spurs or osteophytes).",
        "symptoms": ["Pain on moving that eases with rest", "Stiffness after resting", "Swelling after use", "Less movement in the joint"],
        "treatment": ["Exercises for strength, flexibility and balance", "Weight loss if needed", "Braces or shoe inserts fitted by a professional",
                      "Heat or ice; surgery if other treatments do not help"],
        "precautions": ["Stay active with joint-friendly exercise", "Ask your doctor before using pain relievers or creams"],
        "urgent": ["A hot, very swollen joint with fever"],
        "topic": "Osteoarthritis", "url": "https://medlineplus.gov/osteoarthritis.html",
    },
    "stroke": {
        "name": "Stroke (and bleeding in the brain)",
        "scans": ["ct", "mri"],
        "icon": "icon-zap",
        "summary": "Blood flow to part of the brain is blocked by a clot or a vessel bursts and bleeds. Brain cells start to die within minutes.",
        "on_scan": "A head CT is done quickly to look for bleeding. An MRI shows areas of the brain that lack blood flow.",
        "symptoms": ["Sudden weakness or numbness of the face, arm or leg, often on one side", "Sudden trouble speaking or understanding",
                     "Sudden vision loss, dizziness or loss of balance", "Sudden severe headache"],
        "treatment": ["Emergency hospital treatment: clot-dissolving medicine works only within hours",
                      "Surgery or procedures for bleeding", "Rehabilitation to relearn skills; lifestyle changes to prevent another stroke"],
        "precautions": ["Use F.A.S.T.: Face drooping, Arm weakness, Speech trouble, Time to call 112",
                        "Control blood pressure, diabetes and cholesterol; do not smoke"],
        "urgent": ["Any sudden stroke sign: call 112 at once. Every minute counts."],
        "topic": "Stroke", "url": "https://medlineplus.gov/stroke.html",
    },
    "head_injury": {
        "name": "Head injury",
        "scans": ["ct"],
        "icon": "icon-alert-circle",
        "summary": "From a bump to a skull fracture, concussion or brain injury. Falls, road accidents and sports are common causes.",
        "on_scan": "A head CT looks for a skull fracture, bleeding or swelling of the brain.",
        "symptoms": ["Headache", "Vomiting", "Confusion", "Drowsiness"],
        "treatment": ["Depends on the type and severity; a doctor decides after an exam and imaging"],
        "precautions": ["Someone should stay with the person for the first day", "Wear a helmet for two-wheelers and sports"],
        "urgent": ["Headache that gets worse", "Repeated vomiting", "Seizure, or cannot be woken",
                   "Slurred speech, weakness or numbness", "Increasing confusion or one pupil larger than the other"],
        "topic": "Head Injuries", "url": "https://medlineplus.gov/headinjuries.html",
    },
    "kidney_stone": {
        "name": "Kidney stone",
        "scans": ["ct", "ultrasound"],
        "icon": "icon-droplet",
        "summary": "A hard piece of material that forms in the kidney from substances in urine. Many pass on their own.",
        "on_scan": "A CT shows stones clearly as bright white spots. An ultrasound may show a stone or a swollen kidney (hydronephrosis).",
        "symptoms": ["Severe pain in the back or side", "Blood in the urine", "Burning when passing urine", "Nausea or vomiting"],
        "treatment": ["Small stones often pass with time", "Shock-wave treatment, a scope through the urinary tube, or surgery for stones that do not pass"],
        "precautions": ["Drink enough water unless your doctor has told you otherwise", "Ask your doctor about diet changes"],
        "urgent": ["Pain that will not go away", "Fever and chills with the pain", "Unable to pass urine"],
        "topic": "Kidney Stones", "url": "https://medlineplus.gov/kidneystones.html",
    },
    "appendicitis": {
        "name": "Appendicitis",
        "scans": ["ct", "ultrasound"],
        "icon": "icon-alert-circle",
        "summary": "The appendix (lower right belly) gets blocked and inflamed. If untreated it can burst. It is a medical emergency.",
        "on_scan": "A CT or ultrasound may show a swollen appendix with inflammation around it.",
        "symptoms": ["Belly pain, often moving to the lower right and getting worse", "Loss of appetite", "Nausea or vomiting", "Low fever"],
        "treatment": ["Usually surgery to remove the appendix"],
        "precautions": ["Do not wait for the pain to settle; see a doctor the same day"],
        "urgent": ["Worsening belly pain, especially on the lower right"],
        "topic": "Appendicitis", "url": "https://medlineplus.gov/appendicitis.html",
    },
    "herniated_disk": {
        "name": "Slipped (herniated) disc",
        "scans": ["mri"],
        "icon": "icon-activity",
        "summary": "A spinal disc's soft centre pushes out and irritates nearby nerves, causing back pain or sciatica (leg pain).",
        "on_scan": "An MRI shows the disc bulging or pushing out, and whether it touches a nerve root or narrows the spinal canal.",
        "symptoms": ["Back or neck pain", "Pain running down a leg or arm", "Numbness, tingling or weakness"],
        "treatment": ["Most people recover with treatment", "Rest, physical therapy and medicines a doctor recommends", "Sometimes surgery"],
        "precautions": ["Stay gently active as advised; avoid heavy lifting and twisting", "Ask about exercises before starting them"],
        "urgent": ["Loss of bladder or bowel control", "Numbness around the groin", "Weakness in a leg that is getting worse"],
        "topic": "Herniated Disk", "url": "https://medlineplus.gov/herniateddisk.html",
    },
    "knee_ligament": {
        "name": "Knee ligament tear (e.g. ACL) or sprain",
        "scans": ["mri"],
        "icon": "icon-activity",
        "summary": "A stretched or torn ligament, often from a sudden twist in sports. The ACL in the knee is commonly injured.",
        "on_scan": "An MRI shows ligaments, tendons and cartilage, which a plain X-ray cannot show.",
        "symptoms": ["Pain and swelling", "A pop at the time of injury", "The knee feels loose or gives way", "Trouble moving the joint"],
        "treatment": ["Rest, ice, compression bandage and medicines a doctor recommends at first",
                      "Exercises and physical therapy later", "Surgery for some tears"],
        "precautions": ["Avoid putting full weight on it until checked", "Warm up before sports"],
        "urgent": ["Cannot bear weight at all, or the joint looks deformed"],
        "topic": "Sprains and Strains", "url": "https://medlineplus.gov/sprainsandstrains.html",
    },
    "multiple_sclerosis": {
        "name": "Multiple sclerosis (MS)",
        "scans": ["mri"],
        "icon": "icon-zap",
        "summary": "The immune system damages the protective coating of nerves in the brain and spinal cord.",
        "on_scan": "An MRI may show small bright spots (lesions or plaques) in the brain or spinal cord.",
        "symptoms": ["Blurry or double vision", "Numbness or tingling", "Weakness or stiffness", "Balance problems and tiredness"],
        "treatment": ["No cure, but medicines from a specialist slow it and reduce flare-ups",
                      "Physical and occupational therapy"],
        "precautions": ["Follow up regularly with a neurologist", "Stay active, reduce stress, eat healthily"],
        "urgent": ["Sudden loss of vision or sudden new weakness"],
        "topic": "Multiple Sclerosis", "url": "https://medlineplus.gov/multiplesclerosis.html",
    },
    "brain_tumor": {
        "name": "Brain tumour",
        "scans": ["mri", "ct"],
        "icon": "icon-alert-circle",
        "summary": "A growth of abnormal cells in the brain. Some are not cancer (benign); others are.",
        "on_scan": "An MRI or CT may show a mass. Only a biopsy can say what kind it is.",
        "symptoms": ["Headaches, often in the morning", "Nausea and vomiting", "Changes in speech, vision or hearing", "Seizures"],
        "treatment": ["Watchful waiting, surgery, radiation, chemotherapy or targeted therapy, often combined, decided by specialists"],
        "precautions": ["See the specialist your doctor refers you to without delay"],
        "urgent": ["A seizure, sudden severe headache or sudden weakness"],
        "topic": "Brain Tumors", "url": "https://medlineplus.gov/braintumors.html",
    },
    "gallstones": {
        "name": "Gallstones",
        "scans": ["ultrasound", "ct"],
        "icon": "icon-droplet",
        "summary": "Hard pieces that form in the gallbladder from bile. Many people have them without symptoms.",
        "on_scan": "An ultrasound shows bright spots in the gallbladder that cast a shadow behind them.",
        "symptoms": ["Pain in the upper right belly, back or under the right shoulder, often after eating", "Nausea or vomiting"],
        "treatment": ["No treatment if there are no symptoms", "The most common treatment is removing the gallbladder; people live well without it"],
        "precautions": ["Note what triggers attacks and tell your doctor"],
        "urgent": ["Pain lasting hours, fever, or yellow skin or eyes"],
        "topic": "Gallstones", "url": "https://medlineplus.gov/gallstones.html",
    },
    "uterine_fibroids": {
        "name": "Uterine fibroids",
        "scans": ["ultrasound", "mri"],
        "icon": "icon-flower",
        "summary": "The most common non-cancerous growths of the womb. Many cause no symptoms.",
        "on_scan": "An ultrasound shows round lumps in or on the wall of the uterus.",
        "symptoms": ["Heavy or painful periods", "Feeling full in the lower belly", "Passing urine often", "Lower back pain"],
        "treatment": ["None needed if there are no symptoms", "Medicines to slow growth, or surgery for large fibroids or heavy bleeding"],
        "precautions": ["Track your periods and bleeding to discuss with your doctor"],
        "urgent": ["Very heavy bleeding, dizziness or fainting"],
        "topic": "Uterine Fibroids", "url": "https://medlineplus.gov/uterinefibroids.html",
    },
    "ovarian_cyst": {
        "name": "Ovarian cyst",
        "scans": ["ultrasound"],
        "icon": "icon-flower",
        "summary": "A fluid-filled sac in or on an ovary. Usually harmless and goes away by itself.",
        "on_scan": "An ultrasound shows a round, dark (fluid-filled) area on the ovary.",
        "symptoms": ["Often none", "Pressure, bloating or swelling", "Pain in the lower belly on one side"],
        "treatment": ["Often waiting and a repeat scan", "Surgery if it causes pain, does not go away, or after menopause"],
        "precautions": ["Go for the repeat scan your doctor suggests"],
        "urgent": ["Sudden severe belly pain, with fever, vomiting or fainting"],
        "topic": "Ovarian Cysts", "url": "https://medlineplus.gov/ovariancysts.html",
    },
}

CONDITIONS.update({
    "pleural_effusion": {
        "name": "Fluid around the lung (pleural effusion)",
        "scans": ["xray"],
        "icon": "icon-droplet",
        "summary": "Extra fluid collects between the layers of tissue around the lung. The most common cause is heart failure; "
                   "infections and other lung diseases can also cause it.",
        "on_scan": "A chest X-ray may show a white area at the bottom of the lung with a curved upper edge, "
                   "where the dark air space should be.",
        "symptoms": ["Shortness of breath", "Chest pain, especially when breathing in", "Cough"],
        "treatment": ["Treating the cause (for example heart failure or an infection)",
                      "Removing the fluid with a needle or tube when needed"],
        "precautions": ["See a doctor soon so the cause can be found", "Note any fever, swelling of the legs or weight gain"],
        "urgent": ["Severe breathlessness or chest pain"],
        "topic": "Pleural Disorders", "url": "https://medlineplus.gov/pleuraldisorders.html",
    },
    "collapsed_lung": {
        "name": "Collapsed lung (pneumothorax or atelectasis)",
        "scans": ["xray"],
        "icon": "icon-wind",
        "summary": "Air leaks into the space around the lung (pneumothorax), or part of the lung does not fill with air (atelectasis).",
        "on_scan": "A chest X-ray can show it: an edge of lung with no lung markings beyond it, or a part of the lung that looks "
                   "smaller and whiter.",
        "symptoms": ["Sudden shortness of breath", "Fast heart rate", "Chest pain", "No symptoms if a small area is affected"],
        "treatment": ["Depends on the cause and size; a large collapse may need a tube to remove the air"],
        "precautions": ["Do not fly or dive until a doctor says it is safe"],
        "urgent": ["Sudden or worsening breathlessness or chest pain"],
        "topic": "Collapsed Lung", "url": "https://medlineplus.gov/collapsedlung.html",
    },
    "lung_mass": {
        "name": "Spot or mass in the lung (nodule)",
        "scans": ["xray"],
        "icon": "icon-alert-circle",
        "summary": "A round spot in the lung. Many are harmless (old infection or scars); some are lung cancer, which is sometimes "
                   "first found on a chest X-ray done for another reason.",
        "on_scan": "A chest X-ray may show a round white spot. A chest CT, and sometimes a biopsy, is needed to tell what it is.",
        "symptoms": ["Often none", "A cough that does not go away or gets worse", "Coughing up blood", "Weight loss for no known reason"],
        "treatment": ["Decided by specialists after a CT and other tests; harmless spots are often just watched with repeat scans"],
        "precautions": ["Do not ignore it: book the follow-up test your doctor advises", "Stop smoking"],
        "urgent": ["Coughing up blood", "Severe breathlessness"],
        "topic": "Lung Cancer", "url": "https://medlineplus.gov/lungcancer.html",
    },
    "spinal_stenosis": {
        "name": "Narrowing of the spinal canal (spinal stenosis)",
        "scans": ["mri"],
        "icon": "icon-activity",
        "summary": "The spinal canal narrows and puts pressure on the nerves or spinal cord, mostly in people over 50.",
        "on_scan": "An MRI shows the narrowed canal and which nerves are pressed.",
        "symptoms": ["Neck or back pain", "Numbness, weakness, cramping or pain in the arms or legs", "Pain going down the leg"],
        "treatment": ["Medicines a doctor recommends, physical therapy, braces, and sometimes surgery"],
        "precautions": ["Stay active within comfort; ask before starting exercises"],
        "urgent": ["Loss of bladder or bowel control", "Weakness in the legs that is getting worse"],
        "topic": "Spinal Stenosis", "url": "https://medlineplus.gov/spinalstenosis.html",
    },
})

# Order of cards on each scan tab.
BY_SCAN = {
    "xray": ["fracture", "pneumonia", "tuberculosis", "pleural_effusion", "collapsed_lung", "lung_mass", "osteoarthritis"],
    "ct": ["stroke", "head_injury", "kidney_stone", "appendicitis"],
    "mri": ["herniated_disk", "spinal_stenosis", "knee_ligament", "multiple_sclerosis", "brain_tumor", "stroke"],
    "ultrasound": ["gallstones", "kidney_stone", "uterine_fibroids", "ovarian_cyst"],
}

TOPIC_TO_KEY = {c["topic"]: k for k, c in CONDITIONS.items()}


def card(key):
    """One condition card with its key and source, or None."""
    condition = CONDITIONS.get(key)
    if not condition:
        return None
    return dict(condition, key=key, source=MEDLINEPLUS,
                disease_url="/disease?q=" + condition["topic"].replace(" ", "+"))


def cards_for(scan_id):
    return [card(k) for k in BY_SCAN.get(scan_id, [])]
