import functools
import json

import requests
from requests import Response

from backend.utils.logger import get_logger

api_logger = get_logger("api_calls")


def log_api_call(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Response:
        method_name = func.__name__
        api_logger.debug(f"---- START: {method_name} ----")
        api_logger.debug(f"ARGS: {args[1:] if len(args) > 1 else 'None'}")

        try:
            response = func(*args, **kwargs)
            api_logger.info(f"API CALL SUCCESS: {method_name} | STATUS {response.status_code}")
            try:
                body = response.json()
                api_logger.debug(f"RESPONSE BODY: {json.dumps(body)[:500]}")
            except Exception:
                api_logger.debug(f"RESPONSE TEXT: {response.text[:500]}")
            return response

        except requests.RequestException as e:
            api_logger.error(f"API CALL FAILED: {method_name} | ERROR: {str(e)}")
            raise

        finally:
            api_logger.debug(f"---- END: {method_name} ----")

    return wrapper
