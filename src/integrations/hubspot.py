"""HubSpot CRM integration with mock mode support."""

import uuid
from typing import Any, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import settings
from src.core.logging import get_logger
from src.core.models import LeadAnalysis, LeadInput

logger = get_logger(__name__)


class HubSpotClient:
    """HubSpot API client with mock mode for testing."""

    def __init__(self) -> None:
        """Initialize HubSpot client."""
        self.base_url = settings.hubspot_api_base
        self.mock_mode = settings.hubspot_mock_mode
        self.headers = {
            "Authorization": f"Bearer {settings.hubspot_access_token}",
            "Content-Type": "application/json",
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def create_or_update_contact(
        self, lead: LeadInput, analysis: LeadAnalysis
    ) -> str:
        """Create or update a contact in HubSpot.

        Args:
            lead: Input lead data
            analysis: Analyzed lead data

        Returns:
            HubSpot contact ID
        """
        if self.mock_mode:
            contact_id = f"mock-contact-{uuid.uuid4().hex[:8]}"
            logger.info(
                "mock_hubspot_contact_created",
                contact_id=contact_id,
                email=lead.email,
                lead_score=analysis.lead_score,
            )
            return contact_id

        # Build contact properties
        properties = {
            "email": lead.email,
            "firstname": self._extract_firstname(lead.name),
            "lastname": self._extract_lastname(lead.name),
            "company": lead.company or "",
            "phone": lead.phone or "",
            "hs_lead_status": self._map_intent_to_status(analysis.intent),
            "lead_score": str(analysis.lead_score),
        }

        # Add custom properties for extracted data
        if analysis.extracted_data.timeline:
            properties["timeline"] = analysis.extracted_data.timeline
        if analysis.extracted_data.budget:
            properties["budget"] = analysis.extracted_data.budget

        # Search for existing contact by email
        async with httpx.AsyncClient(timeout=30.0) as client:
            search_response = await client.post(
                f"{self.base_url}/crm/v3/objects/contacts/search",
                headers=self.headers,
                json={"filterGroups": [{"filters": [{"propertyName": "email", "operator": "EQ", "value": lead.email}]}]},
            )

            if search_response.status_code == 200:
                results = search_response.json().get("results", [])
                if results:
                    # Update existing contact
                    contact_id = results[0]["id"]
                    update_response = await client.patch(
                        f"{self.base_url}/crm/v3/objects/contacts/{contact_id}",
                        headers=self.headers,
                        json={"properties": properties},
                    )
                    update_response.raise_for_status()
                    logger.info("hubspot_contact_updated", contact_id=contact_id)
                    return contact_id

            # Create new contact
            create_response = await client.post(
                f"{self.base_url}/crm/v3/objects/contacts",
                headers=self.headers,
                json={"properties": properties},
            )
            create_response.raise_for_status()
            contact_id = create_response.json()["id"]
            logger.info("hubspot_contact_created", contact_id=contact_id)
            return contact_id

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def create_deal(
        self, contact_id: str, lead: LeadInput, analysis: LeadAnalysis
    ) -> Optional[str]:
        """Create a deal for high-value leads.

        Args:
            contact_id: HubSpot contact ID
            lead: Input lead data
            analysis: Analyzed lead data

        Returns:
            HubSpot deal ID if created, None otherwise
        """
        # Only create deals for sales intent with medium+ urgency
        if analysis.intent != "sales" or analysis.lead_score < 50:
            return None

        if self.mock_mode:
            deal_id = f"mock-deal-{uuid.uuid4().hex[:8]}"
            logger.info(
                "mock_hubspot_deal_created",
                deal_id=deal_id,
                contact_id=contact_id,
                lead_score=analysis.lead_score,
            )
            return deal_id

        deal_name = f"{lead.company or lead.name} - {analysis.intent.value.title()}"
        properties = {
            "dealname": deal_name,
            "dealstage": "appointmentscheduled",
            "pipeline": "default",
            "amount": self._estimate_deal_value(analysis),
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            # Create deal
            deal_response = await client.post(
                f"{self.base_url}/crm/v3/objects/deals",
                headers=self.headers,
                json={"properties": properties},
            )
            deal_response.raise_for_status()
            deal_id = deal_response.json()["id"]

            # Associate deal with contact
            await client.put(
                f"{self.base_url}/crm/v3/objects/deals/{deal_id}/associations/contacts/{contact_id}/deal_to_contact",
                headers=self.headers,
            )

            logger.info("hubspot_deal_created", deal_id=deal_id, contact_id=contact_id)
            return deal_id

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def add_timeline_note(
        self, contact_id: str, analysis: LeadAnalysis
    ) -> None:
        """Add a timeline note to the contact.

        Args:
            contact_id: HubSpot contact ID
            analysis: Analyzed lead data
        """
        if self.mock_mode:
            logger.info(
                "mock_hubspot_note_added",
                contact_id=contact_id,
                note_length=len(self._format_note(analysis)),
            )
            return

        note_body = self._format_note(analysis)

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/crm/v3/objects/notes",
                headers=self.headers,
                json={
                    "properties": {
                        "hs_note_body": note_body,
                        "hs_timestamp": "",  # Auto-set to now
                    },
                    "associations": [
                        {
                            "to": {"id": contact_id},
                            "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 202}],
                        }
                    ],
                },
            )
            response.raise_for_status()
            logger.info("hubspot_note_added", contact_id=contact_id)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def create_task(
        self, contact_id: str, analysis: LeadAnalysis
    ) -> None:
        """Create a follow-up task for the assigned owner.

        Args:
            contact_id: HubSpot contact ID
            analysis: Analyzed lead data
        """
        if self.mock_mode:
            logger.info(
                "mock_hubspot_task_created",
                contact_id=contact_id,
                owner=analysis.suggested_owner,
            )
            return

        task_subject = f"Follow up: {analysis.intent.value.title()} lead ({analysis.extracted_data.urgency.value} urgency)"
        task_body = "\n".join([f"- {step}" for step in analysis.next_steps])

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/crm/v3/objects/tasks",
                headers=self.headers,
                json={
                    "properties": {
                        "hs_task_subject": task_subject,
                        "hs_task_body": task_body,
                        "hs_task_status": "NOT_STARTED",
                        "hs_task_priority": self._map_urgency_to_priority(analysis.extracted_data.urgency),
                    },
                    "associations": [
                        {
                            "to": {"id": contact_id},
                            "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 204}],
                        }
                    ],
                },
            )
            response.raise_for_status()
            logger.info("hubspot_task_created", contact_id=contact_id)

    def _extract_firstname(self, full_name: str) -> str:
        """Extract first name from full name."""
        parts = full_name.strip().split()
        return parts[0] if parts else ""

    def _extract_lastname(self, full_name: str) -> str:
        """Extract last name from full name."""
        parts = full_name.strip().split()
        return " ".join(parts[1:]) if len(parts) > 1 else ""

    def _map_intent_to_status(self, intent: str) -> str:
        """Map intent to HubSpot lead status."""
        mapping = {
            "sales": "NEW",
            "support": "OPEN",
            "partnership": "IN_PROGRESS",
            "spam": "UNQUALIFIED",
        }
        return mapping.get(intent, "NEW")

    def _map_urgency_to_priority(self, urgency: str) -> str:
        """Map urgency to HubSpot task priority."""
        mapping = {
            "critical": "HIGH",
            "high": "HIGH",
            "medium": "MEDIUM",
            "low": "LOW",
        }
        return mapping.get(urgency, "MEDIUM")

    def _estimate_deal_value(self, analysis: LeadAnalysis) -> str:
        """Estimate deal value based on lead score and services."""
        base_value = analysis.lead_score * 100
        service_multiplier = len(analysis.extracted_data.requested_services) or 1
        return str(base_value * service_multiplier)

    def _format_note(self, analysis: LeadAnalysis) -> str:
        """Format analysis data as HTML note for HubSpot timeline."""
        extracted = analysis.extracted_data
        note_parts = [
            f"<h3>AI Lead Analysis</h3>",
            f"<p><strong>Intent:</strong> {analysis.intent.value.title()}</p>",
            f"<p><strong>Lead Score:</strong> {analysis.lead_score}/100</p>",
            f"<p><strong>Urgency:</strong> {extracted.urgency.value.title()}</p>",
            f"<h4>Summary</h4>",
            f"<p>{analysis.summary}</p>",
        ]

        if extracted.requested_services:
            note_parts.append("<h4>Requested Services</h4>")
            note_parts.append("<ul>")
            for service in extracted.requested_services:
                note_parts.append(f"<li>{service}</li>")
            note_parts.append("</ul>")

        if extracted.pain_points:
            note_parts.append("<h4>Pain Points</h4>")
            note_parts.append("<ul>")
            for pain in extracted.pain_points:
                note_parts.append(f"<li>{pain}</li>")
            note_parts.append("</ul>")

        if extracted.budget:
            note_parts.append(f"<p><strong>Budget:</strong> {extracted.budget}</p>")
        if extracted.timeline:
            note_parts.append(f"<p><strong>Timeline:</strong> {extracted.timeline}</p>")

        note_parts.append("<h4>Recommended Next Steps</h4>")
        note_parts.append("<ol>")
        for step in analysis.next_steps:
            note_parts.append(f"<li>{step}</li>")
        note_parts.append("</ol>")

        return "\n".join(note_parts)
