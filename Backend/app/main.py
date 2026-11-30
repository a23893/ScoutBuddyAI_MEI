import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.controllers import (
    ai_controller, player_controller, role_controller, similarity_controller, summary_controller,
)
from app.core.config import settings
from app.core.errors import (
    AmbiguousPlayerError, InvalidRequestError, LLMInvalidOutputError, LLMUnavailableError, ModelNotTrainedError,
    NotFoundError,
)
from app.ml.player_roles import PlayerRoleModel
from app.ml.statistical_similarity import StatisticalSimilarityModel

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # The models are trained beforehand (python -m app.ml.train_models), never inside a request.
    app.state.similarity_model = StatisticalSimilarityModel.load(settings.similarity_model_path)
    app.state.role_model = PlayerRoleModel.load(settings.role_model_path)
    if app.state.similarity_model is None or app.state.role_model is None:
        logger.warning("A model was not found, run: python -m app.ml.train_models")
    yield


app = FastAPI(
    title="ScoutBuddy AI API",
    description="Football scouting API: search players, find similar players, see player roles and ask in natural language.",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(player_controller.router)
app.include_router(similarity_controller.router)
app.include_router(role_controller.router)
app.include_router(ai_controller.router)
app.include_router(summary_controller.router)
app.include_router(summary_controller.comparison_router)


@app.exception_handler(NotFoundError)
def handle_not_found(request: Request, error: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(AmbiguousPlayerError)
def handle_ambiguous_player(request: Request, error: AmbiguousPlayerError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error), "candidates": error.candidates})


@app.exception_handler(InvalidRequestError)
def handle_invalid_request(request: Request, error: InvalidRequestError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(LLMUnavailableError)
def handle_llm_unavailable(request: Request, error: LLMUnavailableError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


@app.exception_handler(LLMInvalidOutputError)
def handle_llm_invalid_output(request: Request, error: LLMInvalidOutputError) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(error)})


@app.exception_handler(ModelNotTrainedError)
def handle_model_not_trained(request: Request, error: ModelNotTrainedError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


@app.get("/health", tags=["Health"])
def health() -> dict[str, bool]:
    return {"ok": True, "similarity_model_loaded": app.state.similarity_model is not None,
            "role_model_loaded": app.state.role_model is not None}
