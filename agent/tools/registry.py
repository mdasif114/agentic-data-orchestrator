import logging
from inspect import signature

from tools.currency import convert_currency
from tools.weather import get_current_weather

logger = logging.getLogger(__name__)


# Register the functions that the agent is allowed to execute.
TOOL_REGISTRY = {
    "get_current_weather": get_current_weather,
    "convert_currency": convert_currency,
}


def execute_tool(name: str, arguments: dict) -> dict:
    """Execute a registered tool with validated arguments."""

    tool = TOOL_REGISTRY.get(name)

    if tool is None:
        return {
            "success": False,
            "error": "UNKNOWN_TOOL",
            "message": "The requested tool is not registered.",
        }

    if not isinstance(arguments, dict):
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "Tool arguments must be an object.",
        }

    # Validate required and unexpected function arguments.
    try:
        signature(tool).bind(**arguments)

    except TypeError:
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "Missing or unexpected tool arguments.",
        }

    # Execute the approved function.
    try:
        return tool(**arguments)

    except Exception:  # noqa: BLE001 — sanitise errors at the adapter boundary
        logger.error("Tool execution failed: %s", name)

        return {
            "success": False,
            "error": "TOOL_EXECUTION_FAILED",
            "message": "The tool could not complete the request.",
        }
