from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.llm.ollama_client import OllamaClient
from app.llm.query_parser import QueryParser
from app.llm.result_summarizer import ResultSummarizer
from app.schemas.ai_query_schema import AiQueryRequest, AiQueryResponse, LLMHealthResponse, ParsedQuery
from app.services.llm_service import LLMService
from app.services.player_service import PlayerService
from app.services.query_service import QueryService
from app.services.role_service import RoleService
from app.services.similarity_service import SimilarityService

router = APIRouter(prefix="/api/ai", tags=["AI Search"])


def get_ollama_client() -> OllamaClient:
    return OllamaClient()


def get_query_service(request: Request, db: Session = Depends(get_db),
                      client: OllamaClient = Depends(get_ollama_client)) -> QueryService:
    player_service = PlayerService(db)
    return QueryService(
        player_service,
        SimilarityService(player_service, request.app.state.similarity_model),
        RoleService(player_service, request.app.state.role_model),
        QueryParser(client),
        ResultSummarizer(client),
    )


@router.get("/health", response_model=LLMHealthResponse, summary="Is the local LLM (Ollama) reachable?")
def get_llm_health(client: OllamaClient = Depends(get_ollama_client)) -> LLMHealthResponse:
    """Says if the API can reach Ollama and which supported models are installed and loaded in memory."""
    return LLMService(client).get_health()


@router.post("/parse", response_model=ParsedQuery, summary="Message to structured query (JSON only)")
def parse_message(body: AiQueryRequest, response: Response,
                  service: QueryService = Depends(get_query_service)) -> ParsedQuery:
    """Returns only the JSON generated from the message: validated, not executed, no search.

    Leave `query_type` empty for automatic mode (the LLM chooses), or send one to force it (manual mode).
    The model used and the seconds it took are in the response headers `X-LLM-Model` and `X-LLM-Seconds`.
    """
    parsed = service.parse(body)
    response.headers["X-LLM-Model"] = parsed.model
    response.headers["X-LLM-Seconds"] = str(parsed.seconds)
    return parsed.parsed_query


@router.post("/query", response_model=AiQueryResponse, summary="Understand a message and search players")
def query_players(body: AiQueryRequest, service: QueryService = Depends(get_query_service)) -> AiQueryResponse:
    """Parse the message (as in /parse), search the players and return them with a short summary.

    `summarize: false` skips the second LLM call that writes the summary, which makes the answer faster.
    """
    return service.run(body)
