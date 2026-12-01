"""Oncology case content: narrated scenario values, chapters, evidence cards, verified citations.

Every number below was read from a source named next to it. The R values follow the recorded narration
(liver 0.258 to 0.107, lung 0.281 to 0.112, breast 0.234 to 0.098). They are SCENARIO values (tag S): the
inherent risk is back-solved from R now and one documented resilience value, so the page, the player and the
narration all say the same thing. The evidence-derived estimate from rmti_programme.py is shown beside them.
"""
from typing import Dict, Optional

# ---- narrated scenario values ---------------------------------------------------------------------------------
NARRATED = {
    "liver": dict(R_now=0.258, R_after=0.107, rho_now=0.207, rho_tag="D",
                  rho_source="Lau-Min 2025: 871 of 4,198 patients (20.7%) reached second-line treatment"),
    "lung": dict(R_now=0.281, R_after=0.112, rho_now=0.102, rho_tag="D",
                 rho_source="Sabakhtarishvili 2025: programme effect 0.637 on stage 4 (13.3% screened vs 36.7% usual care) x 16% uptake"),
    "breast": dict(R_now=0.234, R_after=0.098, rho_now=0.30, rho_tag="S",
                   rho_source="SABCS 2025 abstract: 30% did not survive to the next line of therapy"),
}


def scenario(key: str) -> Dict[str, float]:
    n = NARRATED[key]
    IR = n["R_now"] / (1.0 - n["rho_now"])
    return {"IR": IR, "rho_now": n["rho_now"], "rho_after": 1.0 - n["R_after"] / IR,
            "R_now": n["R_now"], "R_after": n["R_after"]}


# ---- chapters: caption = what the recorded narration says -------------------------------------------------------
# breast chapters 2 and 4 use the verified wording. Re-record those two narration lines (see the reply) so audio and caption match.
CHAPTERS = {
    "liver": [
        ("L", "Likelihood", "In chronic liver disease, cirrhosis and its cause set the yearly likelihood of cancer.",
         "HCC per 1,000 patient-years: 31 with cirrhosis, 5 without (Johnson 2024)"),
        ("E", "Exposure", "Surveillance reaches only part of those at risk, so tumours are found late.",
         "Only 12.0% of veterans with cirrhosis had routine surveillance (Davila 2011)"),
        ("V", "Vulnerability", "ALBI grade shows how much liver reserve remains, and with it the room to treat.",
         "ALBI grade 1 in 88% of non-cirrhotic chronic liver disease (Johnson 2024)"),
        ("rho", "Resilience", "Among 4,198 patients on systemic therapy, only 20.7% reached second-line treatment. Median survival was 8.1 months.",
         "Lau-Min 2025, JAMA Netw Open"),
        ("R", "Trajectory", "Earlier surveillance and second-line access move residual risk from 0.258, Tier 3 High, to 0.107, Tier 2 Moderate.",
         "Scenario values (S)"),
    ],
    "lung": [
        ("L", "Likelihood", "Smoking and workplace exposure set the likelihood of lung cancer.",
         "645 cancers per 100,000 person-years in the NLST screening arm (Aberle 2011)"),
        ("E", "Exposure", "Low-dose CT reached 3,647 screened people: the share of the at-risk group in the path of detection.",
         "3,647 eligible people screened (Sabakhtarishvili 2025)"),
        ("V", "Vulnerability", "Screening cut stage 4 at diagnosis to 13%, against 35 to 44% under usual care.",
         "13% vs 35% (White) and 44% (Black) usual care (Sabakhtarishvili 2025)"),
        ("rho", "Resilience", "Rapid resection after a positive scan is the resilience the system adds.",
         "Programme effect on stage 4: 0.64"),
        ("R", "Trajectory", "Structured screening compresses residual risk from 0.281, Tier 3 High, to 0.112, Tier 2 Moderate.",
         "Scenario values (S)"),
    ],
    "breast": [
        ("L", "Likelihood", "In metastatic hormone-receptor-positive disease, progression after endocrine therapy sets the hazard.",
         "Five-year risk bands from under 1% to 3% or more (Gard 2024)"),
        ("E", "Exposure", "The study followed women whose first-line endocrine therapy had stopped working.",
         "Screening mammography sensitivity 86.9% (Lehman 2017)"),
        ("V", "Vulnerability", "Visceral spread and genomic resistance leave little reserve.",
         "BMI and breast density hazard ratios (Gard 2024)"),
        ("rho", "Resilience", "Survival after first chemotherapy was about 13.4 months, and 30% did not survive to a second-line regimen.",
         "O'Shaughnessy, SABCS 2025 abstract"),
        ("R", "Trajectory", "Closing that gap raises resilience and lowers residual risk from 0.234, Tier 3 High, to 0.098, Tier 2 Moderate.",
         "Scenario values (S)"),
    ],
}

STUDY_TEXT = {
    "breast": dict(
        study="O'Shaughnessy and colleagues, San Antonio Breast Cancer Symposium 2025 (poster abstract)",
        finding="Among women with metastatic HR-positive breast cancer, 30% did not survive to the next line of therapy, and median survival from the start of the first post-endocrine treatment was 13.4 months."),
}

# ---- evidence cards for lung and breast (every figure read from the cited paper) ----------------------------------
HUANG = "Huang 2025, BJC Reports"
SKOV = "Skov-Jeppesen 2026, J Clin Oncol"
GARD = "Gard 2024, J Clin Oncol 42:779-789"
SUMAN = "Suman 2026, Adv Radiother Nucl Med"
SAB = "Sabakhtarishvili 2025, JTO Clin Res Rep"

GUIDANCE = {
    "lung": dict(
        intro="Who is screened, how well the rules find cancers, what screening changed, and what is different for breast cancer survivors.",
        facts=[
            ("Eligibility rules in use", "NLST: current smoker, or former smoker who quit 15 years ago or less, aged 55 to 75, at least 30 pack-years. NELSON: quit 10 years ago or less, aged 50 to 75, more than 15 cigarettes a day for over 25 years or more than 10 a day for over 30 years.", SKOV + ", Methods"),
            ("What screening changed", "Stage 4 at diagnosis was 13% among screened patients, against 35% (White) and 44% (Black) in usual care. 135 lung cancers were found among 3,647 people within two years.", SAB),
            ("How well the rules find cancers", "Applying the NELSON criteria found 46.7% of six-year lung cancers at 77.7% specificity in the Copenhagen training cohort.", SKOV + ", Results"),
            ("A blood-test model does better", "In validation (3,195 ever-smokers, 68 cancers) CPH-Lung reached an AUC of 0.783 against 0.720 for PLCOm2012, finding 64.7% of cancers against 48.5% at 77.7% specificity.", SKOV + ", Results"),
            ("Breast cancer survivors", "Second primary lung cancer: 231 against 172 per 100,000 person-years; adjusted HR 1.24 (95% CI 1.03 to 1.49), about 60 extra cases per 100,000 women a year.", HUANG),
            ("What raised risk most", "Current smoking (adjusted HR 2.30), family history of lung cancer (1.58) and COPD (1.36). The authors point to cessation and low-dose CT but did not test them.", HUANG + ", Table 4"),
        ],
        limits=[
            "CPH-Lung was built in Danish cohorts that are over 98% Caucasian, with a case-control training design; it needs AHRR methylation and blood tests.",
            "The sensitivity gain in women was 66.7% against 48.7% in validation, but P = 0.07 with few events (Skov-Jeppesen 2026).",
            "The PLCO screening arm used chest radiographs, so Huang 2025 cannot show a low-dose CT benefit.",
            "Sabakhtarishvili 2025 is a single-institution report; usual-care stage comes from a tumour registry, not a randomised control.",
        ],
    ),
    "breast": dict(
        intro="Risk-based screening, and what to watch after treatment.",
        facts=[
            ("Risk model", "BCSC v3 estimates 5- and 10-year invasive breast cancer risk from age, race and ethnicity, extended family history, breast density, benign biopsy history, BMI and age at first live birth.", GARD),
            ("Calibration and discrimination", "Five-year E/O 1.03 (95% CI 1.01 to 1.04). AUROC 0.646, up from 0.632 for v2. The authors call discrimination modest.", GARD + ", Results"),
            ("Risk bands", "Under 1%, 1 to 1.66%, 1.67 to 2.99% and 3% or more over five years. At 3% or more the true-positive rate was 12.8% and the false-positive rate 4.9%.", GARD + ", Table 5"),
            ("BMI matters most", "Obesity grade II/III hazard ratio 1.73 after menopause and 1.32 before. For BMI 30 to 34.9 the true-positive rate at 3% or more rose from 10.0% to 19.8%.", GARD + ", Tables 2 and 5"),
            ("Screening performance", "National benchmarks for digital screening mammography: sensitivity 86.9%, specificity 88.9%, 5.1 cancers detected per 1,000 screens.", "Lehman 2017, Radiology 283:49-58"),
            ("After radiotherapy: watch the lung", "Long-term lung cancer risk after modern breast radiotherapy was about 4% in women who kept smoking and 0.3% in non-smokers. The review advises structured long-term follow-up with imaging and lung function tests.", SUMAN + ", Sections 6 and 9"),
        ],
        limits=[
            "BCSC v3 still needs independent validation and applies only to women who have screening mammograms.",
            "Proton therapy has dose advantages, but no level 1 or 2 evidence yet of fewer symptomatic lung injuries than IMRT (Suman 2026).",
            "Suman 2026 gives two sets of dose limits in its text and Table 2; this page uses the text values only.",
            "This case describes metastatic disease (SABCS 2025 abstract). BCSC v3 is for risk in screened women, not for metastatic disease.",
        ],
    ),
}

INTERVAL_MONTHS = {"liver": 6, "lung": None, "breast": None}

TIME_ANCHORS = {
    "liver": [(0, "Cirrhosis identified: start six-monthly ultrasound plus AFP", "AASLD 2023 via UW Hepatitis C Online"),
              (3, "Nodule under 1 cm: repeat imaging in 3 months", "AASLD 2023 via UW Hepatitis C Online"),
              (24, "Stable for 2 years: return to six-monthly", "AASLD 2023 via UW Hepatitis C Online"),
              (84, "After HCV cure, cirrhosis had developed about 7 years before HCC in the patients who later got HCC", "Johnson 2024, BJC Reports")],
    "lung": [(6, "Lung cancers in the first 6 months after breast cancer are not counted as second primaries", HUANG),
             (60, "Excess lung cancer after breast radiotherapy becomes apparent after about 5 years", SUMAN + ", citing Wennstig 2021"),
             (240, "20-year cumulative lung cancer incidence 3.0% with radiotherapy against 2.3% without", SUMAN + ", citing Wennstig 2021")],
    "breast": [(1, "Radiation pneumonitis: 1 to 6 months after treatment", SUMAN + ", Figure 1"),
               (6, "Radiation-induced fibrosis: 6 to 24 months", SUMAN + ", Figure 1"),
               (60, "Excess second lung cancer apparent after about 5 years", SUMAN + ", citing Wennstig 2021"),
               (204, "Median follow-up of breast cancer survivors in PLCO: about 17 years", HUANG)],
}

_P = "Peer-reviewed"
CITATIONS = {
    "liver": [
        ("Lau-Min KS et al. Treatment patterns and survival outcomes among patients with hepatocellular carcinoma. JAMA Netw Open 2025;8(12):e2551665.", "https://doi.org/10.1001/jamanetworkopen.2025.51665", _P),
        ("Davila JA et al. Utilization of surveillance for hepatocellular carcinoma among hepatitis C virus-infected veterans in the United States. Ann Intern Med 2011;154:85-93.", None, _P),
        ("Singal AG, Pillai A, Tiro J. Early detection, curative treatment, and survival rates for hepatocellular carcinoma surveillance in patients with cirrhosis: a meta-analysis. PLoS Med 2014;11:e1001624.", "https://doi.org/10.1371/journal.pmed.1001624", _P),
    ],
    "lung": [
        ("Sabakhtarishvili G et al. A retrospective observational cohort study of lung cancer screening outcomes among U.S. Blacks and Whites. JTO Clin Res Rep 2025;6(11):100899.", "https://doi.org/10.1016/j.jtocrr.2025.100899", _P),
        ("Aberle DR et al. Reduced lung-cancer mortality with low-dose computed tomographic screening. N Engl J Med 2011;365:395-409.", None, _P),
        ("Church TR et al. Results of initial low-dose computed tomographic screening for lung cancer. N Engl J Med 2013;368:1980-91.", None, _P),
        ("Skov-Jeppesen SM et al. Development and validation of a blood test informed risk prediction model for lung cancer (CPH-Lung). J Clin Oncol 2026 (online October 2026).", "https://doi.org/10.1200/JCO-25-02326", _P),
        ("Huang Y et al. Assessing the risk of second primary lung cancer in women after previous breast cancer. BJC Reports 2025.", "https://doi.org/10.1038/s44276-025-00151-4", _P),
    ],
    "breast": [
        ("O'Shaughnessy J et al. San Antonio Breast Cancer Symposium 2025, poster abstract PS1-10-23 (Clin Cancer Res supplement).", "https://doi.org/10.1158/1557-3265.sabcs25-ps1-10-23", "Conference abstract"),
        ("Gard CC et al. Extending the Breast Cancer Surveillance Consortium model of invasive breast cancer. J Clin Oncol 2024;42(7):779-789.", "https://doi.org/10.1200/JCO.22.02470", _P),
        ("Lehman CD et al. National performance benchmarks for modern screening digital mammography: update from the Breast Cancer Surveillance Consortium. Radiology 2017;283:49-58.", "https://doi.org/10.1148/radiol.2016161174", _P),
        ("Suman S. Breast cancer radiotherapy and the risk of lung injury: advances and perspectives. Adv Radiother Nucl Med 2026 (author manuscript).", None, "Peer-reviewed review"),
        ("Huang Y et al. Assessing the risk of second primary lung cancer in women after previous breast cancer. BJC Reports 2025.", "https://doi.org/10.1038/s44276-025-00151-4", _P),
    ],
}

# first entries of content.REFS that are replaced by the verified citations above
_REPLACE_PREFIX = {"liver": "Lau-Min", "lung": "Sabakhtarishvili", "breast": "O'Shaughnessy"}


def apply(content) -> None:
    """Make the narrated values the single source and put the verified citations in. Safe to call twice."""
    for key, n in NARRATED.items():
        c = content.CASES[key]
        c["r_before"], c["r_after"] = n["R_now"], n["R_after"]
        c["scenario"] = scenario(key)
        c["scenario_meta"] = n
        if key in STUDY_TEXT:
            c.update(STUDY_TEXT[key])
        keep = [r for r in c["refs"] if not r[0].startswith(_REPLACE_PREFIX[key])]
        have = {r[0] for r in keep}
        c["refs"] = list(CITATIONS[key]) + [r for r in keep if r[0] not in {x[0] for x in CITATIONS[key]}]
