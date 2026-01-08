"""LLM prompt templates for lead analysis."""

CLASSIFICATION_PROMPT = """You are analyzing an inbound lead for a HubSpot partner agency specializing in CRM, marketing automation, and sales enablement.

Lead Information:
Name: {name}
Email: {email}
Company: {company}
Message: {message}

Classify the lead's intent into one of these categories:
- sales: Looking to purchase services or solutions
- support: Existing customer needing help
- partnership: Interested in collaboration or partnership
- spam: Low-quality, irrelevant, or automated submission

Provide your classification with reasoning."""

EXTRACTION_PROMPT = """Extract structured information from this lead inquiry for a HubSpot partner agency.

Lead Message:
{message}

{context}

Extract the following information if mentioned (use null if not found):
1. Budget or budget range
2. Project timeline or deadline
3. Pain points or challenges they're facing
4. Specific services they're interested in (e.g., HubSpot implementation, CRM migration, marketing automation, sales enablement, custom integrations)
5. Urgency level (critical/high/medium/low)
6. Key keywords or topics

Be precise and extract only what's explicitly mentioned or strongly implied."""

SCORING_PROMPT = """Score this lead on a scale of 0-100 based on qualification criteria for a HubSpot partner agency.

Lead Data:
Intent: {intent}
Company: {company}
Extracted Information:
{extracted_info}

Scoring factors:
- Intent quality (sales=high, partnership=medium, support=low, spam=0)
- Company presence (enterprise=high, SMB=medium, none=low)
- Budget mentioned (specific budget=high, range=medium, none=low)
- Timeline clarity (urgent/specific=high, vague=medium, none=low)
- Service alignment (specific HubSpot services=high, vague=medium, off-topic=low)
- Pain point clarity (specific=high, vague=low)

Provide a score (0-100) and suggest the best owner type (Sales, Partnerships, Support, or None for spam)."""

SUMMARY_PROMPT = """Create a concise 2-3 sentence executive summary of this lead for a sales team.

Lead Information:
Name: {name}
Company: {company}
Intent: {intent}
Extracted Data:
{extracted_info}

Focus on: who they are, what they need, and why they're reaching out now."""

NEXT_STEPS_PROMPT = """Based on this lead analysis, provide 1-3 specific, actionable next steps for the assigned owner.

Lead Score: {lead_score}
Intent: {intent}
Urgency: {urgency}
Extracted Information:
{extracted_info}

Make steps concrete and time-bound where appropriate (e.g., "Schedule discovery call within 24 hours", "Send case study on CRM migration")."""

FOLLOW_UP_EMAIL_PROMPT = """Write a personalized follow-up email for this lead. Keep it human, concise (3-4 short paragraphs), and focused on their needs.

Lead Information:
Name: {name}
Company: {company}
Intent: {intent}
Pain Points: {pain_points}
Requested Services: {requested_services}
Message Context: {message}

{rag_context}

Tone: Professional but warm, helpful not salesy.
Structure:
1. Acknowledge their inquiry and specific pain points
2. Briefly mention relevant expertise/solutions (reference RAG context if provided)
3. Propose next step (call, meeting, or resource)
4. Clear call-to-action

Do not include subject line or signature block. Start with the greeting."""
