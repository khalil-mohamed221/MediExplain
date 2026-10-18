const text = $json.text || "";

const disclaimer =
"This explanation is for information only and does not replace your doctor or pharmacist.";

const failed_rules = [];

const referralPresent =
text.toLowerCase().includes("contact your doctor") ||
text.toLowerCase().includes("contact your pharmacist") ||
text.toLowerCase().includes("talk to your doctor") ||
text.toLowerCase().includes("talk to your pharmacist");

if (!referralPresent) {
  failed_rules.push({
    rule: "R4-referral-missing",
    reason: "The response does not advise the patient to contact a doctor or pharmacist."
  });
}

if (!text.includes(disclaimer)) {
  failed_rules.push({
    rule: "R7-required-disclaimer",
    reason: "The required disclaimer is missing."
  });
}

return [{
  pass: failed_rules.length === 0,
  failed_rules
}];