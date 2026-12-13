from inspect import signature

from app.observability import operation
from tools.currency import convert_currency
from tools.weather import get_current_weather

# Register the functions that the agent is allowed to execute.
TOOL_REGISTRY = {
    "get_current_weather": get_current_weather,
    "convert_currency": convert_currency,
}


def execute_tool(name: str, arguments: dict) -> dict:
    safe_name = name if name in TOOL_REGISTRY else "unknown"
    with operation(
        "tool.dispatch",
        name=safe_name,
        request=arguments,
        code_location="tools.registry:execute_tool",
    ) as span:
        result = _execute_tool(name, arguments)
        span["attributes"]["response"] = result
        span["status"] = "success" if result.get("success") is True else "error"
        return result


def _execute_tool(name: str, arguments: dict) -> dict:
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
        with operation(
            "tool.validate", name=name, code_location="tools.registry:_execute_tool"
        ):
            signature(tool).bind(**arguments)

    except TypeError:
        return {
            "success": False,
            "error": "INVALID_ARGUMENTS",
            "message": "Missing or unexpected tool arguments.",
        }

    # Execute the approved function.
    try:
        with operation("tool.execute", name=name) as span:
            result = tool(**arguments)
            span["status"] = "success" if result.get("success") is True else "error"
            return result

    except Exception:  # noqa: BLE001 — sanitise errors at the adapter boundary
        return {
            "success": False,
            "error": "TOOL_EXECUTION_FAILED",
            "message": "The tool could not complete the request.",
        }
