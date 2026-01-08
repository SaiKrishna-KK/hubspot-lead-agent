"""LLM workflow orchestration using Claude."""

import json
from typing import Optional

from anthropic import Anthropic
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import settings
from src.core.logging import get_logger
from src.core.models import (
    ExtractedData,
    IntentType,
    LeadAnalysis,
    LeadInput,
    UrgencyLevel,
)
from src.llm.prompts import (
    CLASSIFICATION_PROMPT,
    EXTRACTION_PROMPT,
    FOLLOW_UP_EMAIL_PROMPT,
    NEXT_STEPS_PROMPT,
    SCORING_PROMPT,
    SUMMARY_PROMPT,
)

logger = get_logger(__name__)


class LeadAnalyzer:
    """Orchestrates LLM workflow for lead analysis."""

    def __init__(self) -> None:
        """Initialize the lead analyzer with Claude client."""
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.model = "claude-sonnet-4-5-20250929"

    async def analyze_lead(
        self, lead: LeadInput, rag_context: Optional[str] = None
    ) -> LeadAnalysis:
        """Run complete lead analysis workflow.

        Args:
            lead: Input lead data
            rag_context: Optional context from RAG retrieval

        Returns:
            Complete lead analysis
        """
        logger.info("starting_lead_analysis", email=lead.email)

        # Step 1: Classify intent
        intent = await self._classify_intent(lead)
        logger.info("intent_classified", intent=intent.value, email=lead.email)

        # Step 2: Extract structured data
        extracted = await self._extract_data(lead, rag_context)
        logger.info(
            "data_extracted",
            urgency=extracted.urgency.value,
            services_count=len(extracted.requested_services),
            email=lead.email,
        )

        # Step 3: Score and route lead
        lead_score, suggested_owner = await self._score_lead(intent, lead, extracted)
        logger.info(
            "lead_scored",
            score=lead_score,
            owner=suggested_owner,
            email=lead.email,
        )

        # Step 4: Generate summary
        summary = await self._generate_summary(lead, intent, extracted)

        # Step 5: Generate next steps
        next_steps = await self._generate_next_steps(
            intent, extracted, lead_score
        )

        # Step 6: Generate personalized follow-up email
        follow_up = await self._generate_follow_up(
            lead, intent, extracted, rag_context
        )

        return LeadAnalysis(
            intent=intent,
            extracted_data=extracted,
            lead_score=lead_score,
            suggested_owner=suggested_owner,
            summary=summary,
            next_steps=next_steps,
            follow_up_email=follow_up,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def _classify_intent(self, lead: LeadInput) -> IntentType:
        """Classify lead intent using Claude.

        Args:
            lead: Input lead data

        Returns:
            Classified intent type
        """
        prompt = CLASSIFICATION_PROMPT.format(
            name=lead.name,
            email=lead.email,
            company=lead.company or "Not provided",
            message=lead.message,
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=500,
            temperature=0.3,
            messages=[{"role": "user", "content": prompt}],
        )

        result_text = response.content[0].text.lower()

        # Extract intent from response
        for intent in IntentType:
            if intent.value in result_text:
                return intent

        # Default to sales if unclear
        logger.warning(
            "intent_classification_unclear",
            response=result_text,
            defaulting_to="sales",
        )
        return IntentType.SALES

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def _extract_data(
        self, lead: LeadInput, rag_context: Optional[str] = None
    ) -> ExtractedData:
        """Extract structured data from lead message.

        Args:
            lead: Input lead data
            rag_context: Optional RAG context for better extraction

        Returns:
            Extracted structured data
        """
        context_section = (
            f"Relevant context about our services:\n{rag_context}\n"
            if rag_context
            else ""
        )

        prompt = EXTRACTION_PROMPT.format(
            message=lead.message, context=context_section
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1000,
            temperature=0.2,
            messages=[
                {
                    "role": "user",
                    "content": f"{prompt}\n\nProvide your response as a JSON object with keys: budget, timeline, pain_points (array), requested_services (array), urgency (critical/high/medium/low), keywords (array).",
                }
            ],
        )

        result_text = response.content[0].text

        # Try to parse JSON response
        try:
            # Extract JSON from response (handle markdown code blocks)
            json_start = result_text.find("{")
            json_end = result_text.rfind("}") + 1
            if json_start != -1 and json_end > json_start:
                json_str = result_text[json_start:json_end]
                data = json.loads(json_str)

                return ExtractedData(
                    budget=data.get("budget"),
                    timeline=data.get("timeline"),
                    pain_points=data.get("pain_points", []),
                    requested_services=data.get("requested_services", []),
                    urgency=UrgencyLevel(
                        data.get("urgency", "medium").lower()
                    ),
                    keywords=data.get("keywords", []),
                )
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.warning(
                "extraction_json_parse_failed",
                error=str(e),
                response=result_text[:200],
            )

        # Fallback: basic extraction from text
        return self._fallback_extraction(result_text)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def _score_lead(
        self, intent: IntentType, lead: LeadInput, extracted: ExtractedData
    ) -> tuple[int, Optional[str]]:
        """Score lead and suggest owner.

        Args:
            intent: Classified intent
            lead: Input lead data
            extracted: Extracted data

        Returns:
            Tuple of (lead_score, suggested_owner)
        """
        extracted_info = json.dumps(
            {
                "budget": extracted.budget,
                "timeline": extracted.timeline,
                "urgency": extracted.urgency.value,
                "services": extracted.requested_services,
                "pain_points": extracted.pain_points,
            },
            indent=2,
        )

        prompt = SCORING_PROMPT.format(
            intent=intent.value,
            company=lead.company or "Not provided",
            extracted_info=extracted_info,
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=500,
            temperature=0.3,
            messages=[{"role": "user", "content": prompt}],
        )

        result_text = response.content[0].text

        # Extract score (look for number)
        import re

        score_match = re.search(r"\b(\d{1,3})\b", result_text)
        score = int(score_match.group(1)) if score_match else 50

        # Ensure score is in valid range
        score = max(0, min(100, score))

        # Extract suggested owner
        owner = None
        result_lower = result_text.lower()
        if "sales" in result_lower:
            owner = "Sales"
        elif "partnership" in result_lower:
            owner = "Partnerships"
        elif "support" in result_lower:
            owner = "Support"

        return score, owner

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def _generate_summary(
        self, lead: LeadInput, intent: IntentType, extracted: ExtractedData
    ) -> str:
        """Generate executive summary.

        Args:
            lead: Input lead data
            intent: Classified intent
            extracted: Extracted data

        Returns:
            Executive summary
        """
        extracted_info = json.dumps(
            {
                "budget": extracted.budget,
                "timeline": extracted.timeline,
                "urgency": extracted.urgency.value,
                "services": extracted.requested_services,
                "pain_points": extracted.pain_points,
            },
            indent=2,
        )

        prompt = SUMMARY_PROMPT.format(
            name=lead.name,
            company=lead.company or "Not provided",
            intent=intent.value,
            extracted_info=extracted_info,
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=300,
            temperature=0.5,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text.strip()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def _generate_next_steps(
        self, intent: IntentType, extracted: ExtractedData, lead_score: int
    ) -> list[str]:
        """Generate recommended next steps.

        Args:
            intent: Classified intent
            extracted: Extracted data
            lead_score: Calculated lead score

        Returns:
            List of 1-3 next steps
        """
        extracted_info = json.dumps(
            {
                "budget": extracted.budget,
                "timeline": extracted.timeline,
                "services": extracted.requested_services,
                "pain_points": extracted.pain_points,
            },
            indent=2,
        )

        prompt = NEXT_STEPS_PROMPT.format(
            lead_score=lead_score,
            intent=intent.value,
            urgency=extracted.urgency.value,
            extracted_info=extracted_info,
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=400,
            temperature=0.4,
            messages=[{"role": "user", "content": prompt}],
        )

        result_text = response.content[0].text

        # Parse list items
        steps = []
        for line in result_text.split("\n"):
            line = line.strip()
            # Remove list markers (1., -, *, etc.)
            if line and (
                line[0].isdigit()
                or line.startswith("-")
                or line.startswith("*")
            ):
                clean_line = line.lstrip("0123456789.-* ").strip()
                if clean_line:
                    steps.append(clean_line)

        return steps[:3] if steps else ["Schedule discovery call to understand needs"]

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def _generate_follow_up(
        self,
        lead: LeadInput,
        intent: IntentType,
        extracted: ExtractedData,
        rag_context: Optional[str] = None,
    ) -> str:
        """Generate personalized follow-up email.

        Args:
            lead: Input lead data
            intent: Classified intent
            extracted: Extracted data
            rag_context: Optional RAG context

        Returns:
            Follow-up email body
        """
        rag_section = (
            f"Use this context about our relevant services/expertise:\n{rag_context}\n"
            if rag_context
            else "Note: General HubSpot partner agency capabilities apply."
        )

        prompt = FOLLOW_UP_EMAIL_PROMPT.format(
            name=lead.name,
            company=lead.company or "your organization",
            intent=intent.value,
            pain_points=", ".join(extracted.pain_points) or "your challenges",
            requested_services=", ".join(extracted.requested_services)
            or "HubSpot solutions",
            message=lead.message[:200],  # Include snippet of original message
            rag_context=rag_section,
        )

        response = self.client.messages.create(
            model=self.model,
            max_tokens=800,
            temperature=0.6,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text.strip()

    def _fallback_extraction(self, text: str) -> ExtractedData:
        """Fallback extraction when JSON parsing fails.

        Args:
            text: Raw text response

        Returns:
            Best-effort extracted data
        """
        text_lower = text.lower()

        # Detect urgency keywords
        urgency = UrgencyLevel.MEDIUM
        if any(word in text_lower for word in ["urgent", "asap", "critical", "immediately"]):
            urgency = UrgencyLevel.HIGH
        elif any(word in text_lower for word in ["soon", "quickly"]):
            urgency = UrgencyLevel.MEDIUM
        elif any(word in text_lower for word in ["explore", "consider", "future"]):
            urgency = UrgencyLevel.LOW

        # Extract basic services mentioned
        services = []
        service_keywords = [
            "hubspot",
            "crm",
            "marketing automation",
            "sales enablement",
            "integration",
            "migration",
            "implementation",
        ]
        for keyword in service_keywords:
            if keyword in text_lower:
                services.append(keyword.title())

        return ExtractedData(
            urgency=urgency,
            requested_services=services[:5],  # Limit to 5
            keywords=[],
        )
