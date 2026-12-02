# Submission draft: The Other Corner

**Title:** The Other Corner
**Tagline:** Every conflict has more than one corner.
**Repo:** https://github.com/BerimboloEnterprises/theothercorner

## What I built and the problem it solves

When we are in a conflict, we see our own corner clearly and everyone else's as a caricature, then respond to the caricature. The Other Corner is a single-purpose app that slows that moment down.

You describe a conflict, such as an angry parent at a children's jiu-jitsu tournament. Amazon Bedrock identifies three stakeholders and shows each one's possible perspective, motivations, concerns, unmet needs and blind spots, plus a kind but honest challenge to your own corner. You pick one of three response options or write your own. Bedrock then simulates how each person might react, gives a qualitative escalation level, lists unintended consequences, assesses your response candidly and proposes a genuinely different alternative. You can try another response and compare outcomes in a before-and-after table.

The app shows no invented percentages. Outcomes use a four-step qualitative scale and every screen says these are illustrations, not predictions. The pattern is reusable for managers, parents, referees, engineers and anyone about to say something they cannot unsay.

## How I built it

- **AWS services:** Amazon Bedrock Converse API (`bedrock-runtime`) through boto3. No other AWS services or infrastructure.
- **Model:** Amazon Nova Pro (`eu.amazon.nova-pro-v1:0`) on Amazon Bedrock in `eu-north-1`, shown in the header badge of every screenshot.
- **App:** Python and Streamlit, with session state for run history and comparison.
- **Prompt orchestration:** Two separate system prompts. The first creates stakeholders and options. The second receives those stakeholders and the chosen response and simulates reactions. Both demand JSON only.
- **Structured output:** Responses are parsed tolerantly and validated in code (three stakeholders, options and reactions, required fields, levels normalised). Invalid output triggers one retry with the reason attached.
- **Responsible AI by design:** Scenario text is treated as untrusted data (sanitised and tagged). Inner states are hedged as possibilities, and the prompts require a blind spot and an uncertainty note for every stakeholder. The prompts separate empathy from agreement and forbid blind validation of the user. The model is instructed to return a safety note when a scenario involves danger or self-harm (designed behaviour, not exercised in my testing).
- **Resilience:** Visible loading indicators, friendly errors for access, throttling, credentials and malformed output, and a header badge that always shows the exact model in use.

## One thing I learned / would build next

Getting a model to be warm and honest at the same time is mostly prompt design: hedged language and a mandatory "blind spot" per person kept the stakeholders from becoming either villains or saints. Next I would add a role-play mode that lets you rehearse the actual words with a simulated stakeholder, and Bedrock Guardrails for safety.

## Screenshots to attach (3)

1. `screenshots/01-three-corners.png` : three visually distinct stakeholder cards with hedged perspectives and blind spots.
2. `screenshots/02-simulated-reactions.png` : simulated reactions, qualitative escalation risk, unintended consequences and an alternative response.
3. `screenshots/03-before-and-after.png` : comparison of two responses across every corner.

## Pre-submit checklist

- [x] Repository is public and contains no credentials (checked: loads without login, secret scan clean)
- [ ] 3 screenshots uploaded to the Builder Center project
- [ ] Repo link added to the project
