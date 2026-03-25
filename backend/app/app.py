from http import HTTPStatus
from typing import Any, Sequence

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from processing.corsano.driver import CorsanoDriver
from processing.corsano.commands import CMD_GET_FILE_SIZE, CMD_START_STREAMING_FILE_WITH_SIZE, CMD_START_STREAMING_FILE_WITH_SIZE_OFFSET
from processing.corsano.enums import PLAN, PLAN_FREQUENCY

from backend.app.routes import router

from processing.corsano.driver import CorsanoDriver

app = FastAPI()
app.include_router(router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Custom exception handler for handling FastAPI RequestValidationErrors.

    Pydantic models throw RequestValidationErrors when validation errors occur.

    Args:
        _: FastAPI Request object (unused).
        exc (RequestValidationError): The raised RequestValidationError.

    Returns:
        JSONResponse: A JSON response containing information about the validation errors.
    """
    errors: Sequence[dict[str, Any]] = exc.errors()

    return JSONResponse(
        status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
        content=jsonable_encoder(
            {
                "message": f"An error occurred: {exc.__class__.__name__}",
                "details": [
                    {
                        "loc": ".".join(map(str, error.get("loc") or [])),
                        "error": error.get("msg"),
                    }
                    for error in errors
                ],
            }
        ),
    )


# print("Initializing Corsano driver...")
# from backend.app.corsano_client import cors

# @app.on_event("startup")
# async def startup_event():
#     global cors
#     print("Initializing Corsano Driver at startup...")

#     # NOTE: macOS → simplepyble uses adapter index, not MAC
#     ADAPTER_INDEX = 0   # always 0 unless you have multiple Bluetooth dongles

#     cors = CorsanoDriver("C4:8D:E7:96:BD:AD", ADAPTER_INDEX)

#     if cors.connect():
#         print("Connected to Corsano watch.")
#         cors.execute(149, PLAN.HOSPITAL_MULTICOLOR, PLAN_FREQUENCY.FREQ_32HZ, 1)
#     else:
#         print("❌ Failed to connect to Corsano.")

# # Optional cleanup
# @app.on_event("shutdown")
# async def shutdown_event():
#     try:
#         if cors.peripheral and cors.peripheral.is_connected():
#             cors.peripheral.disconnect()
#             print("🔌 Corsano disconnected cleanly.")
#     except Exception as e:
#         print("⚠️ Error during Corsano shutdown:", e)