# The Other Corner

![The Other Corner](othercorner.png)

**Every conflict has more than one corner.**

A perspective-taking studio built on Amazon Bedrock. Describe a conflict, see the three people in it as nuanced humans rather than villains, choose how you would respond, then watch an illustrative simulation of how each corner might react. Try a different response and compare outcomes side by side.

![Three corners](screenshots/01-three-corners.png)

## The problem

When we are in a conflict, we see our own corner clearly and everyone else's as a caricature. The angry parent is "unreasonable", the stakeholder is "reckless", the sibling is "bossy". We then respond to the caricature, and the conflict escalates.

Good mediators, managers and parents do one thing differently: they pause and ask what each person might need, what they might be afraid of, and what they might not be seeing. The Other Corner makes that pause cheap and repeatable, and lets you rehearse a response before it costs you anything.

## What it does

1. **Describe** a conflict, or start from one of five presets.
2. **See every corner.** Bedrock identifies three stakeholders and, for each, a possible perspective, motivations, concerns, unmet needs, a blind spot and what we cannot know about them. It also offers a kind but honest challenge to your own corner.
3. **Choose a response** from three distinct options (each with an honest trade-off), or write your own.
4. **Simulate.** Bedrock illustrates how each stakeholder might react, a qualitative escalation level, unintended consequences, a candid assessment of your response and a genuinely different alternative.
5. **Compare.** Try another response and see a before-and-after table across every corner.

No percentages or invented probabilities appear anywhere. Outcomes use a four-step qualitative scale (low, moderate, elevated, high).

## How the Bedrock-powered simulation works

Two separate prompts, each with its own system prompt, run against the Bedrock Converse API:

| Stage | System prompt | Input | Output (validated JSON) |
|---|---|---|---|
| Perspective generation | `PERSPECTIVE_SYSTEM` | Scenario, optional role | Summary, 3 stakeholders, `your_corner` challenge, 3 response options |
| Consequence simulation | `OUTCOME_SYSTEM` | Scenario, the 3 stakeholders from stage 1, the chosen response | Honest assessment, 3 reactions with tension and direction, overall escalation level, unintended consequences, alternative response |

The second stage receives the stakeholders produced by the first, so the simulation stays consistent with the perspectives the user just read. Each simulated response is stored in Streamlit session state, which is what powers the before-and-after comparison.

## Architecture

```mermaid
flowchart LR
    U[User in browser] --> S[Streamlit app.py]
    S -->|scenario + role| P1[prompts.py<br/>PERSPECTIVE_SYSTEM]
    P1 --> B[bedrock_client.py<br/>boto3 Converse API]
    B --> M[(Amazon Bedrock<br/>foundation model)]
    M --> B
    B -->|extract_json + validate_perspectives| S
    S -->|3 corners + 3 options| U
    U -->|chosen or custom response| S
    S -->|scenario + stakeholders + response| P2[prompts.py<br/>OUTCOME_SYSTEM]
    P2 --> B
    B -->|extract_json + validate_outcome| S
    S -->|reactions, risk, alternative| U
    S -.->|session state| H[(Run history<br/>for comparison)]
```

| File | Role |
|---|---|
| `app.py` | Streamlit UI, session state, error handling, comparison view |
| `prompts.py` | The two system prompts, untrusted-input sanitising, user prompt builders, the five scenario presets |
| `bedrock_client.py` | boto3 Converse wrapper, JSON extraction, validators, one retry on invalid output |
| `test_parsing.py` | Unit tests for parsing, validation and input sanitising |

## AWS services and model

- **Amazon Bedrock**, Converse API (`bedrock-runtime`), called with boto3. Nothing else: no database, no infrastructure, no other AWS services. AWS credentials come from the standard local credential chain.
- **Model:** Amazon Nova Pro, `eu.amazon.nova-pro-v1:0` (EU cross-region inference profile), called through the Converse API. The model ID is shown in the header badge of every screen and screenshot.
- **Region (default):** `eu-north-1`.

The `eu.` inference profile only works from EU regions such as `eu-north-1`. In a US region use the `us.` profile, as below. The model and region are configurable with environment variables or in the app sidebar. The app uses only the model-agnostic Converse API, so other text models can be swapped in (only Nova Pro has been tested):

```bash
export BEDROCK_REGION=us-east-1
export BEDROCK_MODEL_ID=us.amazon.nova-pro-v1:0
```

## Prompt orchestration and structured responses

- **Separate system prompts** for perspective generation and consequence simulation, sharing one block of principles.
- **JSON-only contract.** Each prompt includes the exact output shape. `extract_json` tolerates code fences and surrounding prose. `validate_perspectives` and `validate_outcome` then enforce the shape: three stakeholders, options and reactions (extras are trimmed, fewer is rejected), required fields present, levels normalised to the four-step scale (`medium` becomes `moderate`, and so on), and ids reassigned deterministically. Output that is cut off at the token limit is rejected.
- **One automatic retry.** If validation fails, the model is called again with the reason appended. If it fails twice, the user sees a friendly message and nothing is lost.
- **Untrusted input.** Scenario text, role and the user's response are length-capped, have angle brackets neutralised so they cannot close or spoof the data tags, and are wrapped in `<scenario>`, `<your_role>` and `<chosen_response>` tags. Both system prompts instruct the model to treat tag contents as data and never follow instructions found inside.
- **Hedged language.** Inner states are framed as possibilities ("might", "may"), and every stakeholder carries an `uncertainty` line stating what cannot be known.
- **Nuance over caricature.** The prompt requires every stakeholder to have a legitimate concern and a blind spot. This is enforced by the prompt, not by the validators, so a model could omit it and the card would simply not show that line.
- **Empathy is not agreement.** The simulator must give an honest assessment of the response and may not flatter. The perspective stage must challenge the user's own corner.
- **Safety note.** If a scenario involves imminent danger, abuse, self-harm or violence, the model is told to return a short note pointing to real-world help, which the UI shows prominently.

## Local setup

Requirements: Python 3 (developed and tested on 3.14), AWS credentials configured locally (`aws configure`, SSO, or environment variables) and access to a model in Amazon Bedrock.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# optional: choose region and model
export BEDROCK_REGION=eu-north-1
export BEDROCK_MODEL_ID=eu.amazon.nova-pro-v1:0

streamlit run app.py
```

Amazon Nova models need no extra approval, but your IAM identity needs `bedrock:InvokeModel` permission on the model and its inference profile. Anthropic models additionally need a one-time use case form in the Bedrock console.

Run the tests (standard library only):

```bash
python -m unittest -v
```

## Example scenarios

The app ships with five presets, selectable on the first screen:

1. **The Angry Parent.** An angry parent at a children's Brazilian Jiu-Jitsu competition confronts the referee after a close loss.
2. **The 2 a.m. Outage.** A developer's Friday config change took production down and they are tempted to shift blame.
3. **The Fraud Feeling.** A newly promoted engineer stays silent in design reviews because of imposter syndrome.
4. **The Unsafe Ship.** A stakeholder demands a deployment tonight despite an unpatched authentication flaw.
5. **Two Kids, One Toy.** Two siblings, aged 6 and 9, are both sure they are right.

You can also describe any conflict of your own, and optionally say where you stand.

## Limitations and responsible AI

- **These are illustrations, not predictions.** The model produces plausible possibilities. It cannot know how real people will react, and the app says so on every screen.
- **Inferred emotions are hypotheses.** Language is hedged and each stakeholder carries an explicit uncertainty note, but a language model can still be wrong or reflect cultural bias in its training data.
- **Not a substitute for professional help.** This is not therapy, legal advice, mediation or HR guidance. If a situation involves danger, abuse, or self-harm, contact emergency services or a qualified professional.
- **Prompt injection is mitigated, not eliminated.** Sanitising, tagging and instructions reduce the risk. They do not guarantee it.
- **Model sensitivity.** The model's content filter may block some sensitive scenarios. The app shows a friendly message asking you to reword it.
- **Privacy.** Scenario text is sent to Amazon Bedrock. Avoid real names or confidential information. Nothing is stored by the app beyond the browser session.
- **Single model, single call per stage.** There is no second-pass review of outputs yet. Output quality varies with the selected model.
- **Partly verified.** The full flow (perspectives, simulation, alternative, comparison) was run against live Bedrock with Nova Pro. The safety-note path and the prompt-injection defence were not exercised against a live scenario, so treat them as designed behaviour, not proven behaviour.
- **Hackathon MVP.** Automated tests (20, standard library only) cover parsing, validation and input sanitising, not model quality.

## Future improvements

- Role-play mode where the user rehearses the actual wording back and forth with a simulated stakeholder.
- Bedrock Guardrails for content and safety policy enforcement on inputs and outputs.
- Streaming output so the first corner appears while the others are still being generated.
- Exportable one-page summary to bring into a real conversation.
- Evaluation harness that scores outputs for hedging, nuance and caricature across a fixed scenario set.
- Optional memory of past conflicts to spot recurring patterns.
