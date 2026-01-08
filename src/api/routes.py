"""API route handlers."""

import time
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from src.core.logging import get_logger
from src.core.models import LeadInput, ProcessingResult
from src.integrations.hubspot import HubSpotClient
from src.llm.workflow import LeadAnalyzer
from src.rag.retriever import ServiceRetriever

logger = get_logger(__name__)

router = APIRouter()

# Initialize services (singleton pattern)
_hubspot_client: HubSpotClient | None = None
_lead_analyzer: LeadAnalyzer | None = None
_service_retriever: ServiceRetriever | None = None


def get_hubspot_client() -> HubSpotClient:
    """Get or create HubSpot client instance."""
    global _hubspot_client
    if _hubspot_client is None:
        _hubspot_client = HubSpotClient()
    return _hubspot_client


def get_lead_analyzer() -> LeadAnalyzer:
    """Get or create lead analyzer instance."""
    global _lead_analyzer
    if _lead_analyzer is None:
        _lead_analyzer = LeadAnalyzer()
    return _lead_analyzer


def get_service_retriever() -> ServiceRetriever:
    """Get or create service retriever instance."""
    global _service_retriever
    if _service_retriever is None:
        _service_retriever = ServiceRetriever()
    return _service_retriever


@router.post("/intake", response_model=ProcessingResult, status_code=status.HTTP_200_OK)
async def process_lead_intake(lead: LeadInput) -> ProcessingResult:
    """Process incoming lead through AI workflow and update HubSpot.

    This endpoint:
    1. Retrieves relevant service context using RAG
    2. Analyzes lead using LLM workflow (classify, extract, score, generate)
    3. Creates/updates HubSpot contact and deal
    4. Adds timeline note with analysis
    5. Creates follow-up task

    Args:
        lead: Lead information from form/chat/email

    Returns:
        Processing result with analysis and HubSpot IDs
    """
    request_id = str(uuid.uuid4())
    start_time = time.time()

    logger.info(
        "lead_intake_started",
        request_id=request_id,
        email=lead.email,
        company=lead.company,
    )

    errors = []

    try:
        # Step 1: Retrieve relevant service context using RAG
        retriever = get_service_retriever()
        rag_context = retriever.retrieve(lead.message, top_k=3)
        logger.info("rag_retrieval_completed", request_id=request_id)

        # Step 2: Analyze lead using LLM workflow
        analyzer = get_lead_analyzer()
        analysis = await analyzer.analyze_lead(lead, rag_context)
        logger.info(
            "lead_analysis_completed",
            request_id=request_id,
            intent=analysis.intent.value,
            score=analysis.lead_score,
        )

        # Step 3: Process HubSpot operations
        hubspot = get_hubspot_client()
        contact_id = None
        deal_id = None

        try:
            # Create or update contact
            contact_id = await hubspot.create_or_update_contact(lead, analysis)
            logger.info("hubspot_contact_processed", request_id=request_id, contact_id=contact_id)

            # Create deal for qualified leads
            deal_id = await hubspot.create_deal(contact_id, lead, analysis)
            if deal_id:
                logger.info("hubspot_deal_created", request_id=request_id, deal_id=deal_id)

            # Add timeline note
            await hubspot.add_timeline_note(contact_id, analysis)
            logger.info("hubspot_note_added", request_id=request_id)

            # Create follow-up task
            await hubspot.create_task(contact_id, analysis)
            logger.info("hubspot_task_created", request_id=request_id)

        except Exception as e:
            error_msg = f"HubSpot integration error: {str(e)}"
            logger.error(
                "hubspot_integration_failed",
                request_id=request_id,
                error=str(e),
                exc_info=True,
            )
            errors.append(error_msg)

        # Calculate processing time
        processing_time = (time.time() - start_time) * 1000

        result = ProcessingResult(
            request_id=request_id,
            lead_analysis=analysis,
            hubspot_contact_id=contact_id,
            hubspot_deal_id=deal_id,
            processing_time_ms=processing_time,
            status="success" if not errors else "partial_success",
            errors=errors,
        )

        logger.info(
            "lead_intake_completed",
            request_id=request_id,
            processing_time_ms=processing_time,
            status=result.status,
        )

        return result

    except Exception as e:
        processing_time = (time.time() - start_time) * 1000
        logger.error(
            "lead_intake_failed",
            request_id=request_id,
            error=str(e),
            processing_time_ms=processing_time,
            exc_info=True,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Lead processing failed",
                "message": str(e),
                "request_id": request_id,
            },
        )


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check() -> dict[str, Any]:
    """Health check endpoint.

    Returns:
        Service health status
    """
    return {
        "status": "healthy",
        "service": "hubspot-lead-agent",
        "version": "0.1.0",
    }


@router.post("/rebuild-index", status_code=status.HTTP_200_OK)
async def rebuild_vector_index() -> dict[str, str]:
    """Rebuild the vector search index from service offerings.

    This endpoint is useful when service_offerings.json is updated.

    Returns:
        Rebuild status message
    """
    try:
        retriever = get_service_retriever()
        retriever.rebuild_index()

        logger.info("vector_index_rebuilt")

        return {
            "status": "success",
            "message": "Vector index rebuilt successfully",
        }
    except Exception as e:
        logger.error("vector_index_rebuild_failed", error=str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to rebuild index: {str(e)}",
        )
